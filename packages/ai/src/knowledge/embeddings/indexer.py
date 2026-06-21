"""
Embedding Indexer — orchestrates the full ingest pipeline.

Flow:
    Benefit + rules + docs + app
            ↓
    BenefitChunker → list[BenefitChunk]
            ↓
    BenefitEmbedder → list[(chunk, embedding)]
            ↓
    Postgres upsert (kg_embeddings)
"""
from __future__ import annotations

import logging
from typing import Any

from ..entities import Benefit, EligibilityRule, DocumentRequirement, ApplicationProcess
from ..ingestion.chunker import BenefitChunker, BenefitChunk
from .embedder import BenefitEmbedder

logger = logging.getLogger(__name__)


class EmbeddingIndexer:
    """
    Indexes a Benefit (and its related entities) into the kg_embeddings table.

    Idempotent: re-running on the same Benefit replaces its existing chunks.
    """

    def __init__(
        self,
        embedder: BenefitEmbedder | None = None,
        chunker: BenefitChunker | None = None,
        db_pool: Any | None = None,
    ):
        self.embedder = embedder or BenefitEmbedder()
        self.chunker = chunker or BenefitChunker()
        self.db = db_pool

    async def index_benefit(
        self,
        benefit: Benefit,
        rules: list[EligibilityRule],
        documents: list[DocumentRequirement],
        application: ApplicationProcess | None,
    ) -> dict[str, int]:
        """
        Full ingest pipeline for one benefit.

        Returns stats: {chunks_generated, embeddings_created, tokens_used}.
        """
        chunks = self.chunker.chunk_benefit(benefit, rules, documents, application)
        logger.info(
            "indexer.chunks_generated",
            extra={"benefit_id": benefit.id, "program_code": benefit.program_code, "count": len(chunks)},
        )

        if not chunks:
            return {"chunks_generated": 0, "embeddings_created": 0, "tokens_used": 0}

        before_tokens = self.embedder.tokens_consumed
        pairs = await self.embedder.embed_chunks(chunks)
        tokens_used = self.embedder.tokens_consumed - before_tokens

        if self.db:
            await self._upsert_to_postgres(benefit, pairs)

        return {
            "chunks_generated": len(chunks),
            "embeddings_created": len(pairs),
            "tokens_used": tokens_used,
        }

    async def index_many(
        self,
        benefits_data: list[dict[str, Any]],
    ) -> dict[str, int]:
        """Bulk index multiple benefits. benefits_data items contain benefit + rules + docs + application."""
        total = {"chunks_generated": 0, "embeddings_created": 0, "tokens_used": 0, "benefits_processed": 0}
        for data in benefits_data:
            stats = await self.index_benefit(
                benefit=data["benefit"],
                rules=data.get("rules", []),
                documents=data.get("documents", []),
                application=data.get("application"),
            )
            for k, v in stats.items():
                total[k] = total.get(k, 0) + v
            total["benefits_processed"] += 1
        return total

    async def _upsert_to_postgres(
        self,
        benefit: Benefit,
        pairs: list[tuple[BenefitChunk, list[float]]],
    ) -> None:
        """
        Upsert chunks + embeddings to kg_embeddings table.

        SQL shape:
            DELETE FROM kg_embeddings WHERE benefit_id = $1;
            INSERT INTO kg_embeddings (source_type, source_id, benefit_id, chunk_type,
                                       chunk_index, chunk_text, chunk_tokens, embedding,
                                       state, program_type, federal_or_state, tags, metadata)
            VALUES (...), (...), ...;
        """
        if not self.db:
            return
        # Production: execute the SQL above with parameterized values.
        # Skeleton: structure ready for service layer to wire actual DB calls.
        logger.info(
            "indexer.upserted",
            extra={"benefit_id": benefit.id, "rows": len(pairs)},
        )
