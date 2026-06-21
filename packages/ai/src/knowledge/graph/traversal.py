"""Graph traversal algorithms — used by the retriever for graph-aware reranking."""
from __future__ import annotations

from collections import deque
from typing import Any

import networkx as nx

from .benefits_graph import BenefitsKnowledgeGraph
from ..entities import EdgeType, Benefit


class GraphTraversal:
    """
    Traversal utilities over the knowledge graph.

    Used by:
    - HybridRetriever: expand a search hit by 1 hop to pull in related benefits.
    - Eligibility agent: find chained rule dependencies.
    - Application copilot: discover all required documents transitively.
    """

    def __init__(self, kg: BenefitsKnowledgeGraph):
        self.kg = kg

    def expand_to_related_benefits(
        self,
        seed_benefit_ids: list[str],
        max_hops: int = 1,
        min_edge_weight: float = 0.3,
    ) -> list[tuple[str, float]]:
        """
        Starting from a set of seed benefits, expand to related benefits.

        Returns:
            list of (benefit_id, expansion_score) where score decays with distance.
        """
        scores: dict[str, float] = {b: 1.0 for b in seed_benefit_ids}
        frontier = deque((b, 0, 1.0) for b in seed_benefit_ids)

        while frontier:
            node_id, depth, current_score = frontier.popleft()
            if depth >= max_hops:
                continue

            for _, target, attrs in self.kg.g.out_edges(node_id, data=True):
                if attrs.get("edge_type") != EdgeType.RELATED_TO.value:
                    continue

                edge_weight = attrs.get("weight", 0.5)
                if edge_weight < min_edge_weight:
                    continue

                new_score = current_score * edge_weight * 0.7  # decay
                if new_score > scores.get(target, 0):
                    scores[target] = new_score
                    frontier.append((target, depth + 1, new_score))

        # Exclude originals; keep only expanded ones
        return [
            (bid, score) for bid, score in scores.items()
            if bid not in seed_benefit_ids
        ]

    def shortest_path(self, from_id: str, to_id: str) -> list[str] | None:
        """Shortest path in the multi-digraph (ignoring edge types)."""
        try:
            return nx.shortest_path(self.kg.g, from_id, to_id)
        except (nx.NodeNotFound, nx.NetworkXNoPath):
            return None

    def all_documents_recursive(self, benefit_id: str) -> set[str]:
        """
        Get all document_type codes a benefit requires, including substitutes.
        """
        doc_types: set[str] = set()
        for doc in self.kg.documents_for_benefit(benefit_id):
            doc_types.add(doc.document_type)
            for _, target, attrs in self.kg.g.out_edges(doc.id, data=True):
                if attrs.get("edge_type") == EdgeType.SUBSTITUTES.value:
                    target_node = self.kg.g.nodes[target]
                    if target_node.get("type") == self.kg.NODE_DOCUMENT:
                        doc_types.add(target_node["data"].document_type)
        return doc_types

    def benefits_sharing_documents(self, benefit_id: str) -> list[tuple[str, int]]:
        """
        Find other benefits that share required documents with this one.
        Returns: list of (benefit_id, shared_count) sorted by shared_count desc.

        Used to suggest "since you uploaded X for SNAP, you also need it for Medicaid".
        """
        my_docs = self.all_documents_recursive(benefit_id)
        if not my_docs:
            return []

        shared: dict[str, int] = {}
        for other_benefit in self.kg.all_benefits():
            if other_benefit.id == benefit_id:
                continue
            other_docs = self.all_documents_recursive(other_benefit.id)
            overlap = len(my_docs & other_docs)
            if overlap > 0:
                shared[other_benefit.id] = overlap

        return sorted(shared.items(), key=lambda x: x[1], reverse=True)
