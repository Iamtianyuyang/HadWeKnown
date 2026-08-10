from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.models.schemas import DaySummary, SaveRunConfigRequest, SimulationStatus, SpeedRequest, StartRequest
from backend.services.simulation_service import simulation_service

router = APIRouter()


class CreateSessionRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = ""


class SaveToSessionRequest(BaseModel):
    session_id: Optional[str] = None
    name: Optional[str] = None


@router.post("/start")
async def start_simulation(payload: StartRequest):
    return simulation_service.launch_timeline_a(
        start_day=payload.start_day,
        end_day=payload.end_day,
        rewind_day=payload.rewind_day,
        start_date=payload.start_date,
        request_interval_seconds=payload.request_interval_seconds,
        rng_seed=payload.rng_seed,
    )


@router.post("/rollback")
async def rollback():
    return simulation_service.launch_timeline_b()


@router.post("/snapshot")
async def save_snapshot(tag: str = "manual"):
    return await simulation_service.save_manual_snapshot(tag)


@router.get("/status", response_model=SimulationStatus)
async def get_status():
    return simulation_service.sim_state


@router.get("/logs")
async def get_logs(since: int = 0, limit: int = 200, include_debug: bool = False):
    return simulation_service.get_logs(since=since, limit=limit, include_debug=include_debug)


@router.get("/llm-stats")
async def get_llm_stats():
    """获取 LLM 详细统计信息"""
    return simulation_service.get_llm_stats()


@router.get("/day-summary", response_model=DaySummary)
async def get_day_summary():
    update = simulation_service.latest_day_update or simulation_service.in_progress_day_update
    if update is None:
        return DaySummary(day=0, timeline=str(simulation_service.sim_state.get("timeline", "A")))
    if update.get("day_summary"):
        return update["day_summary"]
    return simulation_service.compute_day_summary(
        update.get("agents", []),
        timeline=update.get("timeline"),
        day=update.get("day"),
    )


@router.get("/heatmap-data")
async def get_heatmap_data(
    metric: str = "mood",
    timeline: str = "A",
    start_day: int = 0,
    end_day: Optional[int] = None,
):
    key = str(timeline).upper()
    if key not in {"A", "B"}:
        raise HTTPException(status_code=400, detail="timeline must be A or B")
    return simulation_service.get_heatmap_data(metric=metric, timeline=key, start_day=start_day, end_day=end_day)


@router.get("/events")
async def get_events():
    return {"events": simulation_service.list_events()}


@router.get("/config")
async def get_config():
    return simulation_service.get_public_config()


@router.post("/config")
async def save_config(payload: SaveRunConfigRequest):
    return simulation_service.save_run_config(payload.model_dump(exclude_none=True))


@router.post("/pause")
async def pause():
    return simulation_service.pause()


@router.post("/resume")
async def resume():
    return simulation_service.resume()


@router.post("/stop")
async def stop():
    return simulation_service.stop()


@router.post("/reset")
async def reset():
    return await simulation_service.reset()


@router.post("/speed")
async def set_speed(payload: SpeedRequest):
    return simulation_service.set_speed(payload.speed)


@router.post("/step-once")
async def step_once():
    """暂停状态下单步推进一天（暂停时可用）。"""
    return simulation_service.step_once()


# === 回放会话管理 API ===

@router.get("/sessions")
async def list_sessions():
    """列出所有回放会话。"""
    sessions = simulation_service.list_sessions()
    return {"sessions": sessions}


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """获取单个会话详情。"""
    session = simulation_service.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session not found")
    return session


@router.post("/sessions")
async def create_session(payload: CreateSessionRequest):
    """创建新的回放会话。"""
    session = simulation_service.create_session(name=payload.name, description=payload.description or "")
    return session


@router.post("/sessions/save-current")
async def save_current_to_session(payload: SaveToSessionRequest):
    """将当前运行的数据保存到会话。"""
    session = simulation_service.save_current_to_session(
        session_id=payload.session_id,
        name=payload.name,
    )
    return session


@router.post("/sessions/{session_id}/load")
async def load_session(session_id: str):
    """加载回放会话（重建内存数据 + 运行环境）。"""
    success = await simulation_service.load_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="session not found")
    return {"message": "session loaded", "session_id": session_id}


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """删除回放会话。"""
    success = simulation_service.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="session not found")
    return {"message": "session deleted", "session_id": session_id}


@router.get("/sessions/{session_id}/replay/{timeline}/days")
async def get_session_replay_days(session_id: str, timeline: str):
    """获取会话中某个时间线的可用回放天数。"""
    key = timeline.upper()
    if key not in {"A", "B"}:
        raise HTTPException(status_code=400, detail="timeline must be A or B")
    days = simulation_service.list_session_replay_days(session_id, key)
    return {"session_id": session_id, "timeline": key, "days": days}


@router.get("/sessions/{session_id}/replay/{timeline}/day/{day}")
async def get_session_replay_day(session_id: str, timeline: str, day: int):
    """从会话中获取某一天的回放数据。"""
    key = timeline.upper()
    if key not in {"A", "B"}:
        raise HTTPException(status_code=400, detail="timeline must be A or B")
    payload = simulation_service.get_session_replay_day(session_id, key, day)
    if payload is None:
        raise HTTPException(status_code=404, detail=f"replay day not found: session={session_id}, timeline={key}, day={day}")
    return payload


@router.get("/teacher-interactions")
async def get_teacher_interactions(timeline: Optional[str] = None):
    return {"events": simulation_service.list_teacher_interactions(timeline)}


@router.post("/teacher-interactions")
async def create_teacher_interaction(payload: dict):
    return {"event": simulation_service.create_teacher_interaction(payload)}
