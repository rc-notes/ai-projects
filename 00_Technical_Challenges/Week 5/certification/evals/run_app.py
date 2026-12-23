"""Run the app over the test set and save every case: reply, tool trace, retrieved text, tokens, cost, time.

Run this:

    uv run python -m evals.run_app --version v0 --retriever dense --recall tool --grounding basic
    uv run python -m evals.run_app --version v1 --retriever hybrid --recall tool --grounding basic
    uv run python -m evals.run_app --version v2 --retriever hybrid --recall tool --grounding strict
    uv run python -m evals.run_app --version v3 --retriever hybrid --recall always --grounding strict
    uv run python -m evals.run_app --version v4 --retriever hybrid --recall always --grounding strict --scope strict

Each case gets its own member id, so no memory leaks between cases. The facts
a case lists are saved for that member first, as if a trainer had told the
assistant earlier. Output: evals/results/<version>_run.jsonl (one case per
line). Every case is paid model calls; the whole set costs a few cents.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from app.agent import run_turn
from app.config import load_settings
from app.corpus import load_chunks
from app.memory import MemberMemory
from app.retrieval import GuideIndex

HERE = Path(__file__).parent
RESULTS = HERE / "results"


def load_dataset(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", required=True, help="a name for this run, e.g. v0")
    parser.add_argument("--retriever", choices=["dense", "hybrid"], required=True)
    parser.add_argument("--recall", choices=["tool", "always"], required=True)
    parser.add_argument("--grounding", choices=["basic", "strict"], required=True)
    parser.add_argument("--scope", choices=["basic", "strict"], default="basic",
                        help="v0 to v3 used basic; v4 strict")
    parser.add_argument("--dataset", default=str(HERE / "dataset.jsonl"))
    parser.add_argument("--only", nargs="*", help="run only these case ids")
    args = parser.parse_args()

    RESULTS.mkdir(exist_ok=True)
    out_path = RESULTS / f"{args.version}_run.jsonl"
    if out_path.exists() and not args.only:
        raise SystemExit(f"{out_path} exists; saved runs are evidence, pick a new --version")
    memory_path = RESULTS / f"{args.version}_memory.sqlite3"
    memory_path.unlink(missing_ok=True)

    settings = load_settings(retriever=args.retriever, recall_mode=args.recall,
                             grounding=args.grounding, scope=args.scope, memory_db=memory_path)
    index = GuideIndex(load_chunks(settings.guide_dir), settings.embed_model, settings.index_cache)
    texts = {c.id: c.text for c in index.chunks}
    memory = MemberMemory(memory_path)

    cases = load_dataset(Path(args.dataset))
    if args.only:
        cases = [c for c in cases if c["id"] in set(args.only)]
    with open(out_path, "w", encoding="utf-8") as out:
        for case in cases:
            member = f"{args.version}-{case['id']}"
            for fact in case.get("facts", []):
                memory.add(member, fact)
            record = {"id": case["id"], "version": args.version, "retriever": args.retriever,
                      "recall_mode": args.recall, "grounding": args.grounding, "scope": args.scope, "question": case["question"]}
            try:
                result = run_turn(settings, index, memory, member, "t1", case["question"])
            except Exception as exc:  # record the failure and go on
                record.update(error=f"{type(exc).__name__}: {exc}", reply="", tool_calls=[], seconds=0.0)
                out.write(json.dumps(record) + "\n")
                print(f"{case['id']}: ERROR {type(exc).__name__}", flush=True)
                continue
            context: list[str] = []
            for call in result.tool_calls:
                if call["tool"] == "search_gym_guide":
                    context += [texts[i] for i in call.get("ids", []) if i in texts]
                elif call["tool"] == "search_medlineplus":
                    context += call.get("texts", [])
            record.update(
                reply=result.reply,
                tool_calls=result.tool_calls,
                tools_called=[c["tool"] for c in result.tool_calls],
                retrieval_context=context,
                member_facts=memory.facts(member),
                model_calls=result.model_calls,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                cost_usd=result.cost_usd,
                seconds=result.seconds,
                stopped_by_limit=result.stopped_by_limit,
            )
            out.write(json.dumps(record) + "\n")
            out.flush()
            print(f"{case['id']}: {result.seconds:.1f}s, tools={record['tools_called']}", flush=True)
            time.sleep(0.2)
    print(f"saved {out_path}")


if __name__ == "__main__":
    main()
