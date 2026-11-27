import os
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .store import Store
from .service import Engine

app = FastAPI(title="STR Search recommendations")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(","), allow_methods=["*"], allow_headers=["*"])
store = Store(os.environ.get("FEEDBACK_DB", str(Path(__file__).resolve().parent.parent / "feedback.db")))
engine = Engine(store)


def get_client(client_id: str):
    c = store.clients_by_id.get(client_id)
    if not c:
        raise HTTPException(404, f"Unknown client {client_id}")
    return c


@app.get("/clients")
def list_clients():
    return [{"id": c["id"], "name": c["name"], "summary": engine.summary(c), "main_focus": c["main_focus"]}
            for c in store.clients]


@app.get("/clients/{client_id}")
def client_detail(client_id: str):
    c = get_client(client_id)
    return {**c, "summary": engine.summary(c), "feedback": store.history(client_id), "calls": store.client_calls(client_id)}


@app.get("/clients/{client_id}/recommendations")
def recommendations(client_id: str):
    get_client(client_id)
    return engine.recommend(client_id)


class FeedbackIn(BaseModel):
    client_id: str
    deal_id: str
    reaction: Literal["up", "down"]
    comment: str = Field(default="", max_length=2000)


@app.post("/feedback")
def post_feedback(fb: FeedbackIn):
    get_client(fb.client_id)
    if fb.deal_id not in store.deals_by_id:
        raise HTTPException(404, f"Unknown deal {fb.deal_id}")
    saved = store.add_feedback(fb.client_id, fb.deal_id, fb.reaction, fb.comment.strip())
    return {"ok": True, "feedback": saved}


@app.get("/health")
def health():
    return {"status": "ok", "clients": len(store.clients), "deals": len(store.deals)}
