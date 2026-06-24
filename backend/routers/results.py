from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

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


@router.get("/causal-chains")
async def get_causal_chains(top_n: int = 3):
    return analysis_service.get_causal_chains(top_n=top_n)


@router.get("/export/markdown")
async def export_markdown():
    content = analysis_service.export_report(format="markdown")
    return Response(
        content=content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=had-we-known-report.md"},
    )


@router.get("/export/json")
async def export_json():
    data = analysis_service.export_report(format="json")
    return data


@router.get("/group-stats")
async def get_group_stats():
    return analysis_service.get_group_comparison()


@router.get("/key-events")
async def get_key_events(top_n: int = 20):
    return analysis_service.get_key_events(top_n=top_n)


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
