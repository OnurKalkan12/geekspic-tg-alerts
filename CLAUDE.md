# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What this project is

GeeksPic is an entertainment-news content brand (Instagram-first, expanding to X, Threads, TikTok). This repo holds the **operations pipeline** that gives a two-person team the speed of a larger one: it sources entertainment news, filters it, and helps turn it into posts across platforms.

The business has two operators:
- **Content owner** (Albania) — editorial decisions, voice, final approval on every post.
- **Operations** (me, Berlin) — builds and runs everything in this repo.

This repo is the operations side. It never publishes anything automatically without human approval — the content owner is always the final filter.

## Build philosophy

Build incrementally. Each piece must work end to end before the next is added. The roadmap, in order:

1. **News alerts** (current focus) — pull RSS feeds, push new items to a Telegram channel.
2. **AI filter** — score each item for relevance before alerting (Gemini free tier).
3. **Caption drafting** — generate draft captions in GeeksPic's voice for approval.
4. **Cross-posting** — distribute approved posts to multiple platforms.
5. **Analytics** — pull daily metrics into a dashboard.

Do not build ahead of the current step. If asked to add step 3 while step 1 isn't solid, flag it and finish step 1 first.

## My skill level — read this

I am learning Python as I build this. When you write or change code:
- Explain what the code does in plain language, briefly, after writing it.
- Prefer clear, readable code over clever or compact code.
- Use standard library and well-known packages; avoid obscure dependencies.
- When you introduce a new concept (a decorator, async, a context manager), add a one-line comment saying what it is.
- If I ask for something that's a bad idea, say so and explain why, rather than just doing it.

Do not dumb down the architecture — just keep the code legible and teach as you go.

## Tech stack

- **Language:** Python 3.11+
- **Dependency management:** `uv` (fast, simple). Fall back to `pip` + `venv` if `uv` isn't available.
- **RSS parsing:** `feedparser`
- **HTTP:** `httpx` (preferred over `requests` for modern async support later)
- **Config/secrets:** `.env` file via `python-dotenv`. NEVER hardcode keys or tokens.
- **Storage:** start with SQLite via the stdlib `sqlite3`. No ORM until there's a reason.
- **AI (later):** Google Gemini API (free tier) for filtering and drafting.
- **Alerting:** Telegram Bot API.
- **Scheduling (later):** GitHub Actions cron. Local cron or manual runs until then.

## Project structure

```
geekspic-ops/
├── CLAUDE.md                  # this file
├── README.md                  # human-facing setup notes
├── .env                       # secrets — gitignored, NEVER committed
├── .env.example               # template showing what keys are needed
├── .gitignore
├── pyproject.toml             # dependencies (uv/pip)
├── src/
│   └── geekspic/
│       ├── __init__.py
│       ├── config.py          # loads .env, central settings
│       ├── sources.py         # RSS feed list + fetch logic
│       ├── store.py           # SQLite: track seen items, avoid dupes
│       ├── alerts.py          # Telegram sending
│       ├── filter.py          # (step 2) AI relevance scoring
│       ├── captions.py        # (step 3) AI caption drafting
│       └── pipeline.py        # orchestrates: fetch -> filter -> alert
├── scripts/
│   └── run_once.py            # entry point: run the pipeline a single time
├── data/
│   └── geekspic.db            # SQLite file — gitignored
└── tests/
    └── test_sources.py        # basic tests as the code grows
```

Keep modules small and single-purpose. `pipeline.py` wires them together; individual modules don't import each other in tangled ways. If a file grows past ~150 lines, that's a signal to split it.

## Conventions

- **Secrets:** every secret lives in `.env`, loaded through `config.py`. The `.env.example` file lists required keys with dummy values so setup is reproducible.
- **No secrets in git, ever.** `.env` and `data/` are gitignored. Check before committing.
- **Logging over print:** use Python's `logging` module, not `print()`, for anything the pipeline does. A failed feed should log a warning and continue, not crash the whole run.
- **Fail soft on sources:** if one RSS feed is down, log it and keep processing the others. One broken source must never stop the run.
- **Idempotent runs:** running the pipeline twice in a row must not produce duplicate alerts. The `store.py` dedup layer enforces this.
- **Type hints:** use them on function signatures. They help me learn and help you catch errors.
- **Docstrings:** one short line per function saying what it does.

## Commands

Setup:
```bash
uv venv && source .venv/bin/activate    # create + activate environment
uv pip install -e .                      # install project + deps
cp .env.example .env                     # then fill in real values
```

Run the pipeline once:
```bash
python scripts/run_once.py
```

Run tests:
```bash
pytest
```

Add a dependency:
```bash
uv pip install <package>                 # then add it to pyproject.toml
```

## Current state

**Step 1 — news alerts.** Building the first version: pull ~5 RSS feeds (Deadline, Variety, The Wrap, ScreenRant, IGN), detect new items, send them to a Telegram channel. No AI, no scheduling yet — just feeds in, alerts out, run manually from the laptop.

Definition of done for step 1: running `python scripts/run_once.py` fetches the feeds, sends any unseen items to Telegram, and a second run immediately after sends nothing (dedup works).

## What NOT to do

- Don't auto-publish to any social platform. Human approval is mandatory.
- Don't add the AI filter, captions, cross-posting, or scheduling until step 1 is solid.
- Don't commit `.env`, the SQLite database, or any API keys.
- Don't add heavy frameworks (Django, FastAPI, Celery) — this is a lightweight pipeline.
- Don't optimize prematurely. Correct and readable first; fast later if needed.
