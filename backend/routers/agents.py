from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from backend.services.simulation_service import simulation_service

router = APIRouter()


@router.get("/")
async def list_agents(fields: Optional[str] = Query(None), timeline: str = Query("current")):
    """列出学生状态；timeline: current(进行中/最新) / A / B（从 replay 恢复）。"""
    return simulation_service._filter_fields(simulation_service.list_agent_states(timeline), fields)


@router.get("/roster")
async def list_agent_roster(fields: Optional[str] = Query(None)):
    return simulation_service._filter_fields(simulation_service.list_agent_roster(), fields)


@router.get("/relationships")
async def get_relationships():
    """获取所有学生的关系数据"""
    return simulation_service.get_relationships()


@router.get("/{agent_id}")
async def get_agent(agent_id: str, timeline: str = Query("current")):
    agent = simulation_service.get_agent(agent_id, timeline)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Agent not found (timeline={timeline})")
    return agent


@router.get("/{agent_id}/history")
async def get_agent_history(
    agent_id: str,
    timeline: str = Query("current"),
    metrics: Optional[str] = Query(None),
    limit: Optional[int] = Query(None),
):
    if timeline == "current":
        key = str(simulation_service.sim_state.get("timeline", "A")).upper()
    else:
        key = str(timeline).upper()
    if key not in {"A", "B"}:
        raise HTTPException(status_code=400, detail="timeline must be A, B, or current")
    return simulation_service.get_agent_history_rows(agent_id, key, metrics=metrics, limit=limit)
