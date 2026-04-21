from __future__ import annotations

from fastapi import APIRouter

from backend.models.schemas import SaveRunConfigRequest, SimulationStatus, SpeedRequest, StartRequest
from backend.services.simulation_service import simulation_service

router = APIRouter()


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
    return simulation_service.reset()


@router.post("/speed")
async def set_speed(payload: SpeedRequest):
    return simulation_service.set_speed(payload.speed)
