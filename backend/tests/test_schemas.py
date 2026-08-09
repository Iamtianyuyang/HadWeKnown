"""Pydantic 模型（backend/models/schemas.py）完整校验测试。"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.models.schemas import (
    AgentState,
    CausalChainResult,
    CausalChainResponse,
    CompareResult,
    DaySummary,
    DayUpdate,
    GroupComparisonResponse,
    GroupStatsResult,
    KeyEventResult,
    KeyEventsResponse,
    LLMConfigRequest,
    SaveRunConfigRequest,
    SimulationStatus,
    SpeedRequest,
    StartRequest,
    TeacherInteraction,
)


class TestTeacherInteraction:
    def test_full_model(self):
        ti = TeacherInteraction(
            id="ti_001",
            day=3,
            timeline="A",
            source="teacher",
            scope="individual",
            teacher_role="班主任",
            target_agent_ids=["agent_001"],
            message="最近状态如何？",
            intent="encourage",
            tone="warm",
            student_interpretation="老师关心我",
            state_effect_summary="motivation+0.08",
            visibility=["agent_001"],
        )
        assert ti.id == "ti_001"
        assert ti.day == 3
        assert ti.timeline == "A"
        assert ti.target_agent_ids == ["agent_001"]
        assert ti.intent == "encourage"
        assert ti.visibility == ["agent_001"]

    def test_defaults(self):
        ti = TeacherInteraction(
            id="ti_002", day=1, timeline="B", source="user",
            scope="class", teacher_role="数学老师",
            target_agent_ids=[], message="大家加油",
        )
        assert ti.target_agent_ids == []
        assert ti.intent is None
        assert ti.tone is None
        assert ti.visibility == []

    @pytest.mark.parametrize("field", ["id", "day", "timeline", "source", "scope", "teacher_role", "message"])
    def test_required_fields(self, field):
        kwargs = {
            "id": "ti_003", "day": 1, "timeline": "A", "source": "teacher",
            "scope": "class", "teacher_role": "班主任",
            "target_agent_ids": [], "message": "hi",
        }
        kwargs.pop(field)
        with pytest.raises(ValidationError):
            TeacherInteraction(**kwargs)

    def test_serialization_roundtrip(self):
        ti = TeacherInteraction(
            id="ti_004", day=2, timeline="A", source="teacher",
            scope="individual", teacher_role="英语老师",
            target_agent_ids=["a1"], message="加油",
        )
        data = ti.model_dump()
        restored = TeacherInteraction(**data)
        assert restored == ti


class TestAgentState:
    def test_required_and_defaults(self):
        state = AgentState(id="a1", name="小明", archetype="diligent", score=500.0, mood=0.6, study_hours=8.0, day=1)
        assert state.exam_score is None
        assert state.score_delta is None
        assert state.anxiety_level is None
        assert state.last_decision is None
        assert state.future_memory is None
        assert state.recent_teacher_interactions is None

    def test_nested_teacher_interactions(self):
        ti = TeacherInteraction(
            id="ti_1", day=1, timeline="A", source="teacher",
            scope="class", teacher_role="班主任", target_agent_ids=["a1"], message="hi",
        )
        state = AgentState(
            id="a1", name="小明", archetype="diligent",
            score=500.0, mood=0.6, study_hours=8.0, day=1,
            recent_teacher_interactions=[ti],
        )
        assert state.recent_teacher_interactions[0].teacher_role == "班主任"

    def test_subject_scores_dict(self):
        state = AgentState(
            id="a1", name="n", archetype="t", score=1.0, mood=0.5,
            study_hours=1.0, day=0, subject_scores={"数学": {"score": 110, "is_weak": False}},
            weak_subjects=["物理"],
        )
        assert state.subject_scores["数学"]["score"] == 110
        assert state.weak_subjects == ["物理"]

    @pytest.mark.parametrize("field", ["id", "name", "archetype", "score", "mood", "study_hours", "day"])
    def test_required_fields(self, field):
        kwargs = {"id": "a1", "name": "n", "archetype": "t", "score": 1.0, "mood": 0.5, "study_hours": 1.0, "day": 0}
        kwargs.pop(field)
        with pytest.raises(ValidationError):
            AgentState(**kwargs)


class TestDayUpdate:
    def test_minimal(self):
        update = DayUpdate(day=5, timeline="A", agents=[])
        assert update.day == 5
        assert update.timeline == "A"
        assert update.agents == []
        assert update.event is None
        assert update.events is None
        assert update.day_summary is None

    def test_with_agents(self):
        state = AgentState(id="a1", name="n", archetype="t", score=1.0, mood=0.5, study_hours=1.0, day=5)
        update = DayUpdate(day=5, timeline="A", agents=[state], event="月考", events=["月考"])
        assert len(update.agents) == 1
        assert update.agents[0].day == 5


class TestDaySummary:
    def test_defaults(self):
        s = DaySummary(day=1, timeline="A")
        assert s.avg_score == 0.0
        assert s.avg_mood == 0.0
        assert s.avg_anxiety == 0.0
        assert s.score_spread == 0.0
        assert s.anomaly_count == 0
        assert s.events == []

    def test_values(self):
        s = DaySummary(day=1, timeline="A", avg_score=520.5, avg_mood=0.62, anomaly_count=2, events=["月考"])
        assert s.avg_score == 520.5
        assert s.anomaly_count == 2
        assert s.events == ["月考"]

    def test_model_dump_keys(self):
        s = DaySummary(day=1, timeline="A")
        data = s.model_dump()
        assert set(data.keys()) == {
            "day", "timeline", "avg_score", "avg_mood", "avg_anxiety", "avg_sleep_hours",
            "avg_study_hours", "score_spread", "min_score", "max_score", "anomaly_count", "events",
        }


class TestSimulationStatus:
    def test_values(self):
        st = SimulationStatus(status="running", timeline="A", current_day=10, total_days=365, total_agents=8)
        assert st.status == "running"
        assert st.total_agents == 8

    def test_serialization(self):
        st = SimulationStatus(status="idle", timeline="B", current_day=0, total_days=365, total_agents=0)
        data = st.model_dump()
        assert data["timeline"] == "B"


class TestRequestModels:
    def test_start_request_defaults(self):
        req = StartRequest()
        assert req.start_day == 0
        assert req.end_day == 10
        assert req.rewind_day == 0
        assert req.start_date is None
        assert req.request_interval_seconds is None
        assert req.rng_seed is None

    def test_start_request_full(self):
        req = StartRequest(start_day=1, end_day=30, rewind_day=10, start_date="2024-09-01", rng_seed=7)
        assert req.end_day == 30
        assert req.rng_seed == 7

    def test_speed_request(self):
        assert SpeedRequest().speed == "normal"
        assert SpeedRequest(speed="max").speed == "max"

    def test_llm_config_request(self):
        req = LLMConfigRequest(
            request_type="openai", api_key="k", model="m", temperature=0.5,
            max_tokens=1024, enable_batch_requests=True, batch_size=4,
        )
        assert req.temperature == 0.5
        assert req.enable_batch_requests is True
        assert req.circuit_failure_threshold is None

    def test_save_run_config_exclude_none(self):
        req = SaveRunConfigRequest(start_day=5, llm_request=LLMConfigRequest(temperature=0.3))
        data = req.model_dump(exclude_none=True)
        assert data == {"start_day": 5, "llm_request": {"temperature": 0.3}}


class TestResultModels:
    def test_compare_result(self):
        r = CompareResult(
            agent_id="a1", name="小明", score_a=500.0, score_b=520.0,
            score_delta=20.0, university_a="二本", university_b="一本",
            tier_changed=True, is_paradox=False, regret="后悔", key_change="改变",
        )
        assert r.tier_changed is True
        assert r.score_delta == 20.0

    def test_causal_chain_result_defaults(self):
        r = CausalChainResult(
            agent_id="a1", agent_name="小明", turning_point_day=3,
            trigger_event="月考", decision_change="改变", state_before={},
            state_after={}, outcome_delta=15.0, confidence=0.8, narrative="叙事",
        )
        assert r.is_paradox is False

    def test_causal_chain_response(self):
        chain = CausalChainResult(
            agent_id="a1", agent_name="小明", turning_point_day=3,
            trigger_event="月考", decision_change="x", state_before={},
            state_after={}, outcome_delta=1.0, confidence=0.5, narrative="n",
        )
        resp = CausalChainResponse(summary={"total_agents": 1}, chains=[chain], methodology="m")
        assert resp.chains[0].agent_id == "a1"

    def test_group_stats_result(self):
        g = GroupStatsResult(tier="一本", count=3, avg_score=600.0, avg_mood=0.6, avg_anxiety=0.4, avg_sleep=6.5, avg_study=8.0)
        assert g.tier == "一本"

    def test_group_comparison_response(self):
        resp = GroupComparisonResponse(groups=[{"tier": "一本"}], tier_a=[], tier_b=[])
        assert resp.groups[0]["tier"] == "一本"

    def test_key_event_result(self):
        e = KeyEventResult(
            agent_id="a1", agent_name="n", day=3, event_type="breakdown",
            severity=0.9, description="崩溃", metric_before=0.8, metric_after=0.2,
        )
        assert e.event_type == "breakdown"

    def test_key_events_response(self):
        e = KeyEventResult(
            agent_id="a1", agent_name="n", day=1, event_type="breakdown",
            severity=0.5, description="d", metric_before=1.0, metric_after=0.0,
        )
        resp = KeyEventsResponse(events=[e], total_count=1, event_type_counts={"breakdown": 1})
        assert resp.total_count == 1
