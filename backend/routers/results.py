from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.services.analysis_service import AnalysisService
from backend.services.simulation_service import simulation_service

router = APIRouter()
analysis_service = AnalysisService(simulation_service.output_dir)


@router.get("/compare")
async def get_compare():
    return analysis_service.generate_comparison()


@router.get("/compare/sankey")
async def get_compare_sankey():
    return analysis_service.get_sankey_data()


@router.get("/agents/{agent_id}/timeline")
async def get_agent_timeline(agent_id: str):
    return analysis_service.get_agent_timeline(agent_id)


@router.get("/replay/{timeline}/days")
async def get_replay_days(timeline: str):
    key = str(timeline).upper()
    if key not in {"A", "B"}:
        raise HTTPException(status_code=400, detail="timeline must be A or B")
    days = simulation_service.list_replay_days(key)
    return {"timeline": key, "days": days}


@router.get("/replay/{timeline}/day/{day}")
async def get_replay_day(timeline: str, day: int):
    key = str(timeline).upper()
    if key not in {"A", "B"}:
        raise HTTPException(status_code=400, detail="timeline must be A or B")
    payload = simulation_service.get_replay_day(key, day)
    if payload is None:
        raise HTTPException(status_code=404, detail=f"replay day not found: timeline={key}, day={day}")
    return payload
