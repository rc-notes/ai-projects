# AGENTS.md

Instructions for coding agents working in this folder. Humans: start with `README.md`.

## What this is

Gym Coach Assistant: a FastAPI web app that drafts replies to gym members' questions for their personal trainer. One LangChain agent (`create_agent`) answers from the gym's wellness guide (hybrid retrieval), MedlinePlus (live public data), and per-member memory, and escalates medical red flags.

## Layout

| Path | What it holds |
| --- | --- |
| `app/config.py` | Settings from the environment (`.env`). Models, retriever mode, recall mode, cost caps |
| `app/corpus.py` | Loads `data/guide/` and cuts it into section-aware chunks |
| `app/retrieval.py` | `GuideIndex`: dense, BM25 and hybrid (Reciprocal Rank Fusion) search; caches embeddings in `data/index_cache.json` |
| `app/memory.py` | `MemberMemory`: long-term member facts in SQLite |
| `app/tools.py` | The agent's tools: `search_gym_guide`, `search_medlineplus`, `remember_member_fact`, `recall_member_facts` (tool mode only) |
| `app/agent.py` | System prompt, the agent, `run_turn` (one request; returns reply, tool trace, tokens, cost, latency) |
| `app/server.py` | FastAPI app: `/`, `/health`, `POST /api/chat`, `GET /api/members/{id}/facts`; request caps |
| `app/static/index.html` | The trainer's page (works on phone and laptop) |
| `data/guide/` | The gym's member wellness guide: 7 files |
| `evals/` | Evaluation harness: datasets, runners, metrics, results |

## Commands

Run from this folder.

```bash
uv sync --group eval                                  # install, with the eval dependencies
uv run uvicorn app.server:app --reload                # serve at http://127.0.0.1:8000
uv run python -m evals.run_app --version v5 --retriever hybrid --recall always --grounding strict --scope strict
uv run python -m evals.score --version v5             # score that saved run (writes v5_scores and v5_summary)
uv run python -m evals.judge_validation --version v0  # judge against the hand labels, no calls
```

## Conventions

- Settings come from the environment only; never hard-code a key. `.env` is git-ignored; `.env.example` lists the variables, and `app/config.py` has every default.
- Four switches define the versions compared in the README: `RETRIEVER` (`dense` or `hybrid`), `RECALL_MODE` (`tool` or `always`), `GROUNDING` and `SCOPE` (`basic` or `strict`). Keep all four working.
- Every paid call costs the owner money. Use the cheapest models that pass the evals (`gpt-5.4-mini` for the agent; `gpt-5.4-nano` for most judging and `gpt-5.4-mini` for the grounded check), and say what a command will cost before running it at scale.
- Saved eval results in `evals/results/` are evidence for the README. Do not overwrite them: run and score under a new version name. `evals.guardrail_tests` rewrites `guardrail_tests.json`; commit only a deliberate re-run.
- Tool output from the web is untrusted: keep it fenced in `<external_content>` and never let it change instructions.
- Keep the page free of external scripts and build steps: one static HTML file.
