"""
Cross-encoder reranking — recomputes relevance with full query-document attention.

Two implementations:
- CrossEncoderReranker: uses a local sentence-transformers cross-encoder (BGE/MS-MARCO).
- LLMReranker: uses GPT-4.1 to score query-document pairs (fallback when no cross-encoder available).

Both run AFTER fusion to score the top-N candidates with a more expensive but more accurate model.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Protocol

from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from ..retrieval.hybrid_retriever import RetrievalResult

logger = logging.getLogger(__name__)


class Reranker(Protocol):
    async def rerank(self, query: str, candidates: list[RetrievalResult]) -> list[RetrievalResult]: ...


# ─── Cross-encoder (local model) ─────────────────────────────────────────────

class CrossEncoderReranker:
    """
    Wraps a sentence-transformers cross-encoder (e.g. BAAI/bge-reranker-base or
    cross-encoder/ms-marco-MiniLM-L-12-v2).

    Cross-encoders are ~100× slower than bi-encoders per pair but produce much
    more accurate relevance scores because the model sees query and document jointly.
    """

    DEFAULT_MODEL = "BAAI/bge-reranker-base"

    def __init__(self, model_name: str = DEFAULT_MODEL, batch_size: int = 32, device: str = "cpu"):
        self.model_name = model_name
        self.batch_size = batch_size
        self.device = device
        self._model: Any = None

    def _load_model(self) -> None:
        if self._model is not None:
            return
        try:
            from sentence_transformers import CrossEncoder
            self._model = CrossEncoder(self.model_name, device=self.device)
        except ImportError:
            logger.warning("sentence-transformers not installed; CrossEncoderReranker disabled")
            self._model = "unavailable"

    async def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
    ) -> list[RetrievalResult]:
        if not candidates:
            return candidates

        self._load_model()
        if self._model == "unavailable":
            return candidates

        loop = asyncio.get_event_loop()
        pairs = [(query, c.chunk_text) for c in candidates]

        scores = await loop.run_in_executor(
            None,
            lambda: self._model.predict(pairs, batch_size=self.batch_size, show_progress_bar=False),
        )

        for c, s in zip(candidates, scores):
            c.rerank_score = float(s)

        candidates.sort(key=lambda c: c.rerank_score or c.hybrid_score, reverse=True)
        return candidates


# ─── LLM reranker (fallback / no model dependency) ────────────────────────────

class _RerankScore(BaseModel):
    embedding_id: str
    relevance_score: float = Field(..., ge=0.0, le=1.0)
    reasoning: str | None = None


class _RerankBatch(BaseModel):
    scores: list[_RerankScore]


class LLMReranker:
    """
    LLM-based reranker — uses GPT-4.1 with structured output to score query-document pairs.

    Slower and more expensive than a cross-encoder, but produces high-quality
    relevance signals and works without an additional model dependency.
    """

    def __init__(self, client: AsyncOpenAI | None = None, model: str = "gpt-4.1", batch_size: int = 10):
        self.client = client or AsyncOpenAI()
        self.model = model
        self.batch_size = batch_size

    async def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
    ) -> list[RetrievalResult]:
        if not candidates:
            return candidates

        # Process in batches to control cost & latency
        for start in range(0, len(candidates), self.batch_size):
            batch = candidates[start:start + self.batch_size]
            batch_scores = await self._score_batch(query, batch)
            for c, s in zip(batch, batch_scores):
                c.rerank_score = s

        candidates.sort(key=lambda c: c.rerank_score or c.hybrid_score, reverse=True)
        return candidates

    async def _score_batch(self, query: str, batch: list[RetrievalResult]) -> list[float]:
        docs_text = "\n\n".join(
            f"--- Document {i} (id: {c.embedding_id}) ---\n"
            f"Type: {c.chunk_type.value}\n"
            f"Text: {c.chunk_text[:800]}"
            for i, c in enumerate(batch)
        )

        prompt = f"""\
You are a relevance judge for a public benefits search system.

User query: "{query}"

Score each document below for relevance to the user query.
- 1.0 = directly answers the query
- 0.7 = highly relevant supporting info
- 0.4 = tangentially related
- 0.0 = irrelevant

For each document, return the embedding_id and a relevance_score in [0.0, 1.0].

{docs_text}
"""
        try:
            response = await self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                response_format=_RerankBatch,
            )
            parsed = response.choices[0].message.parsed
            if parsed is None:
                return [c.hybrid_score for c in batch]

            id_to_score = {s.embedding_id: s.relevance_score for s in parsed.scores}
            return [id_to_score.get(c.embedding_id, c.hybrid_score) for c in batch]

        except Exception:
            logger.exception("llm_reranker.failure")
            return [c.hybrid_score for c in batch]
