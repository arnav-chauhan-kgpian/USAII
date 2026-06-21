"""RAG service — embeds queries, hits pgvector, reranks."""
from __future__ import annotations

import logging
import os
from typing import Any
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class RAGService:
    """
    Retrieval-Augmented Generation service.

    Production wiring expects:
    - Postgres connection (with pgvector extension) for ANN search.
    - benefits + eligibility_rules + benefit_embeddings tables populated.
    """

    def __init__(
        self,
        client: AsyncOpenAI | None = None,
        embedding_model: str = "text-embedding-3-large",
        embedding_dim: int = 1536,
        db_pool: Any | None = None,
    ):
        self.client = client or AsyncOpenAI()
        self.embedding_model = embedding_model
        self.embedding_dim = embedding_dim
        self.db = db_pool

    async def embed(self, text: str) -> list[float]:
        response = await self.client.embeddings.create(
            model=self.embedding_model,
            input=text,
            dimensions=self.embedding_dim,
        )
        return response.data[0].embedding

    async def find_relevant_programs(
        self,
        profile_summary: str,
        state_code: str | None = None,
        top_k: int = 15,
    ) -> list[dict]:
        """
        Search benefit_embeddings + JOIN benefits for the top-K most relevant programs
        given a citizen profile summary.

        SQL (target shape):
            SELECT DISTINCT ON (b.id)
                b.id, b.program_code, b.program_name, b.agency, b.level,
                b.description, b.eligibility_summary, b.required_documents,
                (be.embedding <=> $1) AS distance
            FROM benefit_embeddings be
            JOIN benefits b ON be.benefit_id = b.id
            WHERE b.is_active = TRUE
              AND (b.level = 'federal' OR b.state_code = $2 OR b.state_code IS NULL)
            ORDER BY b.id, be.embedding <=> $1
            LIMIT $3;
        """
        if not self.db:
            return []
        embedding = await self.embed(profile_summary)
        # Production: execute SQL with embedding + state_code.
        return []

    async def retrieve_rules(
        self,
        program_code: str,
        profile_summary: str,
        top_k: int = 12,
    ) -> list[dict]:
        """
        Retrieve the top-K most relevant eligibility rules for a specific program.

        SQL:
            SELECT er.*, (be.embedding <=> $1) AS distance
            FROM eligibility_rules er
            JOIN benefits b ON er.benefit_id = b.id
            LEFT JOIN benefit_embeddings be ON be.rule_id = er.id
            WHERE b.program_code = $2 AND er.is_active = TRUE
            ORDER BY distance NULLS LAST
            LIMIT $3;
        """
        if not self.db:
            return []
        await self.embed(profile_summary)
        return []
