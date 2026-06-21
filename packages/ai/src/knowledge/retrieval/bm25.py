"""
In-memory BM25 index for keyword search.

Used as a fallback when Postgres FTS is unavailable (e.g. unit tests, local dev),
and as a sanity check against the SQL ts_rank_cd() output in production.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Any


_STOPWORDS = set("""
a an and are as at be by for from has have he in is it its of on
that the to was were will with you your i we our or but not if
""".split())


def _tokenize(text: str) -> list[str]:
    text = text.lower()
    tokens = re.findall(r"[a-z0-9]+", text)
    return [t for t in tokens if t not in _STOPWORDS and len(t) > 1]


class BM25Index:
    """
    Lightweight BM25 implementation (Okapi variant).

    Construction: O(N × avg_doc_len)
    Query: O(unique_query_terms × N)
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.docs: dict[str, list[str]] = {}
        self.doc_lengths: dict[str, int] = {}
        self.avg_doc_length: float = 0.0
        self.df: dict[str, int] = defaultdict(int)
        self.idf: dict[str, float] = {}
        self.N: int = 0
        self._tf: dict[str, Counter] = {}
        self._dirty = True

    def add(self, doc_id: str, text: str) -> None:
        tokens = _tokenize(text)
        if doc_id in self.docs:
            self._remove(doc_id)
        self.docs[doc_id] = tokens
        self.doc_lengths[doc_id] = len(tokens)
        tf = Counter(tokens)
        self._tf[doc_id] = tf
        for term in tf:
            self.df[term] += 1
        self.N = len(self.docs)
        self._dirty = True

    def add_many(self, items: list[tuple[str, str]]) -> None:
        for doc_id, text in items:
            self.add(doc_id, text)

    def _remove(self, doc_id: str) -> None:
        if doc_id not in self.docs:
            return
        for term in self._tf[doc_id]:
            self.df[term] -= 1
            if self.df[term] <= 0:
                del self.df[term]
        del self.docs[doc_id]
        del self.doc_lengths[doc_id]
        del self._tf[doc_id]
        self.N = len(self.docs)
        self._dirty = True

    def _ensure_idf(self) -> None:
        if not self._dirty:
            return
        if self.N == 0:
            self.avg_doc_length = 0.0
            self.idf = {}
            self._dirty = False
            return
        self.avg_doc_length = sum(self.doc_lengths.values()) / self.N
        for term, df in self.df.items():
            self.idf[term] = math.log(1 + (self.N - df + 0.5) / (df + 0.5))
        self._dirty = False

    def search(self, query: str, top_k: int = 30, candidate_doc_ids: set[str] | None = None) -> list[tuple[str, float]]:
        """Return (doc_id, score) pairs sorted by score desc."""
        self._ensure_idf()
        if self.N == 0:
            return []

        query_terms = _tokenize(query)
        if not query_terms:
            return []

        candidates: list[str] = (
            list(candidate_doc_ids & set(self.docs.keys())) if candidate_doc_ids
            else list(self.docs.keys())
        )
        if not candidates:
            return []

        scores: list[tuple[str, float]] = []
        for doc_id in candidates:
            tf = self._tf[doc_id]
            dl = self.doc_lengths[doc_id]
            score = 0.0
            for term in query_terms:
                if term not in tf:
                    continue
                idf = self.idf.get(term, 0.0)
                f = tf[term]
                norm = 1 - self.b + self.b * dl / max(self.avg_doc_length, 1e-9)
                score += idf * (f * (self.k1 + 1)) / (f + self.k1 * norm)
            if score > 0:
                scores.append((doc_id, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def __len__(self) -> int:
        return self.N
