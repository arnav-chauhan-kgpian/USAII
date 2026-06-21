"""
AGENT 5 — APPLICATION COPILOT AGENT

Purpose: Walk the citizen through actually filing an application.
Outputs: ApplicationChecklist with document requirements, autofilled
         form sections, gaps, next actions, and submission readiness.

Example:
    >>> agent = ApplicationCopilotAgent()
    >>> result = await agent.run(
    ...     eligibility_result=snap_result,
    ...     citizen_profile=profile,
    ...     uploaded_documents=[doc1, doc2],
    ... )
    >>> result.ready_to_submit
    False
    >>> result.next_actions[0].title
    'Upload your pay stub'
"""
from __future__ import annotations

import json
from .base import BaseAgent
from ..schemas.citizen import CitizenProfile
from ..schemas.eligibility import EligibilityResult
from ..schemas.application import ApplicationChecklist
from ..prompts import APPLICATION_COPILOT_SYSTEM_PROMPT


class ApplicationCopilotAgent(BaseAgent[ApplicationChecklist]):
    name = "application_copilot"
    output_schema = ApplicationChecklist
    temperature = 0.1

    def system_prompt(self) -> str:
        return APPLICATION_COPILOT_SYSTEM_PROMPT

    async def build_user_message(
        self,
        eligibility_result: EligibilityResult,
        citizen_profile: CitizenProfile,
        uploaded_documents: list[dict] | None = None,
        application_id: str | None = None,
    ) -> str:
        docs = uploaded_documents or []
        verified_doc_types = {d["document_type"] for d in docs if d.get("status") == "verified"}
        all_doc_types     = {d["document_type"] for d in docs}

        return f"""\
# Benefit program citizen wants to apply for
- Program: {eligibility_result.program_code} — {eligibility_result.program_name}
- Agency: {eligibility_result.agency}
- AI eligibility confidence: {eligibility_result.confidence:.2f}
- Required documents (from program metadata): {eligibility_result.required_documents}
- Optional documents: {eligibility_result.optional_documents}
- Typical processing time: {eligibility_result.typical_processing_days or 'unknown'} days

# Citizen Profile
{json.dumps(citizen_profile.model_dump(mode='json'), indent=2)}

# Documents already uploaded
- Verified: {sorted(verified_doc_types) or '(none)'}
- All uploaded (any status): {sorted(all_doc_types) or '(none)'}
- Full details: {json.dumps(docs, indent=2) if docs else '(none)'}

# Application ID (if existing draft)
{application_id or '(new draft)'}

# Your task
Produce a complete ApplicationChecklist.

For document_requirements:
- One entry per required document for this program.
- Mark `status` as "verified" if already in verified set, else "missing".
- Mark `blocking: true` for required-but-not-verified items.

For form_sections:
- Produce realistic sections for {eligibility_result.program_code} (Applicant Info, Household, Income, etc.).
- Map citizen profile fields → form fields. Compute derived values (monthly_income from annual ÷ 12).
- Set field_confidence per field. If extraction_confidence was low, propagate.
- NEVER auto-fill SSN. Always leave as gap.

For gaps:
- One entry per blocking issue (missing doc, missing profile field, signature, etc.).
- For non-blocking issues, use severity="warning" or "informational".

For next_actions:
- Prioritize: missing required docs (priority 1), missing profile fields (priority 2),
  then "review and submit" (priority 3, only if 0 blocking gaps).
- Each must include cta_route mapping to a real frontend path.

For ready_to_submit:
- True only if blocking_gap_count == 0 AND all required docs verified AND no missing hard form fields.

completion_pct = (verified_required_docs + filled_required_form_fields) / (required_docs + required_form_fields) × 100.

Respond with the ApplicationChecklist JSON schema.
"""
