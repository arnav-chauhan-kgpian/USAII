"""
Sentinel — Benefits Knowledge Layer

This package is a Knowledge Graph + Hybrid Retrieval Engine — NOT a plain vector store.

Architecture:
    Entities → Graph (NetworkX + SQL) → Hybrid Retrieval → Reranker → Context Compression
"""
from .entities import (
    Benefit, EligibilityRule, DocumentRequirement, ApplicationProcess,
    BenefitType, RenewalFrequency, RuleType, VerificationType,
    EdgeType, RelationshipEdge,
)
from .graph.benefits_graph import BenefitsKnowledgeGraph
from .retrieval.hybrid_retriever import HybridRetriever, RetrievalQuery, RetrievalResult
from .embeddings.embedder import BenefitEmbedder
from .ingestion.chunker import BenefitChunker, BenefitChunk, ChunkType
from .ranking.reranker import CrossEncoderReranker
from .ranking.context_compressor import ContextCompressor

__all__ = [
    "Benefit", "EligibilityRule", "DocumentRequirement", "ApplicationProcess",
    "BenefitType", "RenewalFrequency", "RuleType", "VerificationType",
    "EdgeType", "RelationshipEdge",
    "BenefitsKnowledgeGraph",
    "HybridRetriever", "RetrievalQuery", "RetrievalResult",
    "BenefitEmbedder",
    "BenefitChunker", "BenefitChunk", "ChunkType",
    "CrossEncoderReranker",
    "ContextCompressor",
]
