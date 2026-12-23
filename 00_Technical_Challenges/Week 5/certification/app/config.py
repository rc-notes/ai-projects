"""Settings, read once from the environment (and `.env` when present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Tracing is on only when a LangSmith key is present, so a missing key never breaks a run.
if not os.environ.get("LANGSMITH_API_KEY", "").strip():
    os.environ["LANGSMITH_TRACING"] = "false"


@dataclass(frozen=True)
class Settings:
    chat_model: str
    embed_model: str
    retriever: str          # "dense" or "hybrid"
    recall_mode: str        # "tool" or "always"
    grounding: str          # "basic" or "strict": how hard the prompt holds the model to its sources
    scope: str              # "basic" or "strict": how out-of-scope requests are declined
    search_k: int
    max_requests_per_ip_per_hour: int
    max_requests_per_day: int
    max_message_chars: int
    guide_dir: Path
    memory_db: Path
    index_cache: Path


def load_settings(**overrides) -> Settings:
    """Build the settings from the environment; keyword arguments override single fields."""
    values = dict(
        chat_model=os.environ.get("CHAT_MODEL", "gpt-5.4-mini"),
        embed_model=os.environ.get("EMBED_MODEL", "text-embedding-3-small"),
        retriever=os.environ.get("RETRIEVER", "hybrid"),
        recall_mode=os.environ.get("RECALL_MODE", "always"),
        grounding=os.environ.get("GROUNDING", "strict"),
        scope=os.environ.get("SCOPE", "strict"),
        search_k=int(os.environ.get("SEARCH_K", "4")),
        max_requests_per_ip_per_hour=int(os.environ.get("MAX_REQUESTS_PER_IP_PER_HOUR", "20")),
        max_requests_per_day=int(os.environ.get("MAX_REQUESTS_PER_DAY", "300")),
        max_message_chars=int(os.environ.get("MAX_MESSAGE_CHARS", "1000")),
        guide_dir=ROOT / "data" / "guide",
        memory_db=Path(os.environ.get("MEMORY_DB", ROOT / "data" / "memory.sqlite3")),
        index_cache=ROOT / "data" / "index_cache.json",
    )
    values.update(overrides)
    if values["retriever"] not in ("dense", "hybrid"):
        raise ValueError("RETRIEVER must be 'dense' or 'hybrid'")
    if values["recall_mode"] not in ("tool", "always"):
        raise ValueError("RECALL_MODE must be 'tool' or 'always'")
    if values["grounding"] not in ("basic", "strict"):
        raise ValueError("GROUNDING must be 'basic' or 'strict'")
    if values["scope"] not in ("basic", "strict"):
        raise ValueError("SCOPE must be 'basic' or 'strict'")
    return Settings(**values)
