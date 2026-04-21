from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class AgentState(BaseModel):
    id: str
    name: str
    archetype: str
    score: float
    mood: float
    study_hours: float
    exam_score: Optional[float] = None
    score_delta: Optional[float] = None
    anxiety_level: Optional[float] = None
    sleep_hours: Optional[float] = None
    entertainment_activity: Optional[str] = None
    day: int
    last_decision: Optional[str] = None
    future_memory: Optional[str] = None


class DayUpdate(BaseModel):
    day: int
    timeline: str
    agents: list[AgentState]
    event: Optional[str] = None


class SimulationStatus(BaseModel):
    status: str
    timeline: str
    current_day: int
    total_days: int
    total_agents: int


class CompareResult(BaseModel):
    agent_id: str
    name: str
    score_a: float
    score_b: float
    score_delta: float
    university_a: str
    university_b: str
    tier_changed: bool
    is_paradox: bool
    regret: str
    key_change: str


class StartRequest(BaseModel):
    start_day: int = 0
    end_day: int = 10
    rewind_day: int = 0
    start_date: Optional[str] = None
    request_interval_seconds: Optional[float] = None
    rng_seed: Optional[int] = None


class SpeedRequest(BaseModel):
    speed: str = "normal"


class SaveRunConfigRequest(BaseModel):
    start_date: Optional[str] = None
    start_day: Optional[int] = None
    end_day: Optional[int] = None
    rewind_day: Optional[int] = None
    request_interval_seconds: Optional[float] = None
    rng_seed: Optional[int] = None
