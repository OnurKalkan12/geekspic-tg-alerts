# GeeksPic Ops

Operations pipeline for the GeeksPic entertainment-news brand. It sources
entertainment news, filters it, and helps turn it into posts. Nothing is ever
published automatically — a human always approves.

This repo is built in steps. **Current step: news alerts** — pull RSS feeds and
push new items to a Telegram channel.

## What it does (step 1)

1. Fetches ~5 entertainment-news RSS feeds (Deadline, Variety, The Wrap,
   ScreenRant, IGN).
2. Detects items it hasn't seen before (SQLite dedup).
3. Sends each new item to a Telegram channel.

Running it twice in a row sends nothing the second time — dedup makes runs safe
to repeat.

## Setup

You need Python 3.11+ and [`uv`](https://github.com/astral-sh/uv) (or fall back
to `pip` + `venv`).

```bash
# 1. Create and activate a virtual environment
uv venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1

# 2. Install the project and its dependencies
uv pip install -e .

# 3. Create your .env from the template and fill in real values
cp .env.example .env
```

### Telegram setup

1. Message [@BotFather](https://t.me/BotFather) and create a bot to get a
   **bot token**. Put it in `.env` as `TELEGRAM_BOT_TOKEN`.
2. Create a channel, add your bot as an **admin**, and set `TELEGRAM_CHAT_ID`
   in `.env` to the channel's `@username` (or numeric id).

## Run it

```bash
python scripts/run_once.py
```

The first run sends any unseen items. A second run immediately after sends
nothing.

### Skip the backlog on a fresh database (catch-up mode)

On a brand-new database the feeds already contain ~50 older articles. To avoid
dumping all of them into the channel at once, seed the database first — this
marks everything currently in the feeds as "seen" **without sending anything**:

```bash
python scripts/run_once.py --seed
```

After that, normal runs only alert on articles published from then on.

### Rate limiting

Telegram allows roughly one message per second to a channel. The pipeline paces
itself (~1.2s between sends) and, if Telegram still asks us to slow down
(HTTP 429), it waits the requested time and retries automatically.

## Run the tests

```bash
uv pip install -e ".[dev]"
pytest
```

## Project layout

| Path | What it holds |
| --- | --- |
| `src/geekspic/config.py` | Loads `.env`, central settings |
| `src/geekspic/sources.py` | RSS feed list + fetch logic |
| `src/geekspic/store.py` | SQLite dedup (tracks seen items) |
| `src/geekspic/alerts.py` | Telegram sending |
| `src/geekspic/pipeline.py` | Wires it together: fetch → new → alert |
| `scripts/run_once.py` | Entry point: run the pipeline once |

## Notes

- Secrets live only in `.env` (gitignored). Never commit `.env` or `data/`.
- If one feed is down, it's logged and skipped — the run continues.
- Later steps (AI filter, caption drafting, cross-posting, analytics) are not
  built yet, by design.
