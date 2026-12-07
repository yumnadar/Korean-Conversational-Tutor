"""
Web server for the Korean Conversation Tutor.

    pip install fastapi uvicorn ollama openai anthropic
    python web_ui.py            ->  http://127.0.0.1:8000

Flow per student message:
    POST /api/message   -> returns the character's reply as soon as it's ready
    GET  /api/feedback  -> returns the coach's feedback for that turn (waits if needed)
so the student never waits for the feedback before seeing the reply.
"""
from __future__ import annotations
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import llm
from registers import REGISTERS
from scenarios import get_scenario, list_scenarios
from tutor import Scene, build_custom_scenario

HERE = Path(__file__).resolve().parent
SESSION_TTL = 2 * 60 * 60  # drop scenes idle for 2 hours
SESSIONS: dict[str, dict] = {}
CUSTOM: dict[str, tuple[str, dict]] = {}  # custom scenarios built this run

app = FastAPI(title="Korean Conversation Tutor")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.get("/")
def index():
    return FileResponse(HERE / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"provider": llm.PROVIDER, "reply_model": llm.REPLY_MODEL,
            "feedback_model": llm.FEEDBACK_MODEL, "sessions": len(SESSIONS)}


@app.get("/api/registers")
def registers():
    return [{"key": k, "label": r["label"], "short": r["short"], "hint": r["menu_hint"]}
            for k, r in REGISTERS.items()]


@app.get("/api/scenarios")
def scenarios(register: str):
    if register not in REGISTERS:
        raise HTTPException(400, f"Unknown register: {register}")
    return {"scenarios": list_scenarios(register)}


class CustomRequest(BaseModel):
    register: str
    description: str = Field(min_length=3, max_length=300)


@app.post("/api/scenarios/custom")
def custom_scenario(req: CustomRequest):
    if req.register not in REGISTERS:
        raise HTTPException(400, f"Unknown register: {req.register}")
    try:
        s = build_custom_scenario(req.register, req.description)
    except Exception as e:
        raise HTTPException(502, f"Couldn't build that scene: {e}")
    CUSTOM[s["id"]] = (req.register, s)
    return {"scenario": s}


class StartRequest(BaseModel):
    register: str
    scenario_id: str


@app.post("/api/start")
def start(req: StartRequest):
    _evict_idle()
    found = CUSTOM.get(req.scenario_id) or get_scenario(req.scenario_id)
    if not found:
        raise HTTPException(404, "Scene not found. Pick it again from the list.")
    _, scenario = found
    if req.register not in REGISTERS:
        raise HTTPException(400, f"Unknown register: {req.register}")
    scene = Scene(req.register, scenario)
    opening = scene.open()
    sid = uuid.uuid4().hex
    SESSIONS[sid] = {"scene": scene, "seen": time.time()}
    return {"session_id": sid, "opening": opening, "scenario": scene.scenario,
            "register": REGISTERS[req.register]["short"]}


class MessageRequest(BaseModel):
    session_id: str
    text: str = Field(min_length=1, max_length=500)


@app.post("/api/message")
def message(req: MessageRequest):
    scene = _scene(req.session_id)
    text = req.text.strip()
    if not text:
        raise HTTPException(400, "Type a message first.")
    reply, _ = scene.turn(text)
    return {"reply": reply, "turn": len(scene.turns) - 1}


@app.get("/api/feedback")
def feedback(session_id: str, turn: int):
    scene = _scene(session_id)
    if not 0 <= turn < len(scene.turns):
        raise HTTPException(404, "No such turn.")
    try:
        fb = scene.turns[turn].result(timeout=llm.TIMEOUT * 2)
    except Exception as e:
        fb = {"error": str(e)}
    return {"feedback": fb, "goals_done": sorted(scene.progress.goals_done),
            "complete": scene.complete}


@app.get("/api/summary")
def summary(session_id: str):
    return _scene(session_id).progress.report()


def _scene(sid: str) -> Scene:
    s = SESSIONS.get(sid)
    if s is None:
        raise HTTPException(404, "This scene has expired. Start a new one.")
    s["seen"] = time.time()
    return s["scene"]


def _evict_idle():
    cutoff = time.time() - SESSION_TTL
    for sid in [k for k, v in SESSIONS.items() if v["seen"] < cutoff]:
        SESSIONS.pop(sid, None)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")))
