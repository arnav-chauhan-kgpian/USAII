"""
BenefitsKnowledgeGraph — NetworkX-backed knowledge graph for benefits programs.

Acts as the in-memory representation of the knowledge graph. The PostgreSQL
representation (sql/schema.sql) is the durable store. This class loads from SQL
or seed data, and is used by the retriever for graph-aware reranking and traversal.
"""
from __future__ import annotations

import logging
from typing import Any, Iterable

import networkx as nx

from ..entities import (
    Benefit, EligibilityRule, DocumentRequirement, ApplicationProcess,
    EdgeType, RelationshipEdge, BenefitType,
)

logger = logging.getLogger(__name__)


class BenefitsKnowledgeGraph:
    """
    A typed, queryable knowledge graph over benefits programs.

    Internal structure:
        - MultiDiGraph (NetworkX): allows multiple typed edges between same nodes
        - Each node has 'type' attribute: benefit | rule | document | application
        - Each node has 'data' attribute: the Pydantic entity instance
        - Each edge has 'edge_type', 'weight', 'properties'

    The graph is the source of truth for relationships. The vector store is the
    source of truth for semantic similarity. The hybrid retriever combines them.
    """

    NODE_BENEFIT      = "benefit"
    NODE_RULE         = "rule"
    NODE_DOCUMENT     = "document"
    NODE_APPLICATION  = "application"

    def __init__(self):
        self.g: nx.MultiDiGraph = nx.MultiDiGraph()

    # ─── Node operations ─────────────────────────────────────────────────────

    def add_benefit(self, benefit: Benefit) -> None:
        self.g.add_node(
            benefit.id,
            type=self.NODE_BENEFIT,
            data=benefit,
            program_code=benefit.program_code,
            program_type=benefit.program_type.value,
            level=benefit.federal_or_state,
            state=benefit.state,
            tags=benefit.tags,
        )

    def add_rule(self, rule: EligibilityRule) -> None:
        self.g.add_node(rule.id, type=self.NODE_RULE, data=rule, rule_type=rule.rule_type.value)
        self.add_edge(rule.benefit_id, rule.id, EdgeType.HAS_RULE, weight=rule.weight)

    def add_document(self, doc: DocumentRequirement) -> None:
        self.g.add_node(doc.id, type=self.NODE_DOCUMENT, data=doc, document_type=doc.document_type)
        self.add_edge(doc.benefit_id, doc.id, EdgeType.REQUIRES,
                      weight=1.0 if doc.required else 0.5)

    def add_application(self, app: ApplicationProcess) -> None:
        self.g.add_node(app.id, type=self.NODE_APPLICATION, data=app)
        self.add_edge(app.benefit_id, app.id, EdgeType.HAS_APPLICATION)

    def add_edge(
        self,
        from_id: str,
        to_id: str,
        edge_type: EdgeType,
        weight: float = 1.0,
        properties: dict[str, Any] | None = None,
    ) -> None:
        self.g.add_edge(
            from_id, to_id,
            key=edge_type.value,
            edge_type=edge_type.value,
            weight=weight,
            properties=properties or {},
        )

    def link_related_benefits(self, b1_id: str, b2_id: str, similarity: float = 0.5,
                              relationship: str = "complementary") -> None:
        """Link two benefits as related. Bidirectional."""
        self.add_edge(b1_id, b2_id, EdgeType.RELATED_TO, weight=similarity,
                      properties={"relationship": relationship})
        self.add_edge(b2_id, b1_id, EdgeType.RELATED_TO, weight=similarity,
                      properties={"relationship": relationship})

    def link_document_alternatives(self, doc1_id: str, doc2_id: str) -> None:
        """Mark two documents as mutually substitutable."""
        self.add_edge(doc1_id, doc2_id, EdgeType.SUBSTITUTES)
        self.add_edge(doc2_id, doc1_id, EdgeType.SUBSTITUTES)

    # ─── Query operations ────────────────────────────────────────────────────

    def get_benefit(self, benefit_id: str) -> Benefit | None:
        node = self.g.nodes.get(benefit_id)
        return node["data"] if node and node["type"] == self.NODE_BENEFIT else None

    def get_benefit_by_program_code(self, program_code: str) -> Benefit | None:
        for node_id, attrs in self.g.nodes(data=True):
            if attrs.get("type") == self.NODE_BENEFIT and attrs.get("program_code") == program_code:
                return attrs["data"]
        return None

    def rules_for_benefit(self, benefit_id: str) -> list[EligibilityRule]:
        return [
            self.g.nodes[n]["data"]
            for n in self.g.successors(benefit_id)
            if self.g.nodes[n].get("type") == self.NODE_RULE
        ]

    def documents_for_benefit(self, benefit_id: str) -> list[DocumentRequirement]:
        return [
            self.g.nodes[n]["data"]
            for n in self.g.successors(benefit_id)
            if self.g.nodes[n].get("type") == self.NODE_DOCUMENT
        ]

    def application_for_benefit(self, benefit_id: str) -> ApplicationProcess | None:
        for n in self.g.successors(benefit_id):
            if self.g.nodes[n].get("type") == self.NODE_APPLICATION:
                return self.g.nodes[n]["data"]
        return None

    def related_benefits(self, benefit_id: str, max_results: int = 5) -> list[tuple[Benefit, float]]:
        """Return benefits linked via RELATED_TO, sorted by edge weight desc."""
        results: list[tuple[Benefit, float]] = []
        for _, target, key, attrs in self.g.out_edges(benefit_id, keys=True, data=True):
            if attrs.get("edge_type") == EdgeType.RELATED_TO.value:
                target_node = self.g.nodes[target]
                if target_node.get("type") == self.NODE_BENEFIT:
                    results.append((target_node["data"], attrs.get("weight", 1.0)))
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:max_results]

    def benefit_neighborhood(self, benefit_id: str, hops: int = 1) -> dict[str, Any]:
        """
        Return the full neighborhood of a benefit — its rules, docs, application,
        and related benefits within N hops. Used for context expansion in retrieval.
        """
        benefit = self.get_benefit(benefit_id)
        if not benefit:
            return {}
        return {
            "benefit": benefit,
            "rules": self.rules_for_benefit(benefit_id),
            "documents": self.documents_for_benefit(benefit_id),
            "application": self.application_for_benefit(benefit_id),
            "related": [
                {"benefit": b, "similarity": s, "program_code": b.program_code}
                for b, s in self.related_benefits(benefit_id, max_results=5)
            ],
        }

    # ─── Filter operations (used by hybrid retriever) ────────────────────────

    def filter_benefits(
        self,
        *,
        state: str | None = None,
        program_types: list[BenefitType] | None = None,
        levels: list[str] | None = None,
        tags_any: list[str] | None = None,
    ) -> list[str]:
        """Filter benefit IDs by metadata. Returns benefit_id list."""
        out: list[str] = []
        for node_id, attrs in self.g.nodes(data=True):
            if attrs.get("type") != self.NODE_BENEFIT:
                continue

            if state and attrs.get("state") and attrs["state"] != state and attrs["level"] != "federal":
                continue
            if state and attrs.get("level") == "state" and attrs.get("state") != state:
                continue

            if program_types and attrs.get("program_type") not in [pt.value for pt in program_types]:
                continue

            if levels and attrs.get("level") not in levels:
                continue

            if tags_any:
                node_tags = set(attrs.get("tags") or [])
                if not (node_tags & set(tags_any)):
                    continue

            out.append(node_id)
        return out

    def all_benefits(self) -> Iterable[Benefit]:
        for _, attrs in self.g.nodes(data=True):
            if attrs.get("type") == self.NODE_BENEFIT:
                yield attrs["data"]

    # ─── Stats ───────────────────────────────────────────────────────────────

    def stats(self) -> dict[str, int]:
        counts = {self.NODE_BENEFIT: 0, self.NODE_RULE: 0,
                  self.NODE_DOCUMENT: 0, self.NODE_APPLICATION: 0}
        for _, attrs in self.g.nodes(data=True):
            t = attrs.get("type")
            if t in counts:
                counts[t] += 1
        return {
            "nodes": len(self.g.nodes),
            "edges": len(self.g.edges),
            **{f"{k}s": v for k, v in counts.items()},
        }

    # ─── Bulk loader ─────────────────────────────────────────────────────────

    @classmethod
    def from_seed(
        cls,
        benefits: list[Benefit],
        rules: list[EligibilityRule],
        documents: list[DocumentRequirement],
        applications: list[ApplicationProcess],
        related_edges: list[RelationshipEdge] | None = None,
    ) -> "BenefitsKnowledgeGraph":
        kg = cls()
        for b in benefits: kg.add_benefit(b)
        for r in rules: kg.add_rule(r)
        for d in documents: kg.add_document(d)
        for a in applications: kg.add_application(a)
        for e in (related_edges or []):
            kg.add_edge(e.from_id, e.to_id, e.edge_type, e.weight, e.properties)
        logger.info("graph.loaded", extra=kg.stats())
        return kg
