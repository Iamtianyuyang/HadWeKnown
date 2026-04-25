from backend.models.schemas import AgentState, TeacherInteraction
from v1.teacher.interaction import build_teacher_interaction, clamp_soft_state_delta


def test_agent_state_exposes_soft_state_fields():
    state = AgentState(
        id="agent_001",
        name="陈明",
        archetype="沉默的学霸",
        score=620.0,
        mood=0.62,
        study_hours=8.0,
        day=1,
        motivation=0.7,
        confidence=0.8,
        stress_response="stabilizing",
        teacher_trust=0.6,
        strategy_clarity=0.75,
        fatigue=0.3,
        discipline_risk=0.2,
        support_need=0.4,
    )
    assert state.motivation == 0.7
    assert state.confidence == 0.8
    assert state.stress_response == "stabilizing"
    assert state.teacher_trust == 0.6
    assert state.strategy_clarity == 0.75
    assert state.fatigue == 0.3
    assert state.discipline_risk == 0.2
    assert state.support_need == 0.4


def test_teacher_interaction_schema_instantiation():
    event = TeacherInteraction(
        id="ti_001",
        day=3,
        timeline="A",
        source="user_teacher",
        scope="group",
        teacher_role="班主任",
        target_agent_ids=["agent_001", "agent_002"],
        message="这次先别慌，先把错题整理完。",
        intent="安抚",
        tone="坚定",
    )
    assert event.scope == "group"
    assert event.teacher_role == "班主任"
    assert event.target_agent_ids == ["agent_001", "agent_002"]
    assert event.message == "这次先别慌，先把错题整理完。"


def test_teacher_interaction_default_fields():
    event = TeacherInteraction(
        id="ti_002",
        day=1,
        timeline="A",
        source="user_teacher",
        scope="class",
        teacher_role="班主任",
        target_agent_ids=[],
        message="大家加油。",
    )
    assert event.intent is None
    assert event.tone is None
    assert event.student_interpretation is None
    assert event.state_effect_summary is None
    assert event.visibility == []


def test_build_teacher_interaction_defaults_visibility():
    event = build_teacher_interaction(
        day=2,
        timeline="A",
        source="user_teacher",
        scope="individual",
        teacher_role="数学老师",
        target_agent_ids=["agent_001"],
        message="先把压轴题拆开。",
    )
    assert event["visibility"] == ["overview", "student_detail", "replay"]
    assert event["scope"] == "individual"
    assert event["teacher_role"] == "数学老师"


def test_clamp_soft_state_delta_limits_extreme_values():
    assert clamp_soft_state_delta(0.9) == 0.12
    assert clamp_soft_state_delta(-0.9) == -0.12
    assert clamp_soft_state_delta(0.05) == 0.05
    assert clamp_soft_state_delta(-0.05) == -0.05
