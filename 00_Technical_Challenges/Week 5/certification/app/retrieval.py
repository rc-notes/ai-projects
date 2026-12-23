"""Search the guide: dense (embeddings), BM25 (exact words), or hybrid (both, merged by rank).

The chunks are embedded once and the vectors cached to disk, keyed by the
embedding model and a hash of the chunk texts, so a restart with an unchanged
guide makes no embedding call for the corpus. Each query still costs one
embedding call in dense and hybrid mode.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from langchain_openai import OpenAIEmbeddings
from rank_bm25 import BM25Okapi

from .corpus import Chunk

RRF_K = 60       # Reciprocal Rank Fusion constant
POOL = 10        # candidates taken from each list before fusing
_TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


@dataclass
class Hit:
    id: str
    source: str
    section: str
    text: str
    score: float


class GuideIndex:
    """The guide's chunks, with a dense and a BM25 index over them."""

    def __init__(self, chunks: list[Chunk], embed_model: str, cache_path: Path | None = None):
        self.chunks = chunks
        self.embedder = OpenAIEmbeddings(model=embed_model)
        self.vectors = self._load_or_embed(embed_model, cache_path)
        self.bm25 = BM25Okapi([_tokens(c.text) for c in chunks])

    def _load_or_embed(self, embed_model: str, cache_path: Path | None) -> np.ndarray:
        key = hashlib.sha256(
            (embed_model + "\n".join(c.text for c in self.chunks)).encode("utf-8")
        ).hexdigest()
        if cache_path and cache_path.exists():
            cached = json.loads(cache_path.read_text())
            if cached.get("key") == key:
                return np.asarray(cached["vectors"], dtype=float)
        vectors = np.asarray(self.embedder.embed_documents([c.text for c in self.chunks]), dtype=float)
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-9
        if cache_path:
            cache_path.write_text(json.dumps({"key": key, "vectors": vectors.round(6).tolist()}))
        return vectors

    def _hit(self, i: int, score: float) -> Hit:
        c = self.chunks[i]
        return Hit(c.id, c.source, c.section, c.text, float(score))

    def dense(self, query: str, k: int) -> list[Hit]:
        q = np.asarray(self.embedder.embed_query(query), dtype=float)
        q /= np.linalg.norm(q) + 1e-9
        scores = self.vectors @ q
        return [self._hit(i, scores[i]) for i in np.argsort(-scores)[:k]]

    def bm25_search(self, query: str, k: int) -> list[Hit]:
        scores = self.bm25.get_scores(_tokens(query))
        return [self._hit(i, scores[i]) for i in np.argsort(-scores)[:k]]

    def hybrid(self, query: str, k: int) -> list[Hit]:
        fused: dict[str, float] = {}
        first: dict[str, Hit] = {}
        for ranking in (self.dense(query, max(POOL, k)), self.bm25_search(query, max(POOL, k))):
            for rank, hit in enumerate(ranking, start=1):
                fused[hit.id] = fused.get(hit.id, 0.0) + 1.0 / (RRF_K + rank)
                first.setdefault(hit.id, hit)
        order = sorted(fused, key=fused.get, reverse=True)[:k]
        return [Hit(first[i].id, first[i].source, first[i].section, first[i].text, fused[i]) for i in order]

    def search(self, query: str, k: int, mode: str) -> list[Hit]:
        return self.hybrid(query, k) if mode == "hybrid" else self.dense(query, k)
