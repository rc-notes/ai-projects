"""Models and the sandboxed workspace - the parts that don't change.  ✅ GIVEN.

Same course proxy as Sessions 3–6:

  - COORDINATOR (``gpt-5.6-sol``)  - max capability; plans and delegates.
  - WORKER      (``gpt-5.4-mini``) - cheaper; staffs subagents and summarization.

A deep agent makes many model calls per turn, and each call resends the whole
conversation, so a run on the coordinator above is not cheap. Setting
``COACH_COORDINATOR_MODEL`` or ``COACH_WORKER_MODEL`` in ``.env`` swaps in a
cheaper model without changing this file.

Deep Agents defaults to Anthropic models, so we pass ``ChatOpenAI`` instances
explicitly (coordinator AND workers) to keep every call on the OpenAI proxy via
the Responses API. You should not need to edit this file.
"""

from __future__ import annotations

import os
from pathlib import Path

from deepagents.backends import FilesystemBackend
from langchain_openai import ChatOpenAI

COORDINATOR_MODEL = "gpt-5.6-sol"
WORKER_MODEL = "gpt-5.4-mini"


def coordinator_model() -> ChatOpenAI:
    """The max-capability model that reasons, plans, and delegates."""
    name = os.environ.get("COACH_COORDINATOR_MODEL", COORDINATOR_MODEL)
    return ChatOpenAI(model=name, use_responses_api=True)


def worker_model() -> ChatOpenAI:
    """The cheaper model for subagents and summarization (high-volume steps)."""
    name = os.environ.get("COACH_WORKER_MODEL", WORKER_MODEL)
    return ChatOpenAI(model=name, use_responses_api=True)


def make_backend(workspace: str | Path = "workspace") -> FilesystemBackend:
    """A sandboxed filesystem the agent's file tools are confined to.

    ``virtual_mode=True`` restricts every ``ls`` / ``read_file`` / ``write_file``
    call to this folder, so the agent can never touch anything outside it. This
    is Pillar ② (context management): long outputs - the 30-day plan, each daily
    check-in, the weekly report - live on disk instead of clogging the window.
    """
    root = Path(workspace)
    root.mkdir(exist_ok=True)
    return FilesystemBackend(root_dir=str(root.absolute()), virtual_mode=True)
