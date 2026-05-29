# Auto Bidding Bot — LinkedIn & X

Automated system that detects posts seeking freelancers/developers on LinkedIn and X, generates a personalized AI bid, and posts it as a comment/reply.

## Architecture

```
┌──────────┐   cron    ┌─────────────────┐   exec    ┌──────────────────┐
│   n8n    ├──────────▶│  Orchestrator   ├──────────▶│  Playwright Bot  │
│ workflow │           │  (dedup + AI)   │           │ (LinkedIn / X)   │
└──────────┘           └─────────────────┘           └──────────────────┘
                              │   ▲                          │
                              ▼   │                          ▼
                        ┌──────────────┐              persistent
                        │ SQLite (dedup)│              browser session
                        └──────────────┘              (cookies reused)
```

- **n8n**: schedules runs (business hours only), calls AI, triggers Python.
- **Python + Playwright**: drives a real browser with persistent context so login cookies survive restarts.
- **Groq** (primary) / **OpenRouter** (fallback): generates 3–4 sentence personalized bids.
- **SQLite**: deduplicates by `(post_id, platform)`.

## Layout

```
bot/
├── README.md
├── requirements.txt
├── .env.example
├── python/
│   ├── config.py           # limits, keywords, hours
│   ├── db.py               # SQLite dedup
│   ├── ai.py               # Groq + OpenRouter
│   ├── linkedin_bot.py     # Playwright LinkedIn flow
│   ├── x_bot.py            # Playwright X flow
│   ├── login.py            # one-time manual login helper
│   └── run.py              # CLI entrypoint (called by n8n)
├── n8n/
│   └── workflow.json       # importable n8n workflow
└── db/
    └── schema.sql
```

## Setup

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium

cp .env.example .env   # fill in GROQ_API_KEY, OPENROUTER_API_KEY

# One-time: open a browser, log into LinkedIn & X manually, close window.
# Cookies are stored under ./browser_data/{linkedin,x} and reused.
python python/login.py linkedin
python python/login.py x

# Initialize SQLite
sqlite3 db/bids.db < db/schema.sql
```

## Running

Manually:
```bash
python python/run.py --platform linkedin
python python/run.py --platform x
```

Via n8n: import `n8n/workflow.json`. It runs every 2h on weekdays 09:00–18:00, calls the orchestrator via Execute Command (or HTTP if you wrap `run.py` in FastAPI).

## Daily limits (hardcoded in `config.py`)

| Platform | Max comments/day | Delay between actions |
|----------|------------------|------------------------|
| LinkedIn | 12               | 45–120 s random        |
| X        | 8                | 60–180 s random        |

Business hours only (Mon–Fri, 09:00–18:00 local). Outside this window, `run.py` exits early.

## Anti-detection notes

- Persistent browser context (real cookies, no fresh fingerprint).
- Random human-like delays + mouse jitter + typing per character.
- Hard daily caps enforced in SQLite before any UI action.
- Never post during off-hours / weekends.
- Use an aged X account; new accounts are flagged immediately.

**Ban risk is real.** LinkedIn and X both use behavioral detection. Use a dedicated account you can afford to lose.
