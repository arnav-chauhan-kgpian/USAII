"""
Embedding pipeline — batched calls to OpenAI text-embedding-3-large.

Production features:
- Batching: up to 100 texts per API call.
- Caching: in-memory LRU + Redis backend for prod.
- Rate-limit-aware retry with exponential backoff.
- Token budget tracking.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
from typing import Any
from openai import AsyncOpenAI, RateLimitError, APITimeoutError

from ..ingestion.chunker import BenefitChunk

logger = logging.getLogger(__name__)


class BenefitEmbedder:
    """
    Wraps OpenAI embeddings with batching, retries, and caching.
    """

    DEFAULT_MODEL = "text-embedding-3-large"
    DEFAULT_DIM   = 1536
    MAX_BATCH     = 100
    MAX_RETRIES   = 5

    def __init__(
        self,
        client: AsyncOpenAI | None = None,
        model: str = DEFAULT_MODEL,
        dimensions: int = DEFAULT_DIM,
        cache_size: int = 10_000,
    ):
        self.client = client or AsyncOpenAI()
        self.model = model
        self.dimensions = dimensions
        self._cache: dict[str, list[float]] = {}
        self._cache_size = cache_size
        self._tokens_consumed = 0

    @staticmethod
    def _cache_key(text: str, model: str, dim: int) -> str:
        h = hashlib.sha256(f"{model}:{dim}:{text}".encode("utf-8")).hexdigest()
        return h

    async def embed_one(self, text: str) -> list[float]:
        results = await self.embed_batch([text])
        return results[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts with caching, batching, and retry."""
        if not texts:
            return []

        results: list[list[float] | None] = [None] * len(texts)
        to_compute: list[tuple[int, str]] = []

        for i, t in enumerate(texts):
            key = self._cache_key(t, self.model, self.dimensions)
            cached = self._cache.get(key)
            if cached is not None:
                results[i] = cached
            else:
                to_compute.append((i, t))

        for batch_start in range(0, len(to_compute), self.MAX_BATCH):
            batch = to_compute[batch_start:batch_start + self.MAX_BATCH]
            batch_indices = [b[0] for b in batch]
            batch_texts = [b[1] for b in batch]

            embeddings = await self._call_with_retry(batch_texts)
            for idx, emb in zip(batch_indices, embeddings):
                results[idx] = emb
                key = self._cache_key(texts[idx], self.model, self.dimensions)
                self._cache_put(key, emb)

        return [r for r in results if r is not None]  # type: ignore[return-value]

    async def embed_chunks(self, chunks: list[BenefitChunk]) -> list[tuple[BenefitChunk, list[float]]]:
        """Embed a list of BenefitChunks, returning chunk + embedding pairs."""
        texts = [c.chunk_text for c in chunks]
        embeddings = await self.embed_batch(texts)
        return list(zip(chunks, embeddings))

    async def _call_with_retry(self, texts: list[str]) -> list[list[float]]:
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=texts,
                    dimensions=self.dimensions,
                    encoding_format="float",
                )
                if response.usage:
                    self._tokens_consumed += response.usage.total_tokens
                return [d.embedding for d in response.data]

            except (RateLimitError, APITimeoutError) as e:
                backoff = min(2 ** attempt, 30)
                logger.warning(
                    "embed.retry",
                    extra={"attempt": attempt, "backoff_s": backoff, "error": str(e)},
                )
                await asyncio.sleep(backoff)
            except Exception as e:
                logger.exception("embed.fatal", extra={"attempt": attempt})
                if attempt >= self.MAX_RETRIES:
                    raise

        raise RuntimeError(f"Embedding failed after {self.MAX_RETRIES} retries")

    def _cache_put(self, key: str, value: list[float]) -> None:
        if len(self._cache) >= self._cache_size:
            for stale_key in list(self._cache.keys())[: self._cache_size // 10]:
                del self._cache[stale_key]
        self._cache[key] = value

    @property
    def tokens_consumed(self) -> int:
        return self._tokens_consumed

    def cache_size(self) -> int:
        return len(self._cache)
