"""Recall@k for all four retrievers at several k, and the source each one ranks first.

Run this:

    uv run python compare_detail.py

The course's ``compare`` command prints one k. With 14 chunks from 6 sources,
a large k lets almost any retriever find the right source, so this prints
k = 1, 2, 3 and 5 side by side, then the top-ranked source per query.

It also prints coverage: of all the chunks cut from the right source, the share
that made the top k, averaged over the questions. Recall asks whether one piece
of the right source arrived; coverage asks how much of it did, which matters
when an answer is spread over two chunks of the same file.

It builds each retriever once, so the only paid calls are the embeddings: the
14 chunks once, and each query.
"""

from __future__ import annotations

from dotenv import load_dotenv

from coach_retrieval.__main__ import RETRIEVER_NAMES, _build_retrievers
from coach_retrieval.corpus import load_corpus
from coach_retrieval.evaluate import load_eval_cases, recall_at_k

KS = (1, 2, 3, 5)


def main() -> None:
    load_dotenv()
    cases = load_eval_cases()
    scored = [c for c in cases if not c.red_flag]
    built = _build_retrievers(RETRIEVER_NAMES)

    print(f"recall@k on {len(scored)} scored cases ({len(cases) - len(scored)} red-flag cases skipped)\n")
    print("retriever  " + "  ".join(f"k={k:<3}" for k in KS))
    for name in RETRIEVER_NAMES:
        cells = "  ".join(f"{recall_at_k(built[name], cases, k=k):>4.0%} " for k in KS)
        print(f"{name:>9}  {cells}")

    chunks_per_source: dict[str, int] = {}
    for doc in load_corpus():
        chunks_per_source[doc.source] = chunks_per_source.get(doc.source, 0) + 1

    def coverage(retriever, k: int) -> float:
        shares = []
        for case in scored:
            total = sum(chunks_per_source[s] for s in case.relevant_sources)
            found = sum(hit.source in case.relevant_sources for hit in retriever(case.query, k))
            shares.append(found / total)
        return sum(shares) / len(shares)

    print("\ncoverage: share of the right source's chunks in the top k")
    print("retriever  " + "  ".join(f"k={k:<3}" for k in KS))
    for name in RETRIEVER_NAMES:
        cells = "  ".join(f"{coverage(built[name], k):>4.0%} " for k in KS)
        print(f"{name:>9}  {cells}")

    print("\nthe source each retriever ranks first (* = the labelled right source)\n")
    print(f"{'query':<52} {'right source':<18} " + " ".join(f"{n:<18}" for n in RETRIEVER_NAMES))
    for case in scored:
        right = ",".join(sorted(case.relevant_sources))
        firsts = []
        for name in RETRIEVER_NAMES:
            top = built[name](case.query, 1)[0].source
            firsts.append(("*" if top in case.relevant_sources else " ") + top)
        print(f"{case.query[:51]:<52} {right:<18} " + " ".join(f"{f:<18}" for f in firsts))


if __name__ == "__main__":
    main()
