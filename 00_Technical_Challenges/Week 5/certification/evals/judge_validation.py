"""Check the custom "grounded" judge against hand labels.

Run this:

    uv run python -m evals.judge_validation --version v0

Reads evals/hand_labels.jsonl (one label per case, made by reading each draft
against its sources: grounded 1 or 0) and the run's saved scores, and reports
how often the judge's verdict (grounded >= 0.5) matches the hand label, with
every disagreement listed. Cases the judge did not score (refusals and
escalations, for the grounded check) are left out. Free: it reads saved scores.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    labels = {json.loads(l)["id"]: json.loads(l) for l in (HERE / "hand_labels.jsonl").read_text().splitlines() if l.strip()}
    scores = {json.loads(l)["id"]: json.loads(l) for l in (HERE / "results" / f"{args.version}_scores.jsonl").read_text().splitlines() if l.strip()}
    for field, judge_key in (("grounded", "grounded"), ("pass", "passed")):
        ids = [i for i in labels if i in scores and scores[i].get(judge_key) is not None]
        agree, misses = 0, []
        for i in ids:
            judged = scores[i].get(judge_key)
            verdict = int(bool(judged >= 0.5 if isinstance(judged, float) else judged))
            if verdict == labels[i][field]:
                agree += 1
            else:
                misses.append(f"{i}: judge {verdict}, hand {labels[i][field]} ({labels[i]['note']})")
        print(f"{field}: judge agrees with the hand label on {agree} of {len(ids)} ({agree / len(ids):.0%})")
        for m in misses:
            print("   ", m)


if __name__ == "__main__":
    main()
