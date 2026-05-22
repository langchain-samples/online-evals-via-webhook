# online-evals-via-webhook

Run online evals **outside** of LangSmith via a webhook and attach the
scores back to traces — all API-controlled, no UI clicks.

```
@traceable app ──▶ LangSmith ──(automation rule)──▶ /webhook
                       ▲                                │
                       └────────── create_feedback ─────┘
```

Two files do the work:

- `server.py` — FastAPI webhook; runs a heuristic and calls `create_feedback`
- `demo.py` — creates the tracing project, registers the rule via `POST /api/v1/runs/rules`, emits sample traces

## Prerequisites

- Python 3.10+
- A LangSmith account (free tier is fine)
- [ngrok](https://ngrok.com/download) for exposing your local server to LangSmith

## Setup

```bash
git clone <this repo>
cd webhook-eval-poc

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**Install ngrok** (one time):

```bash
brew install ngrok                          # macOS; or download from ngrok.com
ngrok config add-authtoken <your-token>     # token from dashboard.ngrok.com
```

**Configure environment**:

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | What to set |
| --- | --- |
| `LANGSMITH_API_KEY` | Get one at https://smith.langchain.com → Settings → API Keys |
| `LANGSMITH_PROJECT` | Any name — `demo.py` will create it. Default `webhook-eval-poc` is fine. |
| `LANGSMITH_TRACING` | Leave as `true` |
| `WEBHOOK_URL` | **Leave blank for now** — you'll fill this in after starting ngrok (step 3 below) |
| `WEBHOOK_SECRET` | Any random string; the server checks `?secret=<value>` on incoming webhooks |

## Run

Open three terminals.

**1. Webhook server**

```bash
uvicorn server:app --port 8000
```

**2. Public tunnel**

```bash
ngrok http 8000
```

ngrok prints something like:

```
Forwarding  https://abc-123.ngrok-free.app -> http://localhost:8000
```

Copy that `https://...` URL and put it in `.env` (note the `/webhook` suffix):

```
WEBHOOK_URL=https://abc-123.ngrok-free.app/webhook
```

**3. Run the demo**

```bash
python demo.py
```

You should see:

```
rule 7e8a... registered
Q: What's 2+2?
A: You asked: "What's 2+2?". The answer is 42.
Q: Tell me about the weather
A: I don't know.
...
```

Within ~30 seconds, the uvicorn terminal will start printing:

```
scored 9f3c1b...: 1.0
scored 4d2e7a...: 0.0
```

Open your LangSmith project. Each new trace has a `heuristic_quality`
feedback score attached — that's the eval result, written back through
the API.

## Swap for real use

- Replace the one-line heuristic in `server.py` with your actual evaluator
  (LLM-as-judge, classifier, deterministic check, etc.).
- Add `"filter": "<langsmith filter expr>"` to the rule body in `demo.py`
  to scope by run type, tag, sampling rate, etc.
- The webhook auth is a shared `?secret=` — fine for a POC; swap for
  signed headers or mTLS for anything serious.

## API endpoints used

- [`POST /api/v1/runs/rules`](https://api.smith.langchain.com/docs#/run/create_rule_api_v1_runs_rules_post) — registers the webhook automation
- [`POST /api/v1/feedback`](https://api.smith.langchain.com/docs#/feedback/create_feedback_api_v1_feedback_post) — attaches the eval score (called via the `langsmith` SDK's `client.create_feedback()`)
