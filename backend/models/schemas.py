from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class TeacherInteraction(BaseModel):
    id: str
    day: int
    timeline: str
    source: str
    scope: str
    teacher_role: str
    target_agent_ids: list[str] = []
    message: str
    intent: Optional[str] = None
    tone: Optional[str] = None
    student_interpretation: Optional[str] = None
    state_effect_summary: Optional[str] = None
    visibility: list[str] = []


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
    subject_scores: Optional[dict] = None
    weak_subjects: Optional[list[str]] = None
    cheating_result: Optional[dict] = None
    emotional_valence: Optional[float] = None
    exam_difficulty: Optional[str] = None
    day: int
    last_decision: Optional[str] = None
    future_memory: Optional[str] = None
    motivation: Optional[float] = None
    confidence: Optional[float] = None
    stress_response: Optional[str] = None
    teacher_trust: Optional[float] = None
    strategy_clarity: Optional[float] = None
    fatigue: Optional[float] = None
    discipline_risk: Optional[float] = None
    support_need: Optional[float] = None
    recent_teacher_interactions: Optional[list[TeacherInteraction]] = None


class DayUpdate(BaseModel):
    day: int
    timeline: str
    agents: list[AgentState]
    event: Optional[str] = None
    events: Optional[list[str]] = None  # 当天所有环境事件
    day_summary: Optional[dict] = None


class DaySummary(BaseModel):
    day: int
    timeline: str
    avg_score: float = 0.0
    avg_mood: float = 0.0
    avg_anxiety: float = 0.0
    avg_sleep_hours: float = 0.0
    avg_study_hours: float = 0.0
    score_spread: float = 0.0
    min_score: float = 0.0
    max_score: float = 0.0
    anomaly_count: int = 0
    events: list[str] = []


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


class LLMConfigRequest(BaseModel):
    request_type: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    timeout_seconds: Optional[int] = None
    max_concurrency: Optional[int] = None
    max_retries: Optional[int] = None
    retry_base_seconds: Optional[float] = None
    retry_max_seconds: Optional[float] = None
    enable_response_cache: Optional[bool] = None
    cache_max_entries: Optional[int] = None
    cache_semantic_key: Optional[bool] = None
    enable_batch_requests: Optional[bool] = None
    batch_size: Optional[int] = None
    batch_format: Optional[str] = None  # separator 或 json
    # 防阻塞配置
    circuit_failure_threshold: Optional[int] = None
    circuit_recovery_timeout: Optional[float] = None
    rate_limit_max_tokens: Optional[int] = None
    rate_limit_refill_rate: Optional[float] = None
    request_timeout_soft: Optional[float] = None
    enable_concurrency_limit: Optional[bool] = None
    max_concurrent_requests: Optional[int] = None


class SaveRunConfigRequest(BaseModel):
    start_date: Optional[str] = None
    start_day: Optional[int] = None
    end_day: Optional[int] = None
    rewind_day: Optional[int] = None
    request_interval_seconds: Optional[float] = None
    rng_seed: Optional[int] = None
    llm_request: Optional[LLMConfigRequest] = None


class CausalChainResult(BaseModel):
    agent_id: str
    agent_name: str
    turning_point_day: int
    trigger_event: str
    decision_change: str
    state_before: dict[str, float]
    state_after: dict[str, float]
    outcome_delta: float
    confidence: float
    narrative: str
    is_paradox: bool = False


class CausalChainResponse(BaseModel):
    summary: dict
    chains: list[CausalChainResult]
    methodology: str


class GroupStatsResult(BaseModel):
    tier: str
    count: int
    avg_score: float
    avg_mood: float
    avg_anxiety: float
    avg_sleep: float
    avg_study: float


class GroupComparisonResponse(BaseModel):
    groups: list[dict]
    tier_a: list[GroupStatsResult]
    tier_b: list[GroupStatsResult]


class KeyEventResult(BaseModel):
    agent_id: str
    agent_name: str
    day: int
    event_type: str
    severity: float
    description: str
    metric_before: float
    metric_after: float


class KeyEventsResponse(BaseModel):
    events: list[KeyEventResult]
    total_count: int
    event_type_counts: dict[str, int]
