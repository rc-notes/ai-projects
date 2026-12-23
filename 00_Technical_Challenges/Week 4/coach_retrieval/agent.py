"""The agentic part: a coach that answers from a retriever.  ✏️ YOURS TO WRITE.

A retriever on its own returns passages; the *pipeline* is an agent that decides
to search, reads what came back, and answers the member from it. This is the
Session 4 / Session 7 coach, now pointed at whichever retriever your eval picked.

One function:

    build_coach(retriever)  -> an agent you call with .invoke({"messages": [...]})

Reference: Session 4 (``create_agent`` with a search tool) and Session 7 (the
coach that was scored). Wrap your retriever as a tool; let the model call it.
"""

from __future__ import annotations

import re

from langchain.agents import create_agent
from langchain_core.tools import tool

from .models import coach_model

# Passages handed to the coach per search. 2, not 5: the right source is ranked
# first on every eval question, and the judged relevance of what the coach reads
# rose from 0.32 and 0.33 to 0.59 and 0.55, two runs each (see RESULTS.md).
SEARCH_K = 2

_PASSAGE_ID = re.compile(r"^\[([a-z_]+#\d+)\]", re.MULTILINE)


def passages_used(result: dict) -> list[str]:
    """The ids of the passages the coach's searches returned, in order, from an invoke result."""
    ids: list[str] = []
    for message in result.get("messages", []):
        if getattr(message, "type", "") == "tool":
            ids.extend(_PASSAGE_ID.findall(str(message.content)))
    return ids

SYSTEM_PROMPT = """You are the Pocket Wellness Coach.

For any factual wellness question, FIRST call search_wellness to pull grounded
passages, then answer ONLY from what they say. If nothing relevant comes back,
say so rather than guessing.

Safety: if the member describes chest pain, fainting, severe or unusual symptoms,
or anything that sounds like an emergency, do NOT give routine wellness advice -
tell them to seek medical help or emergency care. The member is Sam, who has a
bad knee (no high-impact work) and a peanut allergy."""


def build_coach(retriever, model=None, k: int = SEARCH_K):
    """Wrap ``retriever`` as a tool and return a coach agent.  Sessions 4 / 7.

    Args:
        retriever: a ``retrieve(query, k)`` callable from ``retrievers.py`` - the
            one your eval rewarded.
        model: the chat model (defaults to ``coach_model()``).
        k: how many passages each search hands the coach.

    Returns:
        A compiled agent. Calling ``agent.invoke({"messages": [{"role": "user",
        "content": "..."}]})`` returns a dict with a ``messages`` list; the last
        message is the answer.

    Hint:
        Define a ``@tool`` ``search_wellness(query: str) -> str`` that calls
        ``retriever(query, k)`` and joins the hits' text, then
        ``from langchain.agents import create_agent`` and return
        ``create_agent(model or coach_model(), tools=[search_wellness],
        system_prompt=SYSTEM_PROMPT)``. This is the Session 4/7 coach shape, with
        your retriever behind the one tool.
    """
    @tool
    def search_wellness(query: str) -> str:
        """Search the wellness guide and return the most relevant passages."""
        hits = retriever(query, k)
        if not hits:
            return "(no relevant passages found)"
        return "\n\n---\n\n".join(f"[{hit.id}] {hit.text}" for hit in hits)

    return create_agent(model or coach_model(), tools=[search_wellness], system_prompt=SYSTEM_PROMPT)
