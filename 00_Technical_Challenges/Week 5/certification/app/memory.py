"""Long-term memory: durable facts about each member, kept in SQLite.

A fact is one short sentence a trainer told the assistant about a member, such
as "Sam has a bad left knee" or "Sam is lactose intolerant". Facts are keyed by
member id, so one member's facts never reach another member's drafts.
Short-term memory, the conversation itself, is kept by the agent's
checkpointer per thread (see agent.py).
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

MAX_FACTS_IN_PROMPT = 20


class MemberMemory:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS facts ("
            " id INTEGER PRIMARY KEY, member_id TEXT NOT NULL, fact TEXT NOT NULL,"
            " created TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        self._db.commit()

    def add(self, member_id: str, fact: str) -> None:
        fact = " ".join(fact.split())[:300]
        with self._lock:
            exists = self._db.execute(
                "SELECT 1 FROM facts WHERE member_id = ? AND lower(fact) = lower(?)", (member_id, fact)
            ).fetchone()
            if not exists:
                self._db.execute("INSERT INTO facts (member_id, fact) VALUES (?, ?)", (member_id, fact))
                self._db.commit()

    def facts(self, member_id: str, limit: int = MAX_FACTS_IN_PROMPT) -> list[str]:
        """The member's most recent facts, oldest first."""
        with self._lock:
            rows = self._db.execute(
                "SELECT fact FROM facts WHERE member_id = ? ORDER BY id DESC LIMIT ?", (member_id, limit)
            ).fetchall()
        return [r[0] for r in reversed(rows)]

    def clear(self, member_id: str) -> None:
        with self._lock:
            self._db.execute("DELETE FROM facts WHERE member_id = ?", (member_id,))
            self._db.commit()
