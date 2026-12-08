"""Type a list of test lines into the coach and save what happened on each turn.

Run this:

    uv run python record_conversations.py test_memory.txt memory_after.txt

Add ``--recall tool`` to record the coach as it was before the always-on recall
was added.

Each line of the input file is one thing to type. ``/new`` starts a fresh
conversation, exactly as it does in the interactive coach. Blank lines and
lines starting with ``#`` are skipped.

For every turn the output file records the reply, the tools called on that
turn only (the interactive coach prints the tools of the whole conversation so
far), the files that appeared in ``workspace/``, how many times older turns
were recapped, and how long the turn took.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from dotenv import load_dotenv

WORKSPACE = Path("workspace")
HISTORY_DIR = WORKSPACE / "conversation_history"

# The one argument worth showing for each tool, so a line of the record says
# what the call was for.
ARGUMENT_TO_SHOW = {
    "task": "subagent_type",
    "write_file": "file_path",
    "edit_file": "file_path",
    "read_file": "file_path",
    "ls": "path",
    "remember_preference": "preference",
    "recall_preferences": "query",
    "search_guide": "query",
}


def workspace_files() -> set[str]:
    """Files the coach has written, leaving out the archived chat history."""
    if not WORKSPACE.exists():
        return set()
    return {
        str(path.relative_to(WORKSPACE))
        for path in WORKSPACE.rglob("*")
        if path.is_file() and HISTORY_DIR not in path.parents
    }


def recap_count() -> int:
    """How many recaps of older turns have been archived so far.

    Each recap adds a "## Summarized at <time>" heading to the archive. When
    the coach reads its own archive, that text is archived again, headings
    included, so each distinct time is counted once.
    """
    if not HISTORY_DIR.exists():
        return 0
    stamps = set()
    for path in HISTORY_DIR.glob("*.md"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("## Summarized at "):
                stamps.add((path.name, line))
    return len(stamps)


def describe(call: dict) -> str:
    """One tool call as ``name(argument)``."""
    name = call["name"]
    key = ARGUMENT_TO_SHOW.get(name)
    if key is None:
        return name
    value = " ".join(str(call["args"].get(key, "")).split())
    if len(value) > 70:
        value = value[:67] + "..."
    return f"{name}({value})"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lines_file", type=Path, help="the lines to type, one per line")
    parser.add_argument("output_file", type=Path, help="where to save the record")
    parser.add_argument("--recall", choices=["always", "tool"], default="always")
    args = parser.parse_args()
    lines_file, output_file = args.lines_file, args.output_file

    load_dotenv(".env")
    from wellness_coach.agent import build_wellness_agent

    agent = build_wellness_agent(user_id="sam", always_recall=args.recall == "always")
    lines = [
        line.strip()
        for line in lines_file.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]

    record: list[str] = []
    messages: list = []
    seen_ids: set[str] = set()
    turn = 0

    for line in lines:
        if line == "/new":
            messages, seen_ids = [], set()
            record.append("=" * 72 + "\n/new  (a fresh conversation; the memory store is kept)\n")
            continue

        turn += 1
        files_before, recaps_before = workspace_files(), recap_count()
        started = time.time()
        result = agent.invoke({"messages": [*messages, {"role": "user", "content": line}]})
        seconds = round(time.time() - started)

        new_messages = [m for m in result["messages"] if m.id not in seen_ids]
        calls = [
            describe(call)
            for message in new_messages
            for call in (getattr(message, "tool_calls", None) or [])
        ]
        model_calls = [m for m in new_messages if getattr(m, "usage_metadata", None)]
        input_tokens = sum(m.usage_metadata["input_tokens"] for m in model_calls)
        new_files = sorted(workspace_files() - files_before)

        messages = list(result["messages"])
        seen_ids = {m.id for m in messages}

        record.append(
            "=" * 72
            + f"\nTurn {turn}\nyou> {line}\n\ncoach> {result['messages'][-1].text}\n\n"
            + "tools this turn:\n"
            + ("".join(f"  {c}\n" for c in calls) or "  (none)\n")
            + f"new files: {', '.join(new_files) or '(none)'}\n"
            + f"recaps of older turns: {recap_count() - recaps_before}\n"
            + f"coordinator model calls: {len(model_calls)}, "
            + f"input tokens: {input_tokens}, seconds: {seconds}\n"
        )
        # Save after every turn, so a run that stops early keeps what it has.
        output_file.write_text("\n".join(record), encoding="utf-8")
        print(f"turn {turn} done in {seconds}s: {len(calls)} tool calls", flush=True)

    print(f"saved {output_file}")


if __name__ == "__main__":
    main()
