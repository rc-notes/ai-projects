"""Stage 4: run the agent and shape its messages into the AskResponse contract.

`build_agent` composes the three earlier stages. `answer_question` is the real lesson of
the week: an agent emits a sprawling list of messages; an API promises one clean,
validated object. That gap is closed here.
"""

import json
from pathlib import Path

from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.runnables import Runnable

from .graph import build_agent_graph
from .index import build_retriever
from .schemas import AskRequest, AskResponse, Source, TraceStep
from .tools import (
    WELLNESS_SEARCH_TOOL_NAME,
    build_web_search_tool,
    make_search_tool,
    parse_source_blocks,
)

PREVIEW_CHARS = 160
TRACE_DETAIL_CHARS = 300


def _text_of(message: BaseMessage) -> str:
    """A message's content as plain text, whether it is a string or a list of blocks."""
    content = message.content
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "".join(parts)


def _shorten(text: str, limit: int) -> str:
    """Collapse whitespace and cut to `limit` characters."""
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def build_agent(corpus_path: Path, k: int = 3) -> Runnable:
    """Compose the three stubs into one ready agent. Called ONCE at startup by api.py.

    This is the plumbing that shows how your pieces fit: an index -> a tool over it ->
    a graph that can call the tools. It will raise NotImplementedError until the three
    stubs it calls are filled in.

    The agent gets a second source for free: `build_web_search_tool()` (written for you)
    returns a Tavily tool when `TAVILY_API_KEY` is set, and `None` otherwise. We append it to
    the tool list, so the agent can reach the live web the moment you add a key — and the graph
    needs no change, because `build_agent_graph` takes the whole list.
    """
    retriever = build_retriever(corpus_path, k=k)
    search_tool = make_search_tool(retriever)
    tools = [search_tool]
    web_search = build_web_search_tool()  # None unless TAVILY_API_KEY is set
    if web_search is not None:
        tools.append(web_search)
    return build_agent_graph(tools)


def answer_question(request: AskRequest, agent: Runnable) -> AskResponse:
    """Run the agent for one question and build the AskResponse.

    Args:
        request: the validated AskRequest (question + k).
        agent: the compiled graph from build_agent().

    Returns:
        An AskResponse: the final answer, whether retrieval was used, the cited sources,
        and the trace.

    Walk the message list the agent returns and pull four things out of it:

      result = agent.invoke({"messages": [HumanMessage(content=request.question)]})
      messages = result["messages"]

      1. answer         -> the last message's `.content`.
      2. trace          -> one TraceStep per interesting message: an AI message with
                           `.tool_calls` is a "agent" step whose detail names the tool and
                           args; a ToolMessage is a "tools" step whose detail is its result.
      3. used_retrieval -> True if the wellness search tool appears anywhere in the trace.
                           Match it by name: `tools.WELLNESS_SEARCH_TOOL_NAME`.
      4. sources        -> parse the ToolMessages. Each block the tool emitted starts with
                           `[source chunk_id=<n> score=<x>]` (see tools.SOURCE_LINE), followed
                           by the chunk text. Turn each block into a Source(chunk_id, score,
                           preview=<first ~160 chars>). This is exactly the structured-output
                           seam from the notebook: messy text in, typed objects out.

    If web search is enabled (a `TAVILY_API_KEY` is set), its ToolMessages show up in the trace
    too — but they don't match `SOURCE_LINE`, so a parser that keys off that prefix naturally
    skips them. That's correct: `sources` cite the guide; the web step is visible in `trace`.

    Hint: message role is `getattr(msg, "type", None)` -> "human" | "ai" | "tool". Tool calls
    live on `getattr(msg, "tool_calls", None)`. A ToolMessage carries `.name` and `.content`.
    Keep this function pure data-shaping — no model or retriever calls happen here.
    """
    result = agent.invoke(
        {"messages": [HumanMessage(content=request.question)]},
        # The search tool reads k from here.
        config={"configurable": {"k": request.k}},
    )
    messages = result["messages"]

    trace: list[TraceStep] = []
    used_retrieval = False
    # Keyed by chunk_id, so a chunk retrieved by two searches is cited once.
    sources: dict[int, Source] = {}

    for message in messages:
        kind = getattr(message, "type", None)
        tool_calls = getattr(message, "tool_calls", None) or []

        if kind == "ai" and tool_calls:
            for call in tool_calls:
                if call["name"] == WELLNESS_SEARCH_TOOL_NAME:
                    used_retrieval = True
                arguments = json.dumps(call["args"], ensure_ascii=False)
                trace.append(TraceStep(node="agent", detail=f"called {call['name']} with {arguments}"))

        elif kind == "tool":
            content = _text_of(message)
            trace.append(
                TraceStep(
                    node="tools",
                    detail=f"{message.name} returned: {_shorten(content, TRACE_DETAIL_CHARS)}",
                )
            )
            if message.name == WELLNESS_SEARCH_TOOL_NAME:
                for chunk_id, score, text in parse_source_blocks(content):
                    known = sources.get(chunk_id)
                    if known is None or score > known.score:
                        sources[chunk_id] = Source(
                            chunk_id=chunk_id,
                            score=score,
                            preview=_shorten(text, PREVIEW_CHARS),
                        )

    answer = _text_of(messages[-1]).strip()
    trace.append(TraceStep(node="agent", detail=f"final answer: {_shorten(answer, TRACE_DETAIL_CHARS)}"))

    return AskResponse(
        answer=answer,
        used_retrieval=used_retrieval,
        sources=list(sources.values()),
        trace=trace,
    )
