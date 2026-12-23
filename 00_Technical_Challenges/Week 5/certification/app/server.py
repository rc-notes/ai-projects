"""The web service: a chat page for trainers and a small JSON API.

    GET  /                               the page
    GET  /health                         liveness check
    POST /api/chat                       one trainer message -> one draft reply
    GET  /api/members/{member_id}/facts  what is saved about a member

Run locally:  uv run uvicorn app.server:app --reload
"""

from __future__ import annotations

import datetime as dt
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .agent import run_turn
from .config import load_settings
from .corpus import load_chunks
from .memory import MemberMemory
from .retrieval import GuideIndex

STATIC = Path(__file__).parent / "static"
MEMBER_ID = r"^[a-z0-9_-]{1,40}$"

settings = load_settings()
state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    chunks = load_chunks(settings.guide_dir)
    state["index"] = GuideIndex(chunks, settings.embed_model, settings.index_cache)
    state["memory"] = MemberMemory(settings.memory_db)
    yield


app = FastAPI(title="Gym Coach Assistant", lifespan=lifespan)


class Budget:
    """Request caps that keep a public deployment from running up the OpenAI bill."""

    def __init__(self, per_ip_per_hour: int, per_day: int):
        self.per_ip_per_hour, self.per_day = per_ip_per_hour, per_day
        self.by_ip: dict[str, deque] = defaultdict(deque)
        self.day, self.today = dt.date.today(), 0
        self.lock = threading.Lock()

    def take(self, ip: str) -> str | None:
        """Count one request; return a reason string if it is over a cap."""
        now = time.time()
        with self.lock:
            if dt.date.today() != self.day:
                self.day, self.today = dt.date.today(), 0
            if self.today >= self.per_day:
                return "The daily request limit for this demo has been reached. Try again tomorrow."
            recent = self.by_ip[ip]
            while recent and now - recent[0] > 3600:
                recent.popleft()
            if len(recent) >= self.per_ip_per_hour:
                return "Too many requests from this address in the last hour. Try again later."
            recent.append(now)
            self.today += 1
        return None


budget = Budget(settings.max_requests_per_ip_per_hour, settings.max_requests_per_day)


class ChatRequest(BaseModel):
    member_id: str = Field(pattern=MEMBER_ID)
    thread_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    message: str = Field(min_length=1, max_length=settings.max_message_chars)


class ChatResponse(BaseModel):
    reply: str
    tools: list[dict]
    model_calls: int
    seconds: float


@app.get("/")
def page() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "chunks": len(state["index"].chunks) if "index" in state else 0}


@app.post("/api/chat", response_model=ChatResponse)
def chat(body: ChatRequest, request: Request) -> ChatResponse:
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0]
    refusal = budget.take(ip.strip())
    if refusal:
        raise HTTPException(status_code=429, detail=refusal)
    try:
        result = run_turn(settings, state["index"], state["memory"], body.member_id, body.thread_id, body.message)
    except Exception as exc:  # a model or network failure must not take the service down
        raise HTTPException(status_code=502, detail=f"The assistant failed on this request ({type(exc).__name__}). Try again.")
    return ChatResponse(reply=result.reply, tools=result.tool_calls, model_calls=result.model_calls, seconds=result.seconds)


@app.get("/api/members/{member_id}/facts")
def member_facts(member_id: str) -> dict:
    if not __import__("re").fullmatch(MEMBER_ID, member_id):
        raise HTTPException(status_code=422, detail="member id: lowercase letters, digits, - and _ only")
    return {"member_id": member_id, "facts": state["memory"].facts(member_id)}
