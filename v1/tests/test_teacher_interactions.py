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


def test_student_agent_sets_default_soft_state():
    from v1.agents.student_agent import StudentAgent

    class FakeLLM:
        async def acompletion(self, prompt):
            return "今天我打算先复盘数学错题。"

    agent = StudentAgent(
        agent_id="agent_001",
        name="陈明",
        profile={"personality": {"anxiety": 0.4}, "archetype": "沉默的学霸"},
        data_pool={"score": 620, "mood": 0.6, "study_hours": 8, "day": 0},
        llm=FakeLLM(),
    )
    assert agent.custom_data_pool["motivation"] == 0.6
    assert agent.custom_data_pool["stress_response"] == "stabilizing"
    assert agent.custom_data_pool["confidence"] == 0.55
    assert agent.custom_data_pool["teacher_trust"] == 0.5
    assert agent.custom_data_pool["strategy_clarity"] == 0.5
    assert agent.custom_data_pool["fatigue"] == 0.35
    assert agent.custom_data_pool["discipline_risk"] == 0.3
    assert agent.custom_data_pool["support_need"] == 0.4


def test_build_prompt_includes_teacher_context():
    from v1.agents.student_agent import StudentAgent

    class FakeLLM:
        async def acompletion(self, prompt):
            return "今天我打算先复盘数学错题。"

    agent = StudentAgent(
        agent_id="agent_001",
        name="陈明",
        profile={"personality": {"anxiety": 0.4}, "archetype": "沉默的学霸"},
        data_pool={"score": 620, "mood": 0.6, "study_hours": 8, "day": 0},
        llm=FakeLLM(),
    )
    agent.custom_data_pool["recent_teacher_interactions"] = [
        {"teacher_role": "班主任", "message": "先别慌，先整理错题。", "scope": "individual"}
    ]
    prompt = agent.study_block.build_prompt("今天月考成绩出来了")
    assert "最近老师互动" in prompt
    assert "先别慌，先整理错题" in prompt


def test_list_teacher_interactions_returns_events():
    from backend.services.simulation_service import simulation_service
    simulation_service.teacher_interactions["A"] = [
        {"id": "ti_001", "day": 0, "timeline": "A", "source": "user_teacher", "scope": "class", "teacher_role": "班主任", "target_agent_ids": [], "message": "大家加油。", "intent": None, "tone": None, "student_interpretation": None, "state_effect_summary": None, "visibility": []}
    ]
    result = simulation_service.list_teacher_interactions("A")
    assert len(result) == 1
    assert result[0]["id"] == "ti_001"


def test_create_teacher_interaction_stores_event():
    from backend.services.simulation_service import simulation_service
    event = simulation_service.create_teacher_interaction({
        "scope": "individual",
        "teacher_role": "班主任",
        "target_agent_ids": ["agent_001"],
        "message": "先别慌，按计划来。",
    })
    assert event["source"] == "user_teacher"
    assert event["scope"] == "individual"


def test_update_from_decision_applies_bounded_teacher_effect():
    from v1.agents.student_agent import StudentAgent

    class FakeLLM:
        async def acompletion(self, prompt):
            return "今天我打算先复盘数学错题。"

    agent = StudentAgent(
        agent_id="agent_001",
        name="陈明",
        profile={"personality": {"anxiety": 0.4}, "archetype": "沉默的学霸"},
        data_pool={"score": 620, "mood": 0.6, "study_hours": 8, "day": 0},
        llm=FakeLLM(),
    )
    agent.custom_data_pool["motivation"] = 0.5
    agent.custom_data_pool["confidence"] = 0.5
    agent.custom_data_pool["pending_teacher_effect"] = {"motivation": 0.5, "confidence": -0.5}
    agent.study_block.update_from_decision("今天先复盘数学错题。", "老师刚找我谈话")
    assert agent.custom_data_pool["motivation"] <= 0.62
    assert agent.custom_data_pool["confidence"] >= 0.38


def test_teacher_event_attaches_to_targeted_agent():
    from backend.services.simulation_service import simulation_service

    simulation_service.sim_state["timeline"] = "A"
    simulation_service.teacher_interactions["A"] = [
        {
            "id": "ti_test_001",
            "day": 1,
            "timeline": "A",
            "source": "user_teacher",
            "scope": "individual",
            "teacher_role": "班主任",
            "target_agent_ids": ["agent_001"],
            "message": "你最近进步很大，继续加油。",
            "intent": "表扬",
            "tone": "肯定",
            "student_interpretation": None,
            "state_effect_summary": None,
            "visibility": ["overview", "student_detail", "replay"],
        }
    ]

    events = simulation_service.list_teacher_interactions("A")
    targeted = [e for e in events if "agent_001" in e.get("target_agent_ids", [])]
    assert len(targeted) >= 1
    assert targeted[0]["message"] == "你最近进步很大，继续加油。"
