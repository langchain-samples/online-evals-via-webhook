"""One-shot demo: emit a trace, register the webhook rule via API, emit more traces.

Run once after the server + ngrok are up:
    python demo.py
"""

import os

import httpx
from dotenv import load_dotenv
from langsmith import Client, traceable

load_dotenv()


@traceable
def answer(q: str) -> str:
    if "weather" in q.lower():
        return "I don't know."
    return f"You asked: {q!r}. The answer is 42."


def register_rule() -> str:
    client = Client()
    name = os.environ["LANGSMITH_PROJECT"]
    if not client.has_project(project_name=name):
        client.create_project(project_name=name)
    project = client.read_project(project_name=name)
    url = os.environ["WEBHOOK_URL"]
    if secret := os.environ.get("WEBHOOK_SECRET"):
        url = f"{url}{'&' if '?' in url else '?'}secret={secret}"
    endpoint = os.environ.get("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
    r = httpx.post(
        f"{endpoint}/api/v1/runs/rules",
        headers={"x-api-key": os.environ["LANGSMITH_API_KEY"]},
        json={
            "display_name": "heuristic-eval-webhook",
            "session_id": str(project.id),
            "sampling_rate": 1.0,
            "webhooks": [{"url": url}],
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["id"]


if __name__ == "__main__":
    print(f"rule {register_rule()} registered")
    for q in ["What's 2+2?", "Tell me about the weather", "hi"]:
        print(f"Q: {q}\nA: {answer(q)}\n")
