"""
AICoach — generates personalized advice for the citizen.

Categories:
- What to upload next         (highest-priority pending docs)
- What to fix                 (rejected docs, contradictions)
- Common mistakes to avoid    (program-specific gotchas)
- Approval tips               (factors that improve approval odds)

Mostly deterministic — uses structured inputs (checklist, contradictions,
verification reports) to surface concrete advice. The LLM is consulted only
for tone (turning rules into warm sentences) — it never invents tips.
"""
from __future__ import annotations

import uuid
from typing import Any

from ..schemas.checklist import ApplicationChecklist, ChecklistItemStatus
from ..schemas.coach import CoachAdvice, CoachTip
from ..schemas.documents import Contradiction, DocumentVerificationReport


# ─── Program-specific common mistakes & approval tips ────────────────────────

COMMON_MISTAKES: dict[str, list[tuple[str, str]]] = {
    "SNAP": [
        ("Mixing gross vs net income",
         "Report your GROSS (before-tax) income, not your take-home pay. The agency calculates deductions separately."),
        ("Not including everyone in household",
         "Include everyone who buys and prepares food with you — even adult children or roommates who share groceries."),
        ("Missing the interview",
         "Most states require a phone or in-person interview within 30 days. Watch for the schedule notice."),
    ],
    "MEDICAID": [
        ("Forgetting newborn coverage",
         "If you're pregnant, apply BEFORE the baby is born. Newborns are auto-enrolled for 12 months when mom is on Medicaid."),
        ("Income includes non-paycheck money",
         "Report Social Security, child support, alimony, and any cash assistance — not just wages."),
    ],
    "SSI": [
        ("Resources include vehicles and accounts",
         "Bank accounts, second vehicles, and life insurance with cash value count toward the $2,000/$3,000 limit."),
        ("Not reporting all medical conditions",
         "List ALL conditions, even ones you don't think are 'disabling.' The SSA looks at combined impact."),
    ],
    "SECTION8": [
        ("Waitlists close without notice",
         "If your local PHA's waitlist is closed, check neighboring counties — many accept out-of-area applications."),
        ("Income changes must be reported",
         "Once on Section 8, report income changes within 10 days to avoid having to repay."),
    ],
    "PELL": [
        ("FAFSA deadline confusion",
         "Federal deadline is June 30, but state/college deadlines are MUCH earlier. File by December 1 to maximize aid."),
        ("Skipping the FAFSA every year",
         "Pell isn't auto-renewed. You must complete the FAFSA every year you want aid."),
    ],
}


APPROVAL_TIPS: dict[str, list[tuple[str, str]]] = {
    "SNAP": [
        ("Apply for expedited service",
         "If you have less than $150 in income or less than rent+utilities, request expedited SNAP — benefits within 7 days."),
        ("Claim all deductions",
         "Medical expenses (elderly/disabled), child care, and high housing costs all reduce your countable income."),
    ],
    "MEDICAID": [
        ("Apply for presumptive eligibility",
         "If you're pregnant or in a hospital, ask about presumptive eligibility — temporary coverage while your application is processed."),
    ],
    "SSI": [
        ("Compassionate Allowances list",
         "Certain conditions (ALS, certain cancers) qualify for fast-track processing — check the SSA Compassionate Allowances list."),
        ("Bring all medical records",
         "Don't make SSA request records on your own — gather them yourself for faster review."),
    ],
}


# ─── The coach ───────────────────────────────────────────────────────────────

class AICoach:
    """Generates structured, actionable coaching advice."""

    def coach(
        self,
        *,
        program_code: str,
        benefit_id: str,
        checklist: ApplicationChecklist,
        contradictions: list[Contradiction] | None = None,
        verification_reports: list[DocumentVerificationReport] | None = None,
        citizen_profile: Any = None,
    ) -> CoachAdvice:
        """Generate a complete coaching pass."""
        contradictions = contradictions or []
        verification_reports = verification_reports or []

        what_to_upload = self._build_upload_tips(checklist)
        what_to_fix    = self._build_fix_tips(checklist, contradictions, verification_reports)
        common_mistakes = self._build_common_mistakes(program_code)
        approval_tips  = self._build_approval_tips(program_code, citizen_profile)

        headline = self._headline(checklist, contradictions, program_code)
        encouragement = self._encouragement(checklist)

        return CoachAdvice(
            advice_id=f"advice_{uuid.uuid4().hex[:10]}",
            benefit_id=benefit_id,
            program_code=program_code,
            what_to_upload_next=what_to_upload,
            what_to_fix=what_to_fix,
            common_mistakes_to_avoid=common_mistakes,
            approval_tips=approval_tips,
            headline=headline,
            encouragement=encouragement,
        )

    # ─── Tip builders ────────────────────────────────────────────────────────

    @staticmethod
    def _build_upload_tips(checklist: ApplicationChecklist) -> list[CoachTip]:
        tips: list[CoachTip] = []
        pending_blocking = [
            item for item in checklist.items
            if item.blocking and item.status == ChecklistItemStatus.PENDING
        ]
        for i, item in enumerate(pending_blocking[:3]):
            examples = ", ".join(item.examples[:2]) if item.examples else "any acceptable form"
            tips.append(CoachTip(
                tip_id=f"upload_{item.document_type}",
                category="upload",
                title=f"Upload your {item.label}",
                body=f"Acceptable: {examples}. Takes about {item.estimated_minutes or 3} minutes.",
                priority=i + 1,
                cta_label="Upload now",
                cta_route=f"/documents?type={item.document_type}",
                based_on=["checklist_pending"],
            ))
        return tips

    @staticmethod
    def _build_fix_tips(
        checklist: ApplicationChecklist,
        contradictions: list[Contradiction],
        verifications: list[DocumentVerificationReport],
    ) -> list[CoachTip]:
        tips: list[CoachTip] = []
        priority = 1

        # Rejected / expired docs
        for item in checklist.items:
            if item.status in (ChecklistItemStatus.REJECTED, ChecklistItemStatus.EXPIRED):
                tips.append(CoachTip(
                    tip_id=f"fix_{item.document_type}",
                    category="fix",
                    title=f"Re-upload {item.label}",
                    body=item.why_blocking or "The previous upload couldn't be verified.",
                    priority=priority,
                    cta_label="Re-upload",
                    cta_route=f"/documents?type={item.document_type}",
                    based_on=["doc_rejected"],
                ))
                priority += 1

        # Contradictions
        for c in contradictions:
            tips.append(CoachTip(
                tip_id=f"resolve_{c.field}",
                category="fix",
                title=f"Confirm: {c.field.replace('_', ' ')}",
                body=f"{c.description} {c.suggested_resolution}",
                priority=priority,
                cta_label="Resolve",
                cta_route="/profile",
                based_on=["contradiction"],
            ))
            priority += 1

        # Other verification warnings
        for v in verifications:
            for finding in v.findings:
                if finding.severity == "warning" and finding.code not in (
                    "EXPIRED", "BLURRY", "LOW_QUALITY",
                ):
                    tips.append(CoachTip(
                        tip_id=f"verify_{v.document_id}_{finding.code}",
                        category="fix",
                        title=finding.description[:60],
                        body=finding.suggested_fix or finding.description,
                        priority=priority,
                        based_on=[f"verification:{finding.code}"],
                    ))
                    priority += 1

        return tips

    @staticmethod
    def _build_common_mistakes(program_code: str) -> list[CoachTip]:
        return [
            CoachTip(
                tip_id=f"mistake_{program_code}_{i}",
                category="mistake_warning",
                title=title,
                body=body,
                priority=i + 1,
                based_on=["program_knowledge"],
            )
            for i, (title, body) in enumerate(COMMON_MISTAKES.get(program_code.upper(), []))
        ]

    @staticmethod
    def _build_approval_tips(program_code: str, citizen_profile: Any) -> list[CoachTip]:
        tips: list[CoachTip] = []
        program_tips = APPROVAL_TIPS.get(program_code.upper(), [])
        for i, (title, body) in enumerate(program_tips):
            tips.append(CoachTip(
                tip_id=f"approval_{program_code}_{i}",
                category="approval_tip",
                title=title,
                body=body,
                priority=i + 1,
                based_on=["program_knowledge"],
            ))

        # Profile-driven tips
        if citizen_profile is not None:
            if program_code.upper() == "SNAP":
                if getattr(citizen_profile, "is_disabled", False) is True or _get(citizen_profile, "age", 0) >= 60:
                    tips.append(CoachTip(
                        tip_id="approval_SNAP_med_deduction",
                        category="approval_tip",
                        title="Claim medical expense deduction",
                        body="As an elderly or disabled household member, medical expenses above $35/month "
                             "are deducted from your income. List ALL medical costs — even prescriptions.",
                        priority=10, based_on=["profile:is_disabled_or_elderly"],
                    ))
            if program_code.upper() == "PELL" and _get(citizen_profile, "is_student", False):
                tips.append(CoachTip(
                    tip_id="approval_PELL_dependency",
                    category="approval_tip",
                    title="Verify dependency status carefully",
                    body="If you support yourself and aren't claimed by parents, mark 'independent' — this "
                         "usually increases your Pell award.",
                    priority=10, based_on=["profile:is_student"],
                ))
        return tips

    # ─── Headline & encouragement ────────────────────────────────────────────

    @staticmethod
    def _headline(
        checklist: ApplicationChecklist,
        contradictions: list[Contradiction],
        program_code: str,
    ) -> str:
        if checklist.ready_to_submit and not contradictions:
            return f"You're ready to submit your {program_code} application."
        if contradictions:
            return f"One or two details need confirming before we submit your {program_code} application."
        blocking_remaining = checklist.blocking_items_remaining
        if blocking_remaining == 0:
            return f"You're almost done with {program_code} — just a few quick reviews left."
        if blocking_remaining == 1:
            return f"Just one more document and you're ready to submit {program_code}."
        return f"{blocking_remaining} documents to go for {program_code}."

    @staticmethod
    def _encouragement(checklist: ApplicationChecklist) -> str | None:
        pct = checklist.completion_pct
        if pct >= 80:
            return f"You're {pct:.0f}% done — you've got this."
        if pct >= 50:
            return f"Halfway there — {pct:.0f}% complete."
        if pct > 0:
            return f"Good start — {pct:.0f}% complete."
        return "Let's start with the simplest document first."


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if hasattr(obj, key):
        return getattr(obj, key, default)
    if isinstance(obj, dict):
        return obj.get(key, default)
    return default
