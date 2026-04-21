from __future__ import annotations

from fastapi import APIRouter

from backend.services.analysis_service import AnalysisService
from backend.services.simulation_service import simulation_service

router = APIRouter()
analysis_service = AnalysisService(simulation_service.output_dir)


@router.get("/compare")
async def get_compare():
    return analysis_service.generate_comparison()


@router.get("/agents/{agent_id}/timeline")
async def get_agent_timeline(agent_id: str):
    return analysis_service.get_agent_timeline(agent_id)
