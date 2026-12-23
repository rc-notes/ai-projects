"""Models and the course proxy - the parts that don't change.  ✅ GIVEN.

Same proxy as Sessions 7-8:

  - COACH  (``gpt-5.6-sol``)          - answers the member.
  - JUDGE  (``gpt-5-mini``)           - the cheaper model DeepEval uses to grade.
  - EMBED  (``text-embedding-3-small``) - the dense index and the store.

Deep Agents / DeepEval default to other providers, so we pin OpenAI explicitly.
``COACH_MODEL``, ``JUDGE_MODEL`` and ``EMBED_MODEL`` in ``.env`` override the three
defaults, as ``.env.example`` describes.
"""

from __future__ import annotations

import os

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

COACH_MODEL = "gpt-5.6-sol"
JUDGE_MODEL = "gpt-5-mini"
EMBED_MODEL = "text-embedding-3-small"


def coach_model() -> ChatOpenAI:
    """The model the coach answers with."""
    return ChatOpenAI(model=os.environ.get("COACH_MODEL", COACH_MODEL), use_responses_api=True)


def judge_model() -> str:
    """The judge model name DeepEval scores with (DeepEval takes a name string)."""
    return os.environ.get("JUDGE_MODEL", JUDGE_MODEL)


def embedder() -> OpenAIEmbeddings:
    """The embedding model behind the dense retriever."""
    return OpenAIEmbeddings(model=os.environ.get("EMBED_MODEL", EMBED_MODEL))
