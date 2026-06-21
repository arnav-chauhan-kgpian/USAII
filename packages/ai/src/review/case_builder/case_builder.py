"""
CaseBuilder — assembles a complete CasePackage from system state.

Inputs (from upstream pipeline outputs):
- Citizen profile snapshot
- EligibilityResponse (from eligibility engine)
- Document extractions + verification reports
- Contradiction list
- Prior audit history

Output: a self-contained CasePackage the reviewer can decide on without
opening any other system.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from ..schemas.review import CasePackage, EvidenceItem

logger = logging.getLogger(__name__)


class CaseBuilder:
    """Assembles CasePackage objects from upstream pipeline outputs."""

    def __init__(self, builder_version: str = "1.0.0"):
        self.builder_version = builder_version

    def build(
        self,
        *,
        citizen_id: str,
        citizen_profile: Any,
        eligibility_response: Any,
        documents: list[Any] | None = None,
        verification_reports: list[Any] | None = None,
        contradictions: list[Any] | None = None,
        prior_audit_record_ids: list[str] | None = None,
        ai_recommendation: str | None = None,
        ai_recommendation_rationale: str | None = None,
        risk_if_recommendation_followed: str | None = None,
        alternative_decisions: list[dict[str, str]] | None = None,
    ) -> CasePackage:
        """Build a CasePackage from upstream outputs."""
        documents = documents or []
        verification_reports = verification_reports or []
        contradictions = contradictions or []

        # ─── Extract eligibility fields ──────────────────────────────────────
        program_code = self._get_attr(eligibility_response, "program_code", "UNKNOWN")
        program_name = self._get_attr(eligibility_response, "program_name", None)
        benefit_id   = self._get_attr(eligibility_response, "benefit_id", "")
        decision_id  = self._get_attr(eligibility_response, "decision_id", "")
        verdict      = self._get_enum_value(eligibility_response, "verdict")
        confidence   = float(self._get_attr(eligibility_response, "confidence", 0.0))
        eligible     = bool(self._get_attr(eligibility_response, "eligible", False))

        matched = self._serialize_rule_hits(self._get_attr(eligibility_response, "matched_rules", []))
        failed  = self._serialize_rule_hits(self._get_attr(eligibility_response, "failed_rules", []))
        indeterminate = self._extract_indeterminate(failed)

        ai_reasoning = self._get_attr(eligibility_response, "reasoning", "")
        confidence_breakdown = self._get_attr(eligibility_response, "confidence_breakdown", {})
        citations = self._serialize_list(self._get_attr(eligibility_response, "citations", []))
        eligibility_audit_id = self._get_attr(eligibility_response, "audit_record_id", None)

        # ─── Documents ───────────────────────────────────────────────────────
        documents_summary = self._summarize_documents(documents, verification_reports)
        ocr_confidences = {
            d["document_id"]: d["ocr_confidence"]
            for d in documents_summary if d.get("ocr_confidence") is not None
        }

        # ─── Contradictions ──────────────────────────────────────────────────
        contradictions_serialized = self._serialize_list(contradictions)
        blocking_count = sum(
            1 for c in contradictions_serialized
            if (c.get("severity") if isinstance(c, dict) else None) == "blocking"
        )

        # ─── Evidence ────────────────────────────────────────────────────────
        evidence_for, evidence_against = self._build_evidence(
            matched, failed, contradictions_serialized, documents_summary,
        )

        # ─── AI recommendation ───────────────────────────────────────────────
        if ai_recommendation is None:
            ai_recommendation, ai_recommendation_rationale, risk_if_recommendation_followed = (
                self._derive_recommendation(verdict, confidence, blocking_count, eligible)
            )

        # ─── Open questions ──────────────────────────────────────────────────
        missing_info = self._serialize_list(self._get_attr(eligibility_response, "missing_information", []))
        unresolved_questions = self._build_unresolved(missing_info, contradictions_serialized)
        questions_for_citizen = self._build_questions_for_citizen(missing_info, contradictions_serialized)

        # ─── Citizen profile snapshot ────────────────────────────────────────
        profile_snapshot = self._snapshot_profile(citizen_profile)
        citizen_confidence = float(
            self._get_attr(citizen_profile, "confidence_score", 0.95) or 0.95
        )

        # ─── Headline summary ────────────────────────────────────────────────
        summary = self._build_one_paragraph_summary(
            profile_snapshot=profile_snapshot,
            program_code=program_code,
            verdict=verdict,
            confidence=confidence,
            blocking_count=blocking_count,
            ai_recommendation=ai_recommendation,
            citizen_id=citizen_id,
        )

        return CasePackage(
            citizen_id=citizen_id,
            benefit_id=benefit_id,
            program_code=program_code,
            program_name=program_name,
            decision_id=decision_id,

            one_paragraph_summary=summary,

            citizen_profile_snapshot=profile_snapshot,
            citizen_confidence_score=citizen_confidence,

            ai_verdict=verdict,
            ai_confidence=confidence,
            ai_eligible=eligible,

            rules_matched=matched,
            rules_failed=failed,
            rules_indeterminate=indeterminate,

            ai_reasoning=ai_reasoning,
            confidence_breakdown=confidence_breakdown if isinstance(confidence_breakdown, dict) else {},
            citations=citations,

            documents=documents_summary,
            ocr_confidences=ocr_confidences,

            contradictions=contradictions_serialized,
            blocking_contradictions_count=blocking_count,

            ai_recommendation=ai_recommendation,
            ai_recommendation_rationale=ai_recommendation_rationale or "",
            ai_recommendation_confidence=min(0.95, max(0.3, confidence)),
            risk_if_recommendation_followed=risk_if_recommendation_followed,
            alternative_decisions=alternative_decisions or [],

            unresolved_questions=unresolved_questions,
            questions_for_citizen=questions_for_citizen,

            evidence_for_eligibility=evidence_for,
            evidence_against_eligibility=evidence_against,

            eligibility_audit_record_id=eligibility_audit_id,
            prior_audit_records=prior_audit_record_ids or [],

            built_at=datetime.utcnow(),
            builder_version=self.builder_version,
        )

    # ─── Helpers ─────────────────────────────────────────────────────────────

    @staticmethod
    def _get_attr(obj: Any, name: str, default: Any = None) -> Any:
        if obj is None:
            return default
        if isinstance(obj, dict):
            return obj.get(name, default)
        return getattr(obj, name, default)

    def _get_enum_value(self, obj: Any, name: str) -> str:
        v = self._get_attr(obj, name)
        if v is None:
            return "unknown"
        return v.value if hasattr(v, "value") else str(v)

    def _serialize_list(self, items: list[Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for item in items:
            if isinstance(item, dict):
                out.append(item)
            elif hasattr(item, "model_dump"):
                out.append(item.model_dump(mode="json"))
            else:
                out.append({"value": str(item)})
        return out

    def _serialize_rule_hits(self, hits: list[Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for h in hits:
            if isinstance(h, dict):
                out.append(h)
            elif hasattr(h, "model_dump"):
                out.append(h.model_dump(mode="json"))
        return out

    @staticmethod
    def _extract_indeterminate(failed: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Extract indeterminate rules from the failed bucket (status == 'indeterminate')."""
        return [r for r in failed if r.get("status") == "indeterminate"]

    def _summarize_documents(
        self,
        documents: list[Any],
        verification_reports: list[Any],
    ) -> list[dict[str, Any]]:
        ver_by_extraction = {}
        for v in verification_reports:
            ext_id = self._get_attr(v, "extraction_id")
            if ext_id:
                ver_by_extraction[ext_id] = v

        out: list[dict[str, Any]] = []
        for doc in documents:
            classification = self._get_attr(doc, "classification")
            doc_type = (
                self._get_enum_value(classification, "detected_type")
                if classification else "unknown"
            )
            extraction_id = self._get_attr(doc, "extraction_id", None)
            ver = ver_by_extraction.get(extraction_id)
            out.append({
                "document_id": self._get_attr(doc, "document_id", ""),
                "extraction_id": extraction_id,
                "type": doc_type,
                "ocr_confidence": float(self._get_attr(doc, "overall_confidence", 0) or 0),
                "verification_status": self._get_enum_value(ver, "status") if ver else None,
                "is_acceptable": self._get_attr(ver, "is_acceptable", None) if ver else None,
                "findings_count": len(self._get_attr(ver, "findings", []) or []) if ver else 0,
            })
        return out

    def _build_evidence(
        self,
        matched: list[dict[str, Any]],
        failed: list[dict[str, Any]],
        contradictions: list[dict[str, Any]],
        documents_summary: list[dict[str, Any]],
    ) -> tuple[list[EvidenceItem], list[EvidenceItem]]:
        evidence_for: list[EvidenceItem] = []
        evidence_against: list[EvidenceItem] = []

        for rule in matched:
            evidence_for.append(EvidenceItem(
                type="rule_evaluation",
                description=rule.get("description", "rule passed"),
                value=rule.get("actual_value"),
                source=f"rule:{rule.get('rule_code', 'unknown')}",
                confidence=float(rule.get("weight", 1.0)),
                supports_eligibility=True,
            ))

        for rule in failed:
            if rule.get("status") == "indeterminate":
                continue
            evidence_against.append(EvidenceItem(
                type="rule_evaluation",
                description=rule.get("description", "rule failed"),
                value=rule.get("actual_value"),
                source=f"rule:{rule.get('rule_code', 'unknown')}",
                confidence=float(rule.get("weight", 1.0)),
                supports_eligibility=False,
            ))

        for c in contradictions:
            evidence_against.append(EvidenceItem(
                type="profile_field",
                description=c.get("description", "contradiction"),
                value={"profile": c.get("citizen_provided"), "document": c.get("document_says")},
                source=f"contradiction:{c.get('document_id', 'unknown')}",
                confidence=1.0 - float(c.get("delta_pct") or 0.0),
                supports_eligibility=False,
            ))

        return evidence_for, evidence_against

    @staticmethod
    def _derive_recommendation(
        verdict: str, confidence: float, blocking_contradictions: int, eligible: bool,
    ) -> tuple[str, str, str]:
        if blocking_contradictions > 0:
            return (
                "request_more_information",
                f"There {'is' if blocking_contradictions == 1 else 'are'} {blocking_contradictions} "
                f"blocking contradiction(s) between profile and documents. Ask the citizen to clarify "
                f"before any final decision.",
                "Approving without resolving contradictions could result in retroactive recovery "
                "or eligibility denial later.",
            )
        if verdict == "ineligible":
            return (
                "reject",
                "Hard requirements were not met by the citizen's profile.",
                "If the profile data is wrong, rejection may be inaccurate.",
            )
        if verdict == "insufficient_data":
            return (
                "request_more_information",
                "Missing critical fields prevented an automated determination.",
                "Decision without complete information may need to be revisited.",
            )
        if eligible and confidence >= 0.70:
            return (
                "approve",
                "All hard requirements met with reasonable confidence.",
                "If profile data was misextracted, approval may not be supportable later.",
            )
        return (
            "request_more_information",
            "AI confidence below comfortable threshold. Spot-check key fields with the citizen.",
            "Auto-approving without verification risks future eligibility issues.",
        )

    @staticmethod
    def _build_unresolved(
        missing_info: list[dict[str, Any]],
        contradictions: list[dict[str, Any]],
    ) -> list[str]:
        out: list[str] = []
        for m in missing_info[:5]:
            field = m.get("field", "?")
            why = m.get("why_needed", "")
            out.append(f"Missing: {field} — {why}")
        for c in contradictions[:3]:
            out.append(f"Contradiction: {c.get('description', 'unspecified')}")
        return out

    @staticmethod
    def _build_questions_for_citizen(
        missing_info: list[dict[str, Any]],
        contradictions: list[dict[str, Any]],
    ) -> list[str]:
        out: list[str] = []
        for m in missing_info[:4]:
            q = m.get("suggested_question")
            if q:
                out.append(q)
        for c in contradictions[:3]:
            field = c.get("field", "this field")
            citizen = c.get("citizen_provided")
            doc = c.get("document_says")
            if citizen is not None and doc is not None:
                out.append(
                    f"You told us {field} is '{citizen}', but the document shows '{doc}'. "
                    f"Which is correct?"
                )
        return out

    @staticmethod
    def _snapshot_profile(profile: Any) -> dict[str, Any]:
        if profile is None:
            return {}
        if hasattr(profile, "model_dump"):
            return profile.model_dump(mode="json")
        if isinstance(profile, dict):
            return dict(profile)
        # Plain object — best effort
        out: dict[str, Any] = {}
        for k in dir(profile):
            if k.startswith("_"):
                continue
            v = getattr(profile, k, None)
            if callable(v):
                continue
            if hasattr(v, "value") and hasattr(v, "name"):
                v = v.value
            if isinstance(v, (str, int, float, bool, type(None), list, dict)):
                out[k] = v
        return out

    @staticmethod
    def _build_one_paragraph_summary(
        *,
        profile_snapshot: dict[str, Any],
        program_code: str,
        verdict: str,
        confidence: float,
        blocking_count: int,
        ai_recommendation: str,
        citizen_id: str,
    ) -> str:
        first_name = profile_snapshot.get("first_name", "Applicant")
        age = profile_snapshot.get("age")
        state = profile_snapshot.get("state_of_residence")
        household = profile_snapshot.get("household_size")

        intro = first_name
        if age is not None:
            intro += f", {age}"
        if state:
            intro += f" in {state}"
        if household is not None:
            intro += f" (household of {household})"

        # Why is the AI stuck?
        blocker = ""
        if blocking_count > 0:
            blocker = f"{blocking_count} blocking contradiction(s) between profile and documents"
        elif confidence < 0.60:
            blocker = "very low overall confidence"
        elif confidence < 0.85:
            blocker = "moderate uncertainty in one or more rule evaluations"
        else:
            blocker = "case escalated by policy despite high AI confidence"

        rec_phrase = {
            "approve":  "approve with spot-check on key fields",
            "reject":   "uphold ineligibility",
            "request_more_information": "request additional information from citizen",
            "modify":   "modify and approve with documented exceptions",
        }.get(ai_recommendation, f"take action: {ai_recommendation}")

        return (
            f"{intro}, applying for {program_code}. "
            f"AI verdict: {verdict.replace('_', ' ')} (confidence {confidence:.0%}). "
            f"Escalated due to: {blocker}. "
            f"AI recommends to {rec_phrase}. "
            f"Reviewer to make final decision."
        )
