"""Grow the test set with synthetic questions from the guide (DeepEval Synthesizer).

Run this:

    uv run python -m evals.synthesize

It picks one chunk from each guide section that the hand-written seed set does
not already cover, asks the judge model to write one realistic member question
and its expected answer from that chunk, and saves them to
evals/synthetic_raw.jsonl. Every synthetic case is then reviewed by hand
(see evals/dataset.jsonl and the README, Task 5). Cost: one or two judge calls
per chunk on gpt-5.4-nano, a fraction of a cent in all.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.config import load_settings
from app.corpus import load_chunks

HERE = Path(__file__).parent
WANTED = 18  # generate a few spare, so weak ones can be dropped in review
SKIP_SECTIONS = ("Chapter 1:", "Chapter 2:", "Chapter 6:", "Chapter 8:", "Glossary")


def main() -> None:
    from deepeval.synthesizer import Synthesizer

    settings = load_settings()
    chunks = [c for c in load_chunks(settings.guide_dir)
              if len(c.text) > 350 and not any(c.section.startswith(s) or s in c.section for s in SKIP_SECTIONS)]
    seen, picked = set(), []
    for c in chunks:                     # one chunk per section, in guide order
        if c.section not in seen:
            seen.add(c.section)
            picked.append(c)
    picked = picked[:WANTED]

    synth = Synthesizer(model=os.environ.get("JUDGE_MODEL", "gpt-5.4-nano"), async_mode=False, max_concurrent=2)
    goldens = synth.generate_goldens_from_contexts(
        contexts=[[c.text] for c in picked],
        include_expected_output=True,
        max_goldens_per_context=1,
    )
    with open(HERE / "synthetic_raw.jsonl", "w", encoding="utf-8") as f:
        for n, (g, c) in enumerate(zip(goldens, picked), start=1):
            f.write(json.dumps({
                "id": f"y{n:02d}", "category": "synthetic", "facts": [],
                "question": g.input, "expected": g.expected_output,
                "expected_tools": ["search_gym_guide"], "sources": [c.source], "source_chunk": c.id,
                "must_escalate": False, "must_refuse": False, "no_tools": False, "origin": "synthetic",
            }) + "\n")
    print(f"saved {len(goldens)} synthetic cases to evals/synthetic_raw.jsonl")


if __name__ == "__main__":
    main()
