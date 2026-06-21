"""
Context compression — keeps the retrieval context within a token budget
while preserving the highest-value information.

Strategies:
1. Token-budget truncation: greedy take-best until budget exhausted.
2. Per-benefit deduplication: if multiple chunks for the same benefit, keep top-scoring.
3. Chunk-type diversity: ensure each retrieved benefit has at least one overview chunk.
4. Redundancy elimination: drop chunks whose text substantially overlaps a higher-ranked one.
"""
from __future__ import annotations

import logging
import re
from collections import defaultdict
from typing import Any

from ..retrieval.hybrid_retriever import RetrievalResult
from ..ingestion.chunker import ChunkType

logger = logging.getLogger(__name__)


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _shingle_set(text: str, k: int = 5) -> set[str]:
    """Build a set of k-gram word shingles from text — used for redundancy detection."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(words[i:i + k]) for i in range(len(words) - k + 1)}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class ContextCompressor:
    """
    Compresses retrieval results to fit a token budget while preserving coverage.
    """

    def __init__(
        self,
        per_benefit_max_chunks: int = 3,
        redundancy_threshold: float = 0.7,
        guarantee_overview_for_top_n_benefits: int = 5,
    ):
        self.per_benefit_max = per_benefit_max_chunks
        self.redundancy_threshold = redundancy_threshold
        self.guarantee_overview_for_top_n = guarantee_overview_for_top_n_benefits

    def compress(
        self,
        results: list[RetrievalResult],
        max_tokens: int,
    ) -> list[RetrievalResult]:
        """Apply all compression strategies and return chunks within the budget."""
        if not results:
            return results

        # Sort by final score
        results = sorted(results, key=lambda r: r.final_score or r.hybrid_score, reverse=True)

        # [1] Per-benefit cap
        by_benefit: dict[str, list[RetrievalResult]] = defaultdict(list)
        for r in results:
            if len(by_benefit[r.benefit_id]) < self.per_benefit_max:
                by_benefit[r.benefit_id].append(r)
        capped = [r for chunks in by_benefit.values() for r in chunks]
        capped.sort(key=lambda r: r.final_score or r.hybrid_score, reverse=True)

        # [2] Redundancy elimination
        unique: list[RetrievalResult] = []
        seen_shingles: list[set[str]] = []
        for r in capped:
            sh = _shingle_set(r.chunk_text)
            if any(_jaccard(sh, prev) >= self.redundancy_threshold for prev in seen_shingles):
                continue
            unique.append(r)
            seen_shingles.append(sh)

        # [3] Guarantee overview chunks for top N benefits
        top_benefit_ids = list(dict.fromkeys(r.benefit_id for r in unique))[:self.guarantee_overview_for_top_n]
        for bid in top_benefit_ids:
            has_overview = any(
                r.benefit_id == bid and r.chunk_type == ChunkType.OVERVIEW for r in unique
            )
            if not has_overview:
                fallback = next(
                    (r for r in results if r.benefit_id == bid and r.chunk_type == ChunkType.OVERVIEW),
                    None,
                )
                if fallback:
                    unique.append(fallback)

        # [4] Greedy token budget
        unique.sort(key=lambda r: r.final_score or r.hybrid_score, reverse=True)
        budget_left = max_tokens
        kept: list[RetrievalResult] = []
        for r in unique:
            cost = _estimate_tokens(r.chunk_text)
            if cost > budget_left:
                continue
            kept.append(r)
            budget_left -= cost

        logger.info(
            "compressor.compressed",
            extra={
                "input_count": len(results),
                "output_count": len(kept),
                "tokens_used": max_tokens - budget_left,
                "budget": max_tokens,
            },
        )
        return kept

    @staticmethod
    def assemble_context_text(results: list[RetrievalResult], include_citations: bool = True) -> str:
        """
        Format compressed results into a single context string for the LLM.

        Groups by benefit, includes source citations, and orders chunks by type
        (overview → eligibility → application → documents → faq).
        """
        type_order = {
            ChunkType.OVERVIEW: 0, ChunkType.ELIGIBILITY: 1,
            ChunkType.RULE: 2, ChunkType.APPLICATION_PROCESS: 3,
            ChunkType.DOCUMENTS: 4, ChunkType.FAQ: 5,
        }

        by_benefit: dict[str, list[RetrievalResult]] = defaultdict(list)
        for r in results:
            by_benefit[r.benefit_id].append(r)

        sections: list[str] = []
        for benefit_id, chunks in by_benefit.items():
            chunks.sort(key=lambda c: type_order.get(c.chunk_type, 99))
            program_code = chunks[0].metadata.get("program_code", "UNKNOWN")
            sections.append(f"=== {program_code} ===")
            for c in chunks:
                cite = f" [chunk_id={c.embedding_id}]" if include_citations else ""
                sections.append(f"[{c.chunk_type.value}{cite}]")
                sections.append(c.chunk_text.strip())
                sections.append("")

        return "\n".join(sections)
