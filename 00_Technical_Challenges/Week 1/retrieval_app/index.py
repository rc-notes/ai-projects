"""Stage 3 and 4: embed the chunks, store them, and search them.

YOUR CODE GOES HERE. `Hit` and the OpenAI client are written for you, because
plumbing is not the lesson. `embed_texts`, `cosine_similarity`, `build_index`
and `search` are the lesson.
"""

import sys
from dataclasses import dataclass

import numpy as np
from openai import OpenAI

EMBEDDING_MODEL = "text-embedding-3-small"

# How many chunks a question retrieves when -k is not given. Raised from 3
# after two of my ten test questions needed facts spread over more chunks than
# 3 could reach. See DECISIONS.md.
DEFAULT_K = 8

_cached: OpenAI | None = None


def client() -> OpenAI:
    """The OpenAI client, built on first use and reused after that.

    It is built lazily, not at import time, so that .env has already been
    loaded by the time it looks for OPENAI_API_KEY.
    """
    global _cached
    if _cached is None:
        _cached = OpenAI()
    return _cached


@dataclass
class Hit:
    """One retrieved chunk, and everything you need to cite it.

    `chunk_id` is what makes an answer traceable: when an answer is wrong in
    Week 4, this is how you find out which chunk caused it. Keep it.
    """

    chunk_id: int
    text: str
    score: float

    def citation(self) -> str:
        """A short, human-readable label for this chunk. Printed under answers."""
        preview = " ".join(self.text.split())[:60]
        return f"[chunk {self.chunk_id}] {preview}... (score {self.score:.3f})"


def embed_texts(texts: list[str]) -> np.ndarray:
    """Turn a list of strings into a matrix of embedding vectors.

    Args:
        texts: the strings to embed. One API call can take many at once —
            do NOT loop and call once per chunk.

    Returns:
        An array of shape (len(texts), 1536), one row per input string,
        in the same order as `texts`.

    Hint: `client().embeddings.create(input=texts, model=EMBEDDING_MODEL)`.
    The response has a `.data` list; each item has an `.embedding`. Wrap the
    result in np.array(). Print `response.usage` once — knowing what a corpus
    costs to embed is the number that decides architecture at scale.
    """
    if not texts:
        return np.empty((0, 0))

    response = client().embeddings.create(input=texts, model=EMBEDDING_MODEL)
    print(
        f"embedded {len(texts)} text(s): {response.usage.total_tokens:,} tokens",
        file=sys.stderr,
        flush=True,
    )

    # The API tags every vector with the position of its input. Sorting on it
    # guarantees row i belongs to texts[i], which the citations depend on.
    ordered = sorted(response.data, key=lambda item: item.index)
    return np.array([item.embedding for item in ordered])


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """How similar are two vectors? 1.0 is identical, 0.0 is unrelated.

    Hint: the dot product, divided by the product of the two norms.
    NumPy has `np.dot` and `np.linalg.norm`.
    """
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    if denominator == 0:
        # A zero vector has no direction, so it is similar to nothing.
        return 0.0
    return float(np.dot(a, b) / denominator)


def build_index(chunks: list[str]) -> np.ndarray:
    """Embed every chunk once, and return the matrix to search against.

    Args:
        chunks: from corpus.split_corpus().

    Returns:
        The embedding matrix. Row i corresponds to chunks[i] — that
        correspondence is the only thing holding your citations together,
        so do not sort or filter one without the other.

    Hint: this is mostly a call to embed_texts(). Notice that it happens once
    per process, and that a fresh process has no memory of the last one.
    """
    # One API call for the whole corpus. Row order follows chunk order.
    return embed_texts(chunks)


def search(query: str, chunks: list[str], matrix: np.ndarray, k: int = DEFAULT_K) -> list[Hit]:
    """Find the k chunks most similar to the query.

    Args:
        query: the user's question, as typed.
        chunks: the chunk texts.
        matrix: the embedding matrix from build_index().
        k: how many hits to return.

    Returns:
        Up to k Hits, most similar first.

    Hints:
      - Embed the query with the SAME model you built the index with. A query
        embedded by a different model is not comparable, and the failure is
        silent — you get plausible-looking nonsense, not an error.
      - Score the query against every row, then sort.
      - Read the signature again: it says "up to k". Nothing here forces you to
        return exactly k. That freedom is the whole of Step 4's threshold option.
    """
    if not chunks or k <= 0:
        return []
    if len(chunks) != len(matrix):
        raise ValueError(f"{len(chunks)} chunks but {len(matrix)} vectors: the index is out of step")

    # Same model as build_index(), because both go through embed_texts().
    query_vector = embed_texts([query])[0]

    hits = [
        Hit(chunk_id=chunk_id, text=chunk, score=cosine_similarity(query_vector, row))
        for chunk_id, (chunk, row) in enumerate(zip(chunks, matrix))
    ]
    hits.sort(key=lambda hit: hit.score, reverse=True)
    return hits[:k]
