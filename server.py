"""Webhook receiver: scores each incoming LangSmith run and writes feedback back.

Run: uvicorn server:app --port 8000
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from langsmith import Client

load_dotenv()

app = FastAPI()
ls = Client()
SECRET = os.environ.get("WEBHOOK_SECRET", "")


@app.post("/webhook")
async def webhook(request: Request) -> dict:
    if SECRET and request.query_params.get("secret") != SECRET:
        raise HTTPException(status_code=401, detail="invalid secret")
    payload = await request.json()
    for run in payload.get("runs", []):
        out = str(run.get("outputs") or "")
        score = 1.0 if len(out) > 20 and "don't know" not in out.lower() else 0.0
        ls.create_feedback(run_id=run["id"], key="heuristic_quality", score=score)
        print(f"scored {run['id']}: {score}")
    return {"ok": True}
