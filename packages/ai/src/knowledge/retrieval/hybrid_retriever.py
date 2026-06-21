"""
Hybrid Retrieval Engine.

Pipeline:
    User Query
        ↓
    [1] Metadata filter   — pre-mask the corpus by structured filters
        ↓
    [2] Vector search     — pgvector ANN over the filtered set
        ↓
    [3] BM25 search       — keyword recall over the same filtered set
        ↓
    [4] Reciprocal Rank Fusion (RRF) — merge ranked lists deterministically
        ↓
    [5] Graph expansion   — add related-benefit chunks via the knowledge graph
        ↓
    [6] Cross-encoder rerank — semantic reranking with query-document pairs
        ↓
    [7] Context compression — strip redundancy, keep token budget
        ↓
    Top-K returned to agents
"""
from __future__ import annotations

import logging
from typing import Any
from pydantic import BaseModel, Field

from ..entities import BenefitType
from ..graph.benefits_graph import BenefitsKnowledgeGraph
from ..graph.traversal import GraphTraversal
from ..embeddings.embedder import BenefitEmbedder
from ..ingestion.chunker import ChunkType
from .filters import MetadataFilter
from .bm25 import BM25Index

logger = logging.getLogger(__name__)


# ─── Query & Result schemas ──────────────────────────────────────────────────

class RetrievalQuery(BaseModel):
    """A retrieval request — query text + filters + tuning knobs."""
    query_text: str
    filter: MetadataFilter | None = None
    top_k: int = Field(10, ge=1, le=100)
    vector_top_k: int = Field(30, ge=1, le=200, description="Candidates from vector search before fusion")
    bm25_top_k: int = Field(30, ge=1, le=200, description="Candidates from BM25 before fusion")
    vector_weight: float = Field(0.6, ge=0.0, le=1.0)
    bm25_weight:   float = Field(0.4, ge=0.0, le=1.0)
    rrf_k: int = Field(60, ge=1, description="Reciprocal Rank Fusion k constant")

    # Graph expansion
    enable_graph_expansion: bool = True
    graph_hops: int = Field(1, ge=0, le=3)

    # Reranking
    enable_reranking: bool = True
    rerank_top_n: int = Field(20, ge=1, le=100)

    # Context compression
    enable_compression: bool = True
    max_context_tokens: int = Field(3000, ge=500, le=16000)

    # Chunk type bias
    boost_chunk_types: dict[ChunkType, float] = Field(default_factory=dict)


class RetrievalResult(BaseModel):
    """A single retrieved chunk + scoring breakdown."""
    embedding_id: str
    benefit_id: str
    source_type: str
    source_id: str
    chunk_type: ChunkType
    chunk_text: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    # Scoring breakdown
    vector_score: float = 0.0
    bm25_score:   float = 0.0
    hybrid_score: float = 0.0
    graph_score:  float = 0.0
    rerank_score: float | None = None
    final_score:  float = 0.0

    # Provenance
    via: list[str] = Field(default_factory=list, description="vector | bm25 | graph_expansion")


class RetrievalResponse(BaseModel):
    """Full response — chunks plus diagnostic info."""
    results: list[RetrievalResult]
    diagnostics: dict[str, Any] = Field(default_factory=dict)


# ─── The retriever ───────────────────────────────────────────────────────────

class HybridRetriever:
    """
    Hybrid retrieval engine combining semantic + lexical + structured + graph signals.

    For production, wires to:
    - pgvector for vector search (via SQL function kg_hybrid_search)
    - PostgreSQL FTS for BM25 (via ts_rank_cd)
    - NetworkX in-memory graph for expansion
    - Optional cross-encoder for reranking
    """

    def __init__(
        self,
        embedder: BenefitEmbedder,
        kg: BenefitsKnowledgeGraph,
        bm25: BM25Index | None = None,
        reranker: Any | None = None,
        compressor: Any | None = None,
        db_pool: Any | None = None,
    ):
        self.embedder = embedder
        self.kg = kg
        self.bm25 = bm25 or BM25Index()
        self.reranker = reranker
        self.compressor = compressor
        self.db = db_pool
        self.traversal = GraphTraversal(kg)
        # In-memory index of chunks (for local/test mode where DB isn't wired)
        self._local_chunks: dict[str, dict[str, Any]] = {}

    # ─── Local-mode helpers (used when db_pool is None) ──────────────────────

    def add_local_chunk(
        self,
        embedding_id: str,
        benefit_id: str,
        source_type: str,
        source_id: str,
        chunk_type: ChunkType,
        chunk_text: str,
        embedding: list[float],
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Add a chunk to the local in-memory index (test/dev mode)."""
        self._local_chunks[embedding_id] = {
            "embedding_id": embedding_id,
            "benefit_id": benefit_id,
            "source_type": source_type,
            "source_id": source_id,
            "chunk_type": chunk_type,
            "chunk_text": chunk_text,
            "embedding": embedding,
            "metadata": metadata or {},
        }
        self.bm25.add(embedding_id, chunk_text)

    # ─── Main entry point ────────────────────────────────────────────────────

    async def retrieve(self, query: RetrievalQuery) -> RetrievalResponse:
        diag: dict[str, Any] = {}

        # [1] Embed the query
        query_embedding = await self.embedder.embed_one(query.query_text)
        diag["query_embedded"] = True

        # [2+3] Run vector + BM25 in parallel (over filtered corpus)
        candidate_ids = self._apply_filter(query.filter)
        diag["candidate_count_after_filter"] = len(candidate_ids) if candidate_ids is not None else None

        vector_hits = self._vector_search(query_embedding, query.vector_top_k, candidate_ids)
        bm25_hits = self._bm25_search(query.query_text, query.bm25_top_k, candidate_ids)
        diag["vector_hits"] = len(vector_hits)
        diag["bm25_hits"] = len(bm25_hits)

        # [4] Reciprocal Rank Fusion
        fused = self._reciprocal_rank_fusion(
            vector_hits, bm25_hits,
            query.vector_weight, query.bm25_weight,
            query.rrf_k,
        )
        diag["fused_unique_chunks"] = len(fused)

        # [5] Graph expansion — pull in chunks from related benefits
        if query.enable_graph_expansion and query.graph_hops > 0:
            expanded = self._graph_expand(fused, query.graph_hops)
            diag["graph_expansion_added"] = len(expanded) - len(fused)
            fused = expanded

        # Apply chunk-type boosts
        for r in fused:
            boost = query.boost_chunk_types.get(r.chunk_type)
            if boost:
                r.hybrid_score *= (1.0 + boost)

        # Truncate before reranking
        fused.sort(key=lambda r: r.hybrid_score, reverse=True)
        fused = fused[:max(query.rerank_top_n, query.top_k)]

        # [6] Cross-encoder rerank
        if query.enable_reranking and self.reranker is not None and fused:
            fused = await self.reranker.rerank(query.query_text, fused)
            diag["reranked"] = True

        # Final ordering
        for r in fused:
            r.final_score = r.rerank_score if r.rerank_score is not None else r.hybrid_score
        fused.sort(key=lambda r: r.final_score, reverse=True)
        results = fused[:query.top_k]

        # [7] Context compression
        if query.enable_compression and self.compressor is not None:
            results = self.compressor.compress(results, query.max_context_tokens)
            diag["compressed"] = True

        return RetrievalResponse(results=results, diagnostics=diag)

    # ─── Stage implementations ───────────────────────────────────────────────

    def _apply_filter(self, filter: MetadataFilter | None) -> set[str] | None:
        """
        Apply metadata filter to produce a candidate set.

        Returns None (no filter applied) or a set of embedding_ids that pass the filter.
        In production, this becomes a SQL WHERE clause in kg_hybrid_search.
        """
        if not filter:
            return None

        # Local mode: scan in-memory chunks
        if not self.db:
            allowed_benefit_ids = set(self.kg.filter_benefits(
                state=filter.state,
                program_types=filter.program_types,
                levels=filter.levels,
                tags_any=filter.tags_any,
            ))
            return {
                emb_id for emb_id, c in self._local_chunks.items()
                if c["benefit_id"] in allowed_benefit_ids
            }
        return None  # DB-mode: filter pushes to SQL

    def _vector_search(
        self,
        query_embedding: list[float],
        top_k: int,
        candidate_ids: set[str] | None,
    ) -> list[tuple[str, float]]:
        """ANN vector search. Returns list of (embedding_id, similarity_score)."""
        if not self.db:
            return self._local_vector_search(query_embedding, top_k, candidate_ids)
        # Production: SELECT id, 1 - (embedding <=> $1) FROM kg_embeddings ...
        return []

    def _local_vector_search(
        self,
        query_embedding: list[float],
        top_k: int,
        candidate_ids: set[str] | None,
    ) -> list[tuple[str, float]]:
        """Brute-force cosine similarity over in-memory chunks (test/dev only)."""
        def cosine(a: list[float], b: list[float]) -> float:
            import math
            num = sum(x * y for x, y in zip(a, b))
            ma = math.sqrt(sum(x * x for x in a)) or 1.0
            mb = math.sqrt(sum(y * y for y in b)) or 1.0
            return num / (ma * mb)

        items = self._local_chunks.items()
        if candidate_ids is not None:
            items = [(k, v) for k, v in items if k in candidate_ids]

        scored = [(emb_id, cosine(query_embedding, c["embedding"])) for emb_id, c in items]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def _bm25_search(
        self,
        query: str,
        top_k: int,
        candidate_ids: set[str] | None,
    ) -> list[tuple[str, float]]:
        """BM25 keyword search over the filtered set."""
        if self.db:
            # Production: ts_rank_cd(fts, plainto_tsquery('english', $1))
            return []
        return self.bm25.search(query, top_k, candidate_ids)

    def _reciprocal_rank_fusion(
        self,
        vector_hits: list[tuple[str, float]],
        bm25_hits: list[tuple[str, float]],
        vector_weight: float,
        bm25_weight: float,
        k: int,
    ) -> list[RetrievalResult]:
        """
        Combine two ranked lists using weighted Reciprocal Rank Fusion.

        RRF score = Σ weight × 1 / (k + rank)

        This is more robust than score normalization because it doesn't depend
        on raw score scales (cosine vs BM25 produce very different distributions).
        """
        rrf_scores: dict[str, float] = {}
        vector_score_map: dict[str, float] = {}
        bm25_score_map: dict[str, float] = {}
        via_map: dict[str, list[str]] = {}

        for rank, (emb_id, score) in enumerate(vector_hits):
            rrf_scores[emb_id] = rrf_scores.get(emb_id, 0.0) + vector_weight / (k + rank + 1)
            vector_score_map[emb_id] = score
            via_map.setdefault(emb_id, []).append("vector")

        for rank, (emb_id, score) in enumerate(bm25_hits):
            rrf_scores[emb_id] = rrf_scores.get(emb_id, 0.0) + bm25_weight / (k + rank + 1)
            bm25_score_map[emb_id] = score
            via_map.setdefault(emb_id, []).append("bm25")

        results: list[RetrievalResult] = []
        for emb_id, rrf_score in rrf_scores.items():
            chunk = self._local_chunks.get(emb_id)
            if not chunk:
                continue
            results.append(RetrievalResult(
                embedding_id=emb_id,
                benefit_id=chunk["benefit_id"],
                source_type=chunk["source_type"],
                source_id=chunk["source_id"],
                chunk_type=chunk["chunk_type"],
                chunk_text=chunk["chunk_text"],
                metadata=chunk["metadata"],
                vector_score=vector_score_map.get(emb_id, 0.0),
                bm25_score=bm25_score_map.get(emb_id, 0.0),
                hybrid_score=rrf_score,
                via=via_map[emb_id],
            ))
        return results

    def _graph_expand(self, hits: list[RetrievalResult], hops: int) -> list[RetrievalResult]:
        """
        Expand the result set by traversing the RELATED_TO graph.

        For each benefit in the hit set, find related benefits and add their
        top overview chunk with a discounted score.
        """
        seed_benefit_ids = list({r.benefit_id for r in hits})
        expansions = self.traversal.expand_to_related_benefits(
            seed_benefit_ids, max_hops=hops, min_edge_weight=0.3,
        )
        if not expansions:
            return hits

        existing_ids = {r.embedding_id for r in hits}
        max_hybrid = max((r.hybrid_score for r in hits), default=1.0)

        for benefit_id, expansion_score in expansions:
            for emb_id, chunk in self._local_chunks.items():
                if chunk["benefit_id"] != benefit_id:
                    continue
                if chunk["chunk_type"] != ChunkType.OVERVIEW:
                    continue
                if emb_id in existing_ids:
                    continue
                graph_score = expansion_score * max_hybrid * 0.5  # discount expansions
                hits.append(RetrievalResult(
                    embedding_id=emb_id,
                    benefit_id=chunk["benefit_id"],
                    source_type=chunk["source_type"],
                    source_id=chunk["source_id"],
                    chunk_type=chunk["chunk_type"],
                    chunk_text=chunk["chunk_text"],
                    metadata=chunk["metadata"],
                    graph_score=graph_score,
                    hybrid_score=graph_score,
                    via=["graph_expansion"],
                ))
                break
        return hits
