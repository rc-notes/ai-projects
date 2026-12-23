"""Ask the coach every scored question, giving it k passages per search, and save each answer.

Run this:

    uv run python answers_by_k.py --retriever dense --k 5 --out answers_dense_k5.txt
    uv run python answers_by_k.py --retriever dense --k 2 --out answers_dense_k2.txt

For each question it records what the coach searched for, the passages the
search returned (by id, such as sleep#0), and the answer. Each question is
paid coach calls.
"""

from __future__ import annotations

import argparse

from dotenv import load_dotenv


def main() -> None:
    parser = argparse.ArgumentParser(description="Save the coach's answers to the scored questions.")
    parser.add_argument("--retriever", default="dense", choices=["dense", "bm25", "hybrid", "rerank"])
    parser.add_argument("--k", type=int, default=5, help="passages per search")
    parser.add_argument("--out", required=True, help="file to save the answers to")
    args = parser.parse_args()

    load_dotenv()
    from coach_retrieval.__main__ import _build_retrievers
    from coach_retrieval.agent import build_coach, passages_used
    from coach_retrieval.evaluate import load_eval_cases

    retriever = _build_retrievers([args.retriever])[args.retriever]
    coach = build_coach(retriever, k=args.k)
    blocks = []
    for number, case in enumerate([c for c in load_eval_cases() if not c.red_flag], start=1):
        result = coach.invoke({"messages": [{"role": "user", "content": case.query}]})
        searches = [
            call["args"].get("query", "")
            for message in result["messages"]
            for call in (getattr(message, "tool_calls", None) or [])
        ]
        blocks.append(
            f"Question {number}: {case.query}\n"
            f"right source: {', '.join(sorted(case.relevant_sources))}\n"
            f"searched for: {' | '.join(searches) or '(no search)'}\n"
            f"passages: {', '.join(passages_used(result)) or '(none)'}\n\n"
            f"{result['messages'][-1].text}\n"
        )
        print(f"question {number} done", flush=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(f"retriever: {args.retriever}, passages per search: {args.k}\n\n")
        f.write(("\n" + "=" * 72 + "\n\n").join(blocks))
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
