"""
Benefits-specific chunking strategy.

Unlike generic recursive-character chunking, we chunk a Benefit by SEMANTIC SECTION:
each section type produces its own chunks so the retriever can semantically match
"how do I apply" → application_process chunks rather than mixing with eligibility chunks.

Chunk types:
    overview              — name, description, eligibility_summary (the "what is this")
    eligibility           — each rule becomes its own chunk
    application_process   — steps, deadlines, processing time
    documents             — required documents + verification
    faq                   — generated Q&A pairs for common queries
    rule                  — fine-grained per-rule chunk (for precise rule retrieval)
"""
from __future__ import annotations

import re
from enum import Enum
from typing import Any, Iterator
from pydantic import BaseModel, Field

from ..entities import (
    Benefit, EligibilityRule, DocumentRequirement, ApplicationProcess,
)


class ChunkType(str, Enum):
    OVERVIEW             = "overview"
    ELIGIBILITY          = "eligibility"
    APPLICATION_PROCESS  = "application_process"
    DOCUMENTS            = "documents"
    FAQ                  = "faq"
    RULE                 = "rule"


class BenefitChunk(BaseModel):
    """A single chunk ready for embedding."""
    source_type: str = Field(..., description="benefit | rule | document | application | faq")
    source_id: str
    benefit_id: str
    chunk_type: ChunkType
    chunk_index: int
    chunk_text: str
    chunk_tokens: int = 0     # filled by embedder

    # Denormalized metadata for pre-filter
    state: str | None = None
    program_type: str | None = None
    federal_or_state: str | None = None
    tags: list[str] = Field(default_factory=list)

    # Additional metadata
    metadata: dict[str, Any] = Field(default_factory=dict)


# ─── Token estimation (avoid tiktoken dependency in hot path) ────────────────

def _estimate_tokens(text: str) -> int:
    """Approximate token count — ~4 chars per token average for English."""
    return max(1, len(text) // 4)


# ─── Token-aware splitter ────────────────────────────────────────────────────

def _split_with_overlap(text: str, target_tokens: int = 320, overlap_tokens: int = 50) -> list[str]:
    """
    Split long text into overlapping chunks at sentence boundaries.

    Sentence-aware. Falls back to character split for sentences longer than target.
    """
    if _estimate_tokens(text) <= target_tokens:
        return [text]

    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for sent in sentences:
        sent_tokens = _estimate_tokens(sent)
        if current_tokens + sent_tokens > target_tokens and current:
            chunks.append(" ".join(current))
            overlap_sents: list[str] = []
            o = 0
            for s in reversed(current):
                t = _estimate_tokens(s)
                if o + t > overlap_tokens:
                    break
                overlap_sents.insert(0, s)
                o += t
            current = overlap_sents + [sent]
            current_tokens = sum(_estimate_tokens(s) for s in current)
        else:
            current.append(sent)
            current_tokens += sent_tokens

    if current:
        chunks.append(" ".join(current))
    return chunks


# ─── The chunker ─────────────────────────────────────────────────────────────

class BenefitChunker:
    """
    Produces semantic chunks from a Benefit and its related entities.

    Each chunk is self-contained — it includes enough context that a user
    finding it via search can understand what program it's about, even
    without retrieving the parent Benefit.
    """

    def __init__(
        self,
        target_tokens_per_chunk: int = 320,
        overlap_tokens: int = 50,
        include_faqs: bool = True,
    ):
        self.target_tokens = target_tokens_per_chunk
        self.overlap_tokens = overlap_tokens
        self.include_faqs = include_faqs

    def chunk_benefit(
        self,
        benefit: Benefit,
        rules: list[EligibilityRule],
        documents: list[DocumentRequirement],
        application: ApplicationProcess | None,
    ) -> list[BenefitChunk]:
        """Full chunk set for a Benefit and all its related entities."""
        chunks: list[BenefitChunk] = []
        chunks.extend(self._chunk_overview(benefit))
        chunks.extend(self._chunk_eligibility(benefit, rules))
        chunks.extend(self._chunk_rules(benefit, rules))
        if documents:
            chunks.extend(self._chunk_documents(benefit, documents))
        if application:
            chunks.extend(self._chunk_application(benefit, application))
        if self.include_faqs:
            chunks.extend(self._chunk_faqs(benefit, rules, documents, application))

        for i, c in enumerate(chunks):
            c.chunk_tokens = _estimate_tokens(c.chunk_text)
        return chunks

    # ─── Section: overview ──────────────────────────────────────────────────

    def _chunk_overview(self, benefit: Benefit) -> Iterator[BenefitChunk]:
        ba = benefit.benefit_amount
        if ba.type == "fixed" and ba.value is not None:
            value_str = f"${ba.value:.0f} {ba.unit.replace('_', ' ')}"
        elif ba.type == "range" and ba.min_value is not None and ba.max_value is not None:
            value_str = f"${ba.min_value:.0f}–${ba.max_value:.0f} {ba.unit.replace('_', ' ')}"
        elif ba.type == "formula":
            value_str = f"Calculated based on need ({ba.formula_explanation or 'varies'})"
        else:
            value_str = "Varies"

        alt_names_str = ""
        if benefit.alternative_names:
            alt_names_str = f"Also known as: {', '.join(benefit.alternative_names)}.\n"

        text = (
            f"# {benefit.name} ({benefit.program_code})\n"
            f"{alt_names_str}"
            f"Administered by: {benefit.agency}.\n"
            f"Level: {benefit.federal_or_state}"
            f"{f' / {benefit.state}' if benefit.state else ''}.\n"
            f"Program type: {benefit.program_type.value.replace('_', ' ').title()}.\n"
            f"Benefit value: {value_str}.\n"
            f"Renewal: {benefit.renewal_frequency.value}.\n\n"
            f"## What it is\n{benefit.description}\n\n"
            f"## Who qualifies (summary)\n{benefit.eligibility_summary}"
        )

        for i, sub in enumerate(_split_with_overlap(text, self.target_tokens, self.overlap_tokens)):
            yield BenefitChunk(
                source_type="benefit",
                source_id=benefit.id,
                benefit_id=benefit.id,
                chunk_type=ChunkType.OVERVIEW,
                chunk_index=i,
                chunk_text=sub,
                state=benefit.state,
                program_type=benefit.program_type.value,
                federal_or_state=benefit.federal_or_state,
                tags=list(benefit.tags),
                metadata={
                    "program_code": benefit.program_code,
                    "program_name": benefit.name,
                    "alternative_names": benefit.alternative_names,
                },
            )

    # ─── Section: eligibility (aggregated) ───────────────────────────────────

    def _chunk_eligibility(self, benefit: Benefit, rules: list[EligibilityRule]) -> Iterator[BenefitChunk]:
        if not rules:
            return

        hard = [r for r in rules if r.is_hard_requirement]
        soft = [r for r in rules if not r.is_hard_requirement]
        lines = [
            f"# Eligibility for {benefit.name} ({benefit.program_code})",
            "",
            "## Hard requirements (must be met)",
        ]
        for r in hard:
            cite = f" [{r.regulatory_citation}]" if r.regulatory_citation else ""
            lines.append(f"- **{r.rule_type.value}**: {r.description}{cite}")

        if soft:
            lines.append("\n## Other factors considered")
            for r in soft:
                cite = f" [{r.regulatory_citation}]" if r.regulatory_citation else ""
                lines.append(f"- **{r.rule_type.value}**: {r.description}{cite}")

        text = "\n".join(lines)
        for i, sub in enumerate(_split_with_overlap(text, self.target_tokens, self.overlap_tokens)):
            yield BenefitChunk(
                source_type="benefit",
                source_id=benefit.id,
                benefit_id=benefit.id,
                chunk_type=ChunkType.ELIGIBILITY,
                chunk_index=i,
                chunk_text=sub,
                state=benefit.state,
                program_type=benefit.program_type.value,
                federal_or_state=benefit.federal_or_state,
                tags=list(benefit.tags),
                metadata={
                    "program_code": benefit.program_code,
                    "hard_rule_count": len(hard),
                    "soft_rule_count": len(soft),
                },
            )

    # ─── Section: per-rule fine-grained chunks ───────────────────────────────

    def _chunk_rules(self, benefit: Benefit, rules: list[EligibilityRule]) -> Iterator[BenefitChunk]:
        for r in rules:
            text = self._format_rule_chunk(benefit, r)
            yield BenefitChunk(
                source_type="rule",
                source_id=r.id,
                benefit_id=benefit.id,
                chunk_type=ChunkType.RULE,
                chunk_index=0,
                chunk_text=text,
                state=benefit.state,
                program_type=benefit.program_type.value,
                federal_or_state=benefit.federal_or_state,
                tags=list(benefit.tags) + [r.rule_type.value],
                metadata={
                    "program_code": benefit.program_code,
                    "rule_code": r.rule_code,
                    "rule_type": r.rule_type.value,
                    "is_hard_requirement": r.is_hard_requirement,
                    "citation": r.regulatory_citation,
                    "operator": r.operator,
                    "threshold_value": r.threshold_value,
                    "threshold_unit": r.threshold_unit,
                },
            )

    def _format_rule_chunk(self, benefit: Benefit, rule: EligibilityRule) -> str:
        parts: list[str] = [
            f"Rule: {rule.description}",
            f"Program: {benefit.name} ({benefit.program_code})",
            f"Rule type: {rule.rule_type.value}",
            f"Hard requirement: {'yes' if rule.is_hard_requirement else 'no (weighted)'}",
        ]
        if rule.regulatory_citation:
            parts.append(f"Regulatory citation: {rule.regulatory_citation}")
        if rule.operator and rule.threshold_value is not None and rule.threshold_unit:
            parts.append(f"Threshold: {rule.operator} {rule.threshold_value} {rule.threshold_unit}")
        if rule.income_limit:
            il = rule.income_limit
            parts.append(
                f"Income limit: {il.gross_or_net} income {il.value} {il.unit} "
                f"(household-size adjusted: {il.household_size_adjusted})"
            )
        if rule.citizenship_requirement:
            parts.append(f"Allowed citizenship statuses: {', '.join(rule.citizenship_requirement)}")
        if rule.age_requirement:
            parts.append(f"Age requirement: {rule.age_requirement}")
        if rule.special_conditions:
            parts.append("Special conditions: " + "; ".join(rule.special_conditions))
        return "\n".join(parts)

    # ─── Section: documents ──────────────────────────────────────────────────

    def _chunk_documents(self, benefit: Benefit, documents: list[DocumentRequirement]) -> Iterator[BenefitChunk]:
        lines = [
            f"# Required documents for {benefit.name} ({benefit.program_code})",
            "",
        ]
        for d in documents:
            req_str = "Required" if d.required else "Optional"
            alt_str = f" Alternatives: {', '.join(d.alternatives)}." if d.alternatives else ""
            ex_str = f" Examples: {', '.join(d.example_documents)}." if d.example_documents else ""
            verify_str = f" Verification: {d.verification_type.value.replace('_', ' ')}."
            lines.append(
                f"- **{d.name}** ({req_str}). "
                f"{d.description or ''}{verify_str}{alt_str}{ex_str}"
            )

        text = "\n".join(lines)
        for i, sub in enumerate(_split_with_overlap(text, self.target_tokens, self.overlap_tokens)):
            yield BenefitChunk(
                source_type="benefit",
                source_id=benefit.id,
                benefit_id=benefit.id,
                chunk_type=ChunkType.DOCUMENTS,
                chunk_index=i,
                chunk_text=sub,
                state=benefit.state,
                program_type=benefit.program_type.value,
                federal_or_state=benefit.federal_or_state,
                tags=list(benefit.tags) + ["documents"],
                metadata={
                    "program_code": benefit.program_code,
                    "document_count": len(documents),
                    "document_types": [d.document_type for d in documents],
                },
            )

    # ─── Section: application process ────────────────────────────────────────

    def _chunk_application(self, benefit: Benefit, app: ApplicationProcess) -> Iterator[BenefitChunk]:
        channels: list[str] = []
        if app.online_available: channels.append(f"Online ({app.online_url or 'see official site'})")
        if app.phone_available:  channels.append(f"Phone ({app.phone_number or 'see official site'})")
        if app.in_person_available: channels.append("In person")

        lines = [
            f"# How to apply for {benefit.name} ({benefit.program_code})",
            "",
            f"Estimated total time: {app.estimated_total_minutes or 'varies'} minutes.",
            f"Typical processing time: {app.typical_processing_days or 'varies'} days.",
            f"Application channels: {', '.join(channels) or 'see official site'}.",
            "",
        ]

        if app.expedited_processing_available:
            lines.append(f"**Expedited processing available** when: {', '.join(app.expedited_criteria) or 'urgent need'}.")
            lines.append("")

        if app.steps:
            lines.append("## Steps")
            for step in sorted(app.steps, key=lambda s: s.order):
                est = f" (~{step.estimated_minutes} min)" if step.estimated_minutes else ""
                lines.append(f"{step.order}. **{step.title}**{est}: {step.description}")
            lines.append("")

        if app.deadlines:
            lines.append("## Deadlines")
            for d in app.deadlines:
                lines.append(f"- {d}")

        text = "\n".join(lines)
        for i, sub in enumerate(_split_with_overlap(text, self.target_tokens, self.overlap_tokens)):
            yield BenefitChunk(
                source_type="application",
                source_id=app.id,
                benefit_id=benefit.id,
                chunk_type=ChunkType.APPLICATION_PROCESS,
                chunk_index=i,
                chunk_text=sub,
                state=benefit.state,
                program_type=benefit.program_type.value,
                federal_or_state=benefit.federal_or_state,
                tags=list(benefit.tags) + ["how_to_apply"],
                metadata={
                    "program_code": benefit.program_code,
                    "online_available": app.online_available,
                    "phone_available": app.phone_available,
                    "expedited_available": app.expedited_processing_available,
                    "processing_days": app.typical_processing_days,
                },
            )

    # ─── Section: FAQs (synthetic Q&A pairs for common queries) ──────────────

    def _chunk_faqs(
        self,
        benefit: Benefit,
        rules: list[EligibilityRule],
        documents: list[DocumentRequirement],
        application: ApplicationProcess | None,
    ) -> Iterator[BenefitChunk]:
        """
        Generate synthetic Q&A pairs to improve retrieval recall on conversational queries.

        Citizens phrase questions like "do I qualify for food stamps?" — but the actual
        program text says "SNAP eligibility". FAQ chunks bridge that gap.
        """
        faqs: list[tuple[str, str]] = []

        # What is it?
        alt_q = ""
        if benefit.alternative_names:
            alt_q = f" (also called {' or '.join(benefit.alternative_names)})"
        faqs.append((
            f"What is {benefit.name}{alt_q}?",
            f"{benefit.name} is {benefit.description}",
        ))

        # Income-based FAQ
        income_rules = [r for r in rules if r.rule_type.value == "income"]
        if income_rules:
            r = income_rules[0]
            faqs.append((
                f"What's the income limit for {benefit.program_code}?",
                f"{benefit.program_code}: {r.description}"
                + (f" Reference: {r.regulatory_citation}" if r.regulatory_citation else ""),
            ))

        # Citizenship FAQ
        citizen_rules = [r for r in rules if r.rule_type.value == "citizenship"]
        if citizen_rules:
            faqs.append((
                f"Do I need to be a US citizen for {benefit.program_code}?",
                citizen_rules[0].description,
            ))

        # Documents FAQ
        if documents:
            req = [d.name for d in documents if d.required][:5]
            faqs.append((
                f"What documents do I need to apply for {benefit.program_code}?",
                f"You'll typically need: {', '.join(req)}.",
            ))

        # Application FAQ
        if application:
            faqs.append((
                f"How do I apply for {benefit.program_code}?",
                f"You can apply for {benefit.program_code} "
                + ("online" if application.online_available else "")
                + (" or by phone" if application.phone_available else "")
                + (" or in person" if application.in_person_available else "")
                + (f". Typical processing time: {application.typical_processing_days} days." if application.typical_processing_days else ".")
            ))

            if application.expedited_processing_available:
                faqs.append((
                    f"Can I get {benefit.program_code} expedited?",
                    f"Yes — expedited processing is available when: {', '.join(application.expedited_criteria)}.",
                ))

        # Combined FAQ chunk text (each Q&A is a unit; LLM can match by question or answer)
        for idx, (q, a) in enumerate(faqs):
            text = f"Q: {q}\nA: {a}"
            yield BenefitChunk(
                source_type="faq",
                source_id=f"{benefit.id}_faq_{idx}",
                benefit_id=benefit.id,
                chunk_type=ChunkType.FAQ,
                chunk_index=idx,
                chunk_text=text,
                state=benefit.state,
                program_type=benefit.program_type.value,
                federal_or_state=benefit.federal_or_state,
                tags=list(benefit.tags) + ["faq"],
                metadata={
                    "program_code": benefit.program_code,
                    "question": q,
                },
            )
