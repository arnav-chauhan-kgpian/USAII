"""
AssignmentEngine — matches review cases to reviewers.

Strategies:
- LEAST_LOADED      — reviewer with the most available capacity
- ROUND_ROBIN       — distribute evenly across the pool
- SKILL_WEIGHTED    — prefer reviewers whose skills match required_skills
- BEST_MATCH        — composite of skill + capacity + quality (default)

All strategies respect: skill requirements, on_shift, max_concurrent_cases.
"""
from __future__ import annotations

import logging
from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from ..schemas.review import ReviewCase, ReviewerProfile, ReviewerSkill

logger = logging.getLogger(__name__)


class AssignmentStrategy(str, Enum):
    LEAST_LOADED   = "least_loaded"
    ROUND_ROBIN    = "round_robin"
    SKILL_WEIGHTED = "skill_weighted"
    BEST_MATCH     = "best_match"


class AssignmentResult(BaseModel):
    """Result of assign() — reviewer or no-match with explanation."""
    case_id: str
    reviewer_id: str | None = None
    reviewer_name: str | None = None
    strategy_used: AssignmentStrategy
    match_score: float | None = Field(None, ge=0.0)
    candidates_considered: int = 0
    candidates_skipped: dict[str, str] = Field(
        default_factory=dict,
        description="reviewer_id → skip_reason",
    )
    rationale: str
    assigned_at: datetime = Field(default_factory=datetime.utcnow)


# ─── Scoring weights (BEST_MATCH) ────────────────────────────────────────────

WEIGHT_SKILL_MATCH    = 0.40
WEIGHT_CAPACITY       = 0.25
WEIGHT_QUALITY        = 0.15
WEIGHT_SENIORITY      = 0.10
WEIGHT_DECISION_SPEED = 0.10


class AssignmentEngine:
    """Picks the best reviewer for a case."""

    def __init__(self, strategy: AssignmentStrategy = AssignmentStrategy.BEST_MATCH):
        self.strategy = strategy
        self._round_robin_index = 0

    def assign(
        self,
        case: ReviewCase,
        candidate_reviewers: list[ReviewerProfile],
    ) -> AssignmentResult:
        """Match a case to one reviewer."""
        # Step 1: filter to eligible reviewers
        skipped: dict[str, str] = {}
        eligible: list[ReviewerProfile] = []
        for r in candidate_reviewers:
            skip_reason = self._eligibility_check(r, case)
            if skip_reason is not None:
                skipped[r.user_id] = skip_reason
            else:
                eligible.append(r)

        if not eligible:
            return AssignmentResult(
                case_id=case.case_id, reviewer_id=None,
                strategy_used=self.strategy,
                candidates_considered=len(candidate_reviewers),
                candidates_skipped=skipped,
                rationale=(
                    f"No eligible reviewer available "
                    f"({len(candidate_reviewers)} considered, all skipped)."
                ),
            )

        # Step 2: pick by strategy
        if self.strategy == AssignmentStrategy.LEAST_LOADED:
            chosen, score = self._least_loaded(eligible)
        elif self.strategy == AssignmentStrategy.ROUND_ROBIN:
            chosen, score = self._round_robin(eligible)
        elif self.strategy == AssignmentStrategy.SKILL_WEIGHTED:
            chosen, score = self._skill_weighted(eligible, case)
        else:
            chosen, score = self._best_match(eligible, case)

        return AssignmentResult(
            case_id=case.case_id,
            reviewer_id=chosen.user_id,
            reviewer_name=chosen.name,
            strategy_used=self.strategy,
            match_score=round(score, 4),
            candidates_considered=len(candidate_reviewers),
            candidates_skipped=skipped,
            rationale=self._rationale(chosen, case, score),
        )

    # ─── Eligibility filter ──────────────────────────────────────────────────

    @staticmethod
    def _eligibility_check(r: ReviewerProfile, case: ReviewCase) -> str | None:
        if not r.is_available:
            return "unavailable"
        if not r.on_shift:
            return "not_on_shift"
        if r.current_active_case_count >= r.max_concurrent_cases:
            return f"at_capacity ({r.current_active_case_count}/{r.max_concurrent_cases})"

        # Skill-gated checks (HARD: seniority for hard reviews)
        from ..schemas.review import ReviewTier
        if case.tier == ReviewTier.HARD_REVIEW and r.seniority_level < 2:
            return "junior_reviewer_for_hard_review"

        # SENSITIVE cases must go to specifically-trained reviewers
        if ReviewerSkill.DV_TRAINED in case.required_skills and ReviewerSkill.DV_TRAINED not in r.skills:
            return "missing_required_skill:DV_TRAINED"

        return None

    # ─── Strategies ──────────────────────────────────────────────────────────

    @staticmethod
    def _least_loaded(eligible: list[ReviewerProfile]) -> tuple[ReviewerProfile, float]:
        chosen = min(eligible, key=lambda r: r.current_active_case_count)
        score = 1.0 - (chosen.current_active_case_count / max(chosen.max_concurrent_cases, 1))
        return chosen, score

    def _round_robin(self, eligible: list[ReviewerProfile]) -> tuple[ReviewerProfile, float]:
        sorted_eligible = sorted(eligible, key=lambda r: r.user_id)
        idx = self._round_robin_index % len(sorted_eligible)
        self._round_robin_index += 1
        return sorted_eligible[idx], 0.5

    @staticmethod
    def _skill_weighted(
        eligible: list[ReviewerProfile], case: ReviewCase,
    ) -> tuple[ReviewerProfile, float]:
        def skill_match(r: ReviewerProfile) -> float:
            if not case.required_skills:
                return 0.5
            matched = sum(1 for s in case.required_skills if s in r.skills)
            return matched / len(case.required_skills)

        scored = [(r, skill_match(r)) for r in eligible]
        # If tied on skill match, prefer least-loaded
        scored.sort(
            key=lambda x: (
                -x[1],
                x[0].current_active_case_count / max(x[0].max_concurrent_cases, 1),
            ),
        )
        return scored[0][0], scored[0][1]

    def _best_match(
        self, eligible: list[ReviewerProfile], case: ReviewCase,
    ) -> tuple[ReviewerProfile, float]:
        best: tuple[ReviewerProfile, float] | None = None
        for r in eligible:
            score = self._score_reviewer(r, case)
            if best is None or score > best[1]:
                best = (r, score)
        assert best is not None
        return best

    @staticmethod
    def _score_reviewer(r: ReviewerProfile, case: ReviewCase) -> float:
        # Skill component
        if not case.required_skills:
            skill_score = 0.5
        else:
            matched = sum(1 for s in case.required_skills if s in r.skills)
            skill_score = matched / len(case.required_skills)

        # Capacity component — favor reviewers with available capacity
        capacity_score = 1.0 - (r.current_active_case_count / max(r.max_concurrent_cases, 1))

        # Quality
        quality_score = r.quality_score

        # Seniority (normalize 1-5 → 0-1)
        seniority_score = (r.seniority_level - 1) / 4

        # Decision speed — favor reviewers who decide faster (cap at 30 min mean)
        speed_score = max(0.0, 1.0 - (r.avg_decision_time_minutes / 30))

        return (
            WEIGHT_SKILL_MATCH    * skill_score    +
            WEIGHT_CAPACITY       * capacity_score +
            WEIGHT_QUALITY        * quality_score  +
            WEIGHT_SENIORITY      * seniority_score+
            WEIGHT_DECISION_SPEED * speed_score
        )

    # ─── Rationale ───────────────────────────────────────────────────────────

    def _rationale(self, r: ReviewerProfile, case: ReviewCase, score: float) -> str:
        parts: list[str] = []
        if case.required_skills:
            matched = [s.value for s in case.required_skills if s in r.skills]
            if matched:
                parts.append(f"skills matched: {', '.join(matched)}")
        parts.append(f"workload: {r.current_active_case_count}/{r.max_concurrent_cases}")
        parts.append(f"quality: {r.quality_score:.0%}")
        if r.seniority_level >= 3:
            parts.append(f"senior level {r.seniority_level}")
        return f"Strategy: {self.strategy.value}. " + " · ".join(parts) + f" · score: {score:.2f}"
