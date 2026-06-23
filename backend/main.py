from __future__ import annotations

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import agents, results, scenarios, simulation
from backend.ws.manager import manager

app = FastAPI(title="Had We Known API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://0.0.0.0:5173"],
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::\])(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(simulation.router, prefix="/simulation", tags=["simulation"])
app.include_router(agents.router, prefix="/agents", tags=["agents"])
app.include_router(results.router, prefix="/results", tags=["results"])
app.include_router(scenarios.router, prefix="/scenarios", tags=["scenarios"])


@app.get("/")
async def health():
    return {"ok": True, "service": "had-we-known-backend"}


@app.get("/ws/simulation")
async def websocket_hint():
    return {
        "ok": False,
        "message": "This endpoint is WebSocket-only. Use ws://localhost:8000/ws/simulation.",
        "hint": "If uvicorn logs 'No supported WebSocket library detected', run: pip install 'uvicorn[standard]'",
    }


@app.websocket("/ws/simulation")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except Exception:
        manager.disconnect(websocket)
