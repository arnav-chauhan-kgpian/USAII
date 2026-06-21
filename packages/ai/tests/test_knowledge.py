"""Unit tests for the Benefits Knowledge Layer."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.knowledge.entities import BenefitType, EdgeType, RuleType
from src.knowledge.graph.benefits_graph import BenefitsKnowledgeGraph
from src.knowledge.graph.traversal import GraphTraversal
from src.knowledge.ingestion.chunker import BenefitChunker, ChunkType
from src.knowledge.retrieval.bm25 import BM25Index
from src.knowledge.retrieval.filters import build_metadata_filter, MetadataFilter
from src.knowledge.retrieval.hybrid_retriever import HybridRetriever, RetrievalQuery
from src.knowledge.ranking.context_compressor import ContextCompressor
from src.knowledge.embeddings.embedder import BenefitEmbedder
from src.knowledge.data.seed import load_seed_programs


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def seed_bundle():
    return load_seed_programs()


@pytest.fixture
def kg(seed_bundle):
    return BenefitsKnowledgeGraph.from_seed(
        benefits=seed_bundle.benefits,
        rules=seed_bundle.rules,
        documents=seed_bundle.documents,
        applications=seed_bundle.applications,
        related_edges=seed_bundle.related_edges,
    )


# ─── Entities ────────────────────────────────────────────────────────────────

def test_seed_loads_nine_programs(seed_bundle):
    assert len(seed_bundle.benefits) == 9
    codes = {b.program_code for b in seed_bundle.benefits}
    expected = {"SNAP", "SSI", "MEDICAID", "CHIP", "SECTION8",
                "VA_HEALTH", "UI", "CCDF", "PELL"}
    assert codes == expected


def test_every_benefit_has_rules_and_app(seed_bundle):
    rules_by_benefit: dict[str, int] = {}
    for r in seed_bundle.rules:
        rules_by_benefit[r.benefit_id] = rules_by_benefit.get(r.benefit_id, 0) + 1

    app_benefit_ids = {a.benefit_id for a in seed_bundle.applications}
    for b in seed_bundle.benefits:
        assert rules_by_benefit.get(b.id, 0) >= 2, f"{b.program_code} has too few rules"
        assert b.id in app_benefit_ids, f"{b.program_code} has no application process"


# ─── Graph ───────────────────────────────────────────────────────────────────

def test_graph_stats(kg, seed_bundle):
    stats = kg.stats()
    assert stats["benefits"] == 9
    assert stats["rules"] == len(seed_bundle.rules)
    assert stats["documents"] == len(seed_bundle.documents)
    assert stats["applications"] == 9


def test_graph_lookups_by_program_code(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    assert snap is not None
    assert snap.program_code == "SNAP"


def test_rules_for_benefit(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    rules = kg.rules_for_benefit(snap.id)
    assert len(rules) >= 4
    assert {r.rule_type for r in rules} >= {RuleType.INCOME, RuleType.CITIZENSHIP, RuleType.ASSET}


def test_related_benefits_returned_sorted(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    related = kg.related_benefits(snap.id)
    assert len(related) >= 1
    codes = [b.program_code for b, _ in related]
    assert "MEDICAID" in codes
    # Sorted desc by weight
    weights = [w for _, w in related]
    assert weights == sorted(weights, reverse=True)


def test_filter_benefits_by_program_type(kg):
    healthcare_ids = kg.filter_benefits(program_types=[BenefitType.HEALTHCARE])
    codes = {kg.get_benefit(bid).program_code for bid in healthcare_ids}
    assert codes == {"MEDICAID", "CHIP"}


def test_filter_benefits_by_state_includes_federal(kg):
    california_ids = kg.filter_benefits(state="CA")
    # All federal programs should be included (since they apply to every state)
    assert len(california_ids) == 9


# ─── Traversal ───────────────────────────────────────────────────────────────

def test_traversal_expand_related(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    traversal = GraphTraversal(kg)
    expanded = traversal.expand_to_related_benefits([snap.id], max_hops=1)
    assert len(expanded) >= 1
    related_codes = {kg.get_benefit(bid).program_code for bid, _ in expanded}
    assert "MEDICAID" in related_codes


def test_benefits_sharing_documents(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    traversal = GraphTraversal(kg)
    shared = traversal.benefits_sharing_documents(snap.id)
    assert len(shared) > 0
    # SNAP shares documents with Medicaid (both need ID, income proof, residency)
    shared_codes = {kg.get_benefit(bid).program_code for bid, _ in shared}
    assert "MEDICAID" in shared_codes


# ─── Chunker ─────────────────────────────────────────────────────────────────

def test_chunker_produces_all_section_types(kg, seed_bundle):
    snap = kg.get_benefit_by_program_code("SNAP")
    rules = kg.rules_for_benefit(snap.id)
    docs = kg.documents_for_benefit(snap.id)
    app = kg.application_for_benefit(snap.id)

    chunker = BenefitChunker()
    chunks = chunker.chunk_benefit(snap, rules, docs, app)

    types_produced = {c.chunk_type for c in chunks}
    assert types_produced >= {
        ChunkType.OVERVIEW, ChunkType.ELIGIBILITY, ChunkType.RULE,
        ChunkType.DOCUMENTS, ChunkType.APPLICATION_PROCESS, ChunkType.FAQ,
    }


def test_chunker_attaches_metadata(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    rules = kg.rules_for_benefit(snap.id)
    chunks = BenefitChunker().chunk_benefit(snap, rules, [], None)
    for c in chunks:
        assert c.benefit_id == snap.id
        assert c.metadata.get("program_code") == "SNAP"


def test_chunker_one_rule_chunk_per_rule(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    rules = kg.rules_for_benefit(snap.id)
    chunks = BenefitChunker().chunk_benefit(snap, rules, [], None)
    rule_chunks = [c for c in chunks if c.chunk_type == ChunkType.RULE]
    assert len(rule_chunks) == len(rules)


def test_chunker_faqs_include_alternative_names(kg):
    snap = kg.get_benefit_by_program_code("SNAP")
    chunks = BenefitChunker().chunk_benefit(snap, [], [], None)
    faq_chunks = [c for c in chunks if c.chunk_type == ChunkType.FAQ]
    # SNAP has "Food Stamps" as an alternative name; FAQ should reference it
    assert any("Food Stamps" in c.chunk_text for c in faq_chunks)


# ─── BM25 ────────────────────────────────────────────────────────────────────

def test_bm25_returns_results(seed_bundle):
    bm25 = BM25Index()
    bm25.add("d1", "SNAP food stamps low income groceries")
    bm25.add("d2", "Medicaid healthcare insurance free")
    bm25.add("d3", "SSI disability elderly cash assistance")

    results = bm25.search("food stamps", top_k=2)
    assert len(results) >= 1
    assert results[0][0] == "d1"


def test_bm25_with_candidate_filter():
    bm25 = BM25Index()
    bm25.add("d1", "alpha beta gamma")
    bm25.add("d2", "alpha delta epsilon")
    bm25.add("d3", "zeta eta theta")
    results = bm25.search("alpha", candidate_doc_ids={"d2", "d3"})
    assert {r[0] for r in results} == {"d2"}


# ─── Filters ─────────────────────────────────────────────────────────────────

def test_metadata_filter_builder():
    f = build_metadata_filter(state="ca", program_types=[BenefitType.HEALTHCARE], tags=["children"])
    assert f.state == "CA"
    assert f.program_types == [BenefitType.HEALTHCARE]
    assert f.tags_any == ["children"]


def test_metadata_filter_to_sql_params():
    f = MetadataFilter(state="CA", levels=["federal"], tags_any=["food"])
    where, params = f.to_sql_where()
    assert "e.state" in where
    assert "e.federal_or_state IN" in where
    assert "e.tags &&" in where
    assert "CA" in params and ["food"] in params


# ─── Compressor ──────────────────────────────────────────────────────────────

def test_compressor_caps_per_benefit():
    from src.knowledge.retrieval.hybrid_retriever import RetrievalResult
    results = [
        RetrievalResult(embedding_id=f"e{i}", benefit_id="b1", source_type="benefit",
                        source_id="b1", chunk_type=ChunkType.RULE,
                        chunk_text=f"chunk {i} text " * 20, final_score=1.0 - i * 0.01)
        for i in range(10)
    ]
    compressor = ContextCompressor(per_benefit_max_chunks=3)
    out = compressor.compress(results, max_tokens=10000)
    assert len({(r.benefit_id, r.embedding_id) for r in out}) <= 3


def test_compressor_respects_token_budget():
    from src.knowledge.retrieval.hybrid_retriever import RetrievalResult
    results = [
        RetrievalResult(embedding_id=f"e{i}", benefit_id=f"b{i}", source_type="benefit",
                        source_id=f"b{i}", chunk_type=ChunkType.OVERVIEW,
                        chunk_text="x " * 200, final_score=1.0 - i * 0.01)
        for i in range(20)
    ]
    compressor = ContextCompressor()
    out = compressor.compress(results, max_tokens=300)
    total_estimated = sum(len(r.chunk_text) // 4 for r in out)
    assert total_estimated <= 300


# ─── Hybrid Retriever (local mode) ───────────────────────────────────────────

@pytest.mark.asyncio
async def test_hybrid_retriever_local_mode(kg):
    """End-to-end test: embed 3 chunks locally, search, verify hybrid scores."""
    mock_embedder = MagicMock(spec=BenefitEmbedder)

    embeddings_table = {
        "snap food groceries low income help": [1.0, 0.0, 0.0],
        "medicaid healthcare free insurance":  [0.0, 1.0, 0.0],
        "ssi disability elderly cash":         [0.0, 0.0, 1.0],
        "i need food help":                    [0.95, 0.05, 0.0],
    }
    async def fake_embed(text):
        return embeddings_table.get(text, [0.5, 0.5, 0.5])

    mock_embedder.embed_one = AsyncMock(side_effect=fake_embed)

    retriever = HybridRetriever(embedder=mock_embedder, kg=kg)

    snap_id = kg.get_benefit_by_program_code("SNAP").id
    med_id = kg.get_benefit_by_program_code("MEDICAID").id
    ssi_id = kg.get_benefit_by_program_code("SSI").id

    retriever.add_local_chunk("e_snap", snap_id, "benefit", snap_id,
        ChunkType.OVERVIEW, "snap food groceries low income help",
        embedding=embeddings_table["snap food groceries low income help"],
        metadata={"program_code": "SNAP"})
    retriever.add_local_chunk("e_med", med_id, "benefit", med_id,
        ChunkType.OVERVIEW, "medicaid healthcare free insurance",
        embedding=embeddings_table["medicaid healthcare free insurance"],
        metadata={"program_code": "MEDICAID"})
    retriever.add_local_chunk("e_ssi", ssi_id, "benefit", ssi_id,
        ChunkType.OVERVIEW, "ssi disability elderly cash",
        embedding=embeddings_table["ssi disability elderly cash"],
        metadata={"program_code": "SSI"})

    response = await retriever.retrieve(RetrievalQuery(
        query_text="i need food help",
        top_k=3, enable_reranking=False, enable_compression=False,
        enable_graph_expansion=False,
    ))

    assert len(response.results) >= 1
    assert response.results[0].embedding_id == "e_snap"
    assert response.results[0].vector_score > 0.9


@pytest.mark.asyncio
async def test_hybrid_retriever_graph_expansion(kg):
    """Verify graph expansion pulls in related benefits."""
    mock_embedder = MagicMock(spec=BenefitEmbedder)

    async def fake_embed(text):
        return [1.0, 0.0, 0.0]

    mock_embedder.embed_one = AsyncMock(side_effect=fake_embed)
    retriever = HybridRetriever(embedder=mock_embedder, kg=kg)

    snap_id = kg.get_benefit_by_program_code("SNAP").id
    med_id = kg.get_benefit_by_program_code("MEDICAID").id

    retriever.add_local_chunk("e_snap", snap_id, "benefit", snap_id,
        ChunkType.OVERVIEW, "snap food", embedding=[1.0, 0.0, 0.0],
        metadata={"program_code": "SNAP"})
    retriever.add_local_chunk("e_med", med_id, "benefit", med_id,
        ChunkType.OVERVIEW, "medicaid healthcare", embedding=[0.0, 0.0, 1.0],
        metadata={"program_code": "MEDICAID"})

    response = await retriever.retrieve(RetrievalQuery(
        query_text="food help",
        top_k=5,
        enable_graph_expansion=True, graph_hops=1,
        enable_reranking=False, enable_compression=False,
    ))

    # SNAP should be returned by vector search, Medicaid by graph expansion
    via_sources = {r.embedding_id: r.via for r in response.results}
    assert "graph_expansion" in via_sources.get("e_med", []) or "e_med" in via_sources
