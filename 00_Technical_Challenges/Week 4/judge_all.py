"""The judged contextual-relevancy score for several retrievers, with each case and the cost.

Run this:

    uv run python judge_all.py dense bm25 hybrid rerank
    uv run python judge_all.py --k 2 dense

It calls ``contextual_relevancy`` from ``coach_retrieval/evaluate.py``, the same
function ``python -m coach_retrieval eval`` uses, once per retriever named. It
builds the retrievers once, and it also prints the score of each question and
the tokens the judge calls used, with their price at the rates in ``PRICES``.
Every judge call is paid.
"""

from __future__ import annotations

import argparse

from dotenv import load_dotenv

from coach_retrieval.__main__ import RETRIEVER_NAMES, _build_retrievers
from coach_retrieval.evaluate import contextual_relevancy, load_eval_cases, recall_at_k
from coach_retrieval.models import judge_model


# Dollars per million tokens, input and output, from OpenAI's price list (Dec 2026).
PRICES = {"gpt-5.4-nano": (0.20, 1.25), "gpt-5.4-mini": (0.75, 4.50)}

TOKENS = {"in": 0, "out": 0, "calls": 0}


def count_tokens() -> None:
    """Add up the tokens of every chat call the judge makes."""
    from openai.resources.chat.completions import Completions

    for method in ("create", "parse"):
        original = getattr(Completions, method, None)
        if original is None:
            continue

        def wrapped(self, *args, _original=original, **kwargs):
            response = _original(self, *args, **kwargs)
            usage = getattr(response, "usage", None)
            if usage is not None:
                TOKENS["in"] += usage.prompt_tokens or 0
                TOKENS["out"] += usage.completion_tokens or 0
                TOKENS["calls"] += 1
            return response

        setattr(Completions, method, wrapped)


def main() -> None:
    parser = argparse.ArgumentParser(description="Judged contextual relevancy for several retrievers.")
    parser.add_argument("names", nargs="*", choices=RETRIEVER_NAMES + [[]], default=RETRIEVER_NAMES)
    parser.add_argument("--k", type=int, default=5, help="passages per question")
    args = parser.parse_args()
    names, K = args.names or RETRIEVER_NAMES, args.k

    load_dotenv()
    from deepeval.metrics import ContextualRelevancyMetric

    # Record each case's score as contextual_relevancy measures it.
    seen: list[tuple[str, float]] = []
    original_measure = ContextualRelevancyMetric.measure

    def recording_measure(self, test_case, *args, **kwargs):
        score = original_measure(self, test_case, *args, **kwargs)
        seen.append((test_case.input, self.score))
        return score

    ContextualRelevancyMetric.measure = recording_measure
    count_tokens()

    cases = load_eval_cases()
    built = _build_retrievers(names)
    judge = judge_model()
    print(f"judge: {judge}, k = {K}\n")

    price_in, price_out = PRICES.get(judge, (0.0, 0.0))
    for name in names:
        seen.clear()
        TOKENS.update({"in": 0, "out": 0, "calls": 0})
        mean = contextual_relevancy(built[name], cases, judge, k=K)
        recall = recall_at_k(built[name], cases, k=K)
        cost = (TOKENS["in"] * price_in + TOKENS["out"] * price_out) / 1_000_000
        print(f"{name}: contextual relevancy {mean:.2f}, recall@{K} {recall:.0%}")
        print(f"    judge: {TOKENS['calls']} calls, {TOKENS['in']} tokens in, "
              f"{TOKENS['out']} tokens out, about ${cost:.3f}")
        for query, score in seen:
            print(f"    {score:.2f}  {query}")
        print(flush=True)


if __name__ == "__main__":
    main()
