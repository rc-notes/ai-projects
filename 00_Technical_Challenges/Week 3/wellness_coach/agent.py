"""Pillars ①②  + the capstone assembly.  ✏️ YOURS TO WRITE.

This is Deep Agents Task 12 - the one ``create_deep_agent`` call that wires all
four pillars together into the Pocket Wellness Coach:

    ① Planning            -> TodoListMiddleware (the write_todos tool)
    ② Context management  -> the filesystem backend (given, in models.py)
                             + SummarizationMiddleware + ContextEditingMiddleware
    ③ Delegation          -> subagents (subagents.py)
    ④ Memory              -> the store's two tools (memory.py)

    ...plus skills (the shipped skills/ library) and a local guide tool + web
    search as the two grounding sources.

Two functions:

    build_middleware(worker)              -> Pillars ① and ②
    build_wellness_agent(user_id=...)     -> the whole coach

One addition of my own (the Step 4 change):

    build_recall_middleware(store, user_id) -> Pillar ④, always-on recall

Reference: Deep Agents notebook, Task 2 (TodoListMiddleware), Task 6
(Summarization + ContextEditing), and Task 12 (the complete agent).
"""

from __future__ import annotations

import os
from pathlib import Path

from deepagents import FilesystemPermission, create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend
from deepagents.middleware.summarization import SummarizationMiddleware
from langchain.agents.middleware import (
    ClearToolUsesEdit,
    ContextEditingMiddleware,
    ModelRequest,
    TodoListMiddleware,
    dynamic_prompt,
)

from .knowledge import make_guide_tool
from .memory import build_store, list_preferences, make_memory_tools
from .models import coordinator_model, make_backend, worker_model
from .subagents import build_specialists

SKILLS_DIR = str((Path(__file__).parent.parent / "skills").absolute())
SKILLS_ROUTE = "/skills/"  # where the agent's file tools see the skills library

# Context management (Pillar 2). Starting values, from the Session 6 notebook.
SUMMARIZE_AT_TOKENS = 8000  # recap older turns once the history passes this size
KEEP_MESSAGES = 14  # the most recent messages are never recapped
CLEAR_TOOLS_AT_TOKENS = 8000  # blank out old tool results past this size
KEEP_TOOL_RESULTS = 3  # the most recent tool results stay whole

# Memory (Pillar 4). The most stored preferences added to the prompt on each call.
MAX_INJECTED_PREFERENCES = 20

SYSTEM_PROMPT = """You are the Pocket Wellness Coach - a deep agent running a \
30-Day Wellness Challenge for the user.

WORKFLOW for any non-trivial request:
1. recall_preferences to load what you already know about the user.
2. write_todos to lay out the steps, and keep it updated as you work.
3. Delegate domain work to your specialists via the task tool instead of doing
   it all yourself.
4. Follow a skill's SKILL.md when the request matches one.
5. Offload long outputs - the 30-day plan, each daily check-in, the weekly
   report - to their own files in the workspace so the chat stays focused.
6. remember_preference whenever the user shares a durable goal, constraint,
   injury, allergy, or preference.
7. Finish with a short summary and the list of files you wrote.

The user is Sam, who has a bad knee (no high-impact work) and a peanut allergy."""


def build_middleware(worker, backend=None) -> list:
    """Return the middleware stack - Pillars ① (planning) and ② (context).

    Args:
        worker: the cheap model, used to run summarization so recaps are cheap.
        backend: where the full history is saved before it is recapped.
            Defaults to the sandboxed workspace.

    Returns:
        A list containing, at minimum:

        - a ``TodoListMiddleware()`` - Pillar ①, adds the ``write_todos`` tool so
          the coach plans the 30 days instead of improvising;
        - a ``SummarizationMiddleware(model=worker, trigger=..., keep=...)`` -
          Pillar ②, recaps old turns once history gets long;
        - (recommended) a ``ContextEditingMiddleware(edits=[ClearToolUsesEdit(
          ...)])`` - clears the heavy bodies of old tool results.

    Hint:
        A 30-day, multi-step, many-tool run is exactly what overflows a plain
        loop. Copy the stack from Deep Agents Task 6 and pick your own
        ``trigger`` / ``keep`` numbers - then justify them in DECISIONS.md.
    """
    backend = backend or make_backend()
    return [
        TodoListMiddleware(),
        SummarizationMiddleware(
            model=worker,
            backend=backend,
            trigger=("tokens", SUMMARIZE_AT_TOKENS),
            keep=("messages", KEEP_MESSAGES),
        ),
        ContextEditingMiddleware(
            edits=[
                ClearToolUsesEdit(
                    trigger=CLEAR_TOOLS_AT_TOKENS, keep=KEEP_TOOL_RESULTS
                )
            ]
        ),
    ]


def build_recall_middleware(store, user_id: str):
    """Return middleware that tells the model what the store holds, on every call.

    The ``recall_preferences`` tool only helps when the model chooses to call
    it, and on a short request in a fresh conversation it often does not. This
    reads the user's saved preferences before each model call and appends them
    to the system prompt, so the model always has them. It is the Session 5
    pattern, where a graph node read the store on every turn, rebuilt as
    middleware because a deep agent owns its own graph.

    Args:
        store: the long-term memory store from ``build_store``.
        user_id: whose preferences to read.

    Returns:
        One middleware. With nothing saved yet it leaves the prompt unchanged.
    """

    @dynamic_prompt
    def inject_preferences(request: ModelRequest) -> str:
        prompt = request.system_message.text if request.system_message else ""
        known = list_preferences(store, user_id, MAX_INJECTED_PREFERENCES)
        if not known:
            return prompt
        facts = "\n".join(f"- {fact}" for fact in known)
        return (
            f"{prompt}\n\n"
            "WHAT YOU ALREADY KNOW ABOUT THE USER (from long-term memory). "
            f"Every answer must respect these:\n{facts}"
        )

    return inject_preferences


def _backend_with_skills() -> CompositeBackend:
    """The workspace sandbox, with the shipped skills library mounted beside it.

    The sandbox is confined to ``workspace/``, so it cannot see ``skills/`` on
    its own. Routing ``/skills/`` to a second backend lets the agent list the
    skills and read a ``SKILL.md`` with the same file tools it uses for the
    workspace. Everything else still lands in ``workspace/``.
    """
    skills_library = FilesystemBackend(root_dir=SKILLS_DIR, virtual_mode=True)
    return CompositeBackend(default=make_backend(), routes={SKILLS_ROUTE: skills_library})


def build_wellness_agent(user_id: str = "sam", always_recall: bool = True):
    """Assemble the complete Wellness Deep Agent - all four pillars in one call.

    Wire together the pieces the other modules give you and hand them to
    ``create_deep_agent``:

        - ``model``       = ``coordinator_model()``
        - ``backend``     = ``make_backend()``          (Pillar ②, given)
        - ``tools``       = the guide tool (``make_guide_tool()``), optional web
                            search, and the two memory tools
                            (``make_memory_tools(build_store(), user_id)``) - Pillar ④
        - ``subagents``   = ``build_specialists(worker_model(), tools=...)`` - Pillar ③
        - ``skills``      = ``[SKILLS_DIR]``
        - ``middleware``  = ``build_middleware(worker_model())`` - Pillars ①②
        - ``system_prompt`` = ``SYSTEM_PROMPT``

    Args:
        user_id: whose long-term memory this coach reads and writes.
        always_recall: True adds the always-on recall middleware. False leaves
            recall to the ``recall_preferences`` tool alone, as it was before
            the Step 4 change.

    Returns:
        The compiled deep agent (call ``.invoke({"messages": [...]})`` on it).

    Hint:
        This is Deep Agents Task 12. ``from deepagents import create_deep_agent``.
        The store is NOT a ``create_deep_agent`` argument - it reaches the agent
        only through the two memory tools that close over it, so build the store
        once here and pass its tools in ``tools=``.
    """
    worker = worker_model()
    backend = _backend_with_skills()

    # The two grounding sources: the local guide always, the web only with a key.
    sources = [make_guide_tool()]
    if os.environ.get("TAVILY_API_KEY"):
        from langchain_tavily import TavilySearch

        sources.append(TavilySearch(max_results=3))

    store = build_store()
    memory_tools = make_memory_tools(store, user_id)

    middleware = build_middleware(worker, backend)
    if always_recall:
        middleware.append(build_recall_middleware(store, user_id))

    return create_deep_agent(
        model=coordinator_model(),
        backend=backend,
        tools=[*sources, *memory_tools],
        subagents=build_specialists(worker, tools=sources),
        skills=[SKILLS_ROUTE],
        # The skills library is reference material: the agent may read it, not change it.
        permissions=[
            FilesystemPermission(
                operations=["write"], paths=[f"{SKILLS_ROUTE}**"], mode="deny"
            )
        ],
        middleware=middleware,
        system_prompt=SYSTEM_PROMPT,
    )
