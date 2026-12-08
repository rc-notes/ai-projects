"""Pillar ③ - Delegation: specialists the coordinator can spawn.  ✏️ YOURS TO WRITE.

A single agent with "exercise + nutrition + sleep + research" crammed into one
prompt gets muddled and its context fills with everyone's tool output. The Deep
Agents answer (Task 7, Task 12) is **subagents**: the coordinator hands a sub-job
to a specialist that runs in its *own fresh context window* via the built-in
``task`` tool, and only the specialist's answer comes back - not its scratch work.

A subagent is just a dict. You return a list of them.

Reference: Deep Agents notebook, Task 7 (``research_subagent`` / ``writing_subagent``)
and Task 12 (the ``specialist(...)`` helper building three domain experts).
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI

USER_CONSTRAINTS = (
    "The user is Sam. Sam has a bad knee: nothing high-impact, so no running, "
    "jumping, or deep lunges. Sam has a peanut allergy: no peanuts, peanut "
    "butter, or peanut oil, in any meal or snack."
)

# name, when the coordinator should pick it, and what it is told to do.
SPECIALISTS = [
    (
        "exercise-specialist",
        "Workouts, movement, and activity schedules. Use for any exercise or "
        "physical-activity part of a plan, and for changing one after feedback.",
        "You plan exercise for a wellness coach. Give a concrete schedule: the "
        "activity, how long, and how hard, for each day asked about. Start "
        "easy and build up week by week.",
    ),
    (
        "nutrition-specialist",
        "Meals, snacks, hydration, and eating habits. Use for any food or "
        "drink part of a plan, and for changing one after feedback.",
        "You plan eating habits for a wellness coach. Give specific meals and "
        "snacks with plain ingredients, and simple daily targets such as "
        "water and fiber. Check every item against the user's allergy.",
    ),
    (
        "sleep-specialist",
        "Sleep, stress, and wind-down routines. Use for any sleep, rest, or "
        "stress-management part of a plan, and for changing one after feedback.",
        "You plan sleep and stress habits for a wellness coach. Give a "
        "concrete routine: times, steps, and one small habit to add each week.",
    ),
]

def build_specialists(worker: ChatOpenAI, tools: list | None = None) -> list[dict]:
    """Return **at least two** specialist subagent definitions.

    Each specialist is a dict with these keys:

        - ``name``:         short identifier the coordinator delegates to.
        - ``description``:  one line - *when* the coordinator should pick this one
                            (the coordinator routes on this, so make it crisp).
        - ``system_prompt``: the specialist's focused instructions, including
                            Sam's constraints (bad knee → no high-impact;
                            peanut allergy → no peanuts).
        - ``model``:        the ``worker`` model (cheap, context-isolated).
        - ``tools``:        (optional) tools this specialist may use, e.g. web
                            search or the guide tool from ``tools``.

    Args:
        worker: the cheap model to staff specialists with.
        tools: shared tools (guide search, web search) you may hand to specialists.

    Returns:
        A list of two or more such dicts. The 30-Day Challenge wants at least an
        **exercise** specialist and a **nutrition** specialist; a **mindfulness
        / sleep** one is a natural third.

    Hint:
        Keep each prompt narrow - that focus is the whole point. Copy the shape
        from Deep Agents Task 12's ``specialist(name, desc, expertise)`` helper,
        then write prompts in your own words.
    """
    shared_tools = list(tools or [])
    return [
        {
            "name": name,
            "description": description,
            "system_prompt": (
                f"{role}\n\n{USER_CONSTRAINTS}\n\n"
                "Search the wellness guide for facts before you rely on your own "
                "knowledge. Reply with the finished piece only, in Markdown, "
                "ready to be saved to a file. Do not ask questions back."
            ),
            "model": worker,
            "tools": shared_tools,
        }
        for name, description, role in SPECIALISTS
    ]
