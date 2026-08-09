from v1.blocks.decision_schema import Decision
from v1.blocks.study_block import StudyBlock, StudyBlockParams
from v1.blocks.subject_manager import SubjectManager
from v1.memory.episodic_memory import EpisodicMemory


VALID_DECISION_JSON = """{
  "narrative": "我会专注坚持，争取突破。",
  "primary_action": {
    "type": "study",
    "subject": "math",
    "method": "review_errors",
    "duration_hours": 1.5,
    "intensity": 0.7,
    "target_peer_id": null
  },
  "secondary_action": null,
  "emotion_report": {
    "mood_shift": 0.02,
    "anxiety_shift": -0.01,
    "fatigue_shift": 0.03
  },
  "reflection": "今天要专注",
  "future_memory_referenced": false
}"""


class DummyLLM:
    async def acompletion(self, prompt: str) -> str:
        return VALID_DECISION_JSON


class DummyAgent:
    def __init__(self) -> None:
        self.profile = {
            "name": "陈明",
            "background": "背景",
            "goal": "目标",
            "core_conflict": "冲突",
            "personality": {"anxiety": 0.5, "social": 0.5, "discipline": 0.5, "resilience": 0.5},
        }
        self.custom_data_pool = {
            "score": 620.0,
            "mood": 0.6,
            "study_hours": 8,
            "day": 0,
            "future_memory": "",
            "anxiety_level": 0.5,
            "sleep_hours": 6.5,
            "fatigue": 0.35,
            "motivation": 0.6,
            "confidence": 0.55,
            "discipline_risk": 0.3,
            "strategy_clarity": 0.5,
            "subjects": {},
        }
        self.subject_manager = SubjectManager(total_score=620.0)
        self.custom_data_pool["score"] = self.subject_manager.total_score()
        self.custom_data_pool["subjects"] = self.subject_manager.to_dict()
        self.memory = EpisodicMemory(window_size=30)


def test_study_block_updates_pool(asyncio_run):
    agent = DummyAgent()
    block = StudyBlock(llm=DummyLLM(), agent=agent, params=StudyBlockParams(days_until_target=365), rng_seed=7)

    decision = asyncio_run(block.forward("今天有一次小测"))

    assert isinstance(decision, Decision)
    assert "专注" in decision.narrative
    assert decision.primary_action.type == "study"
    assert decision.primary_action.method == "review_errors"
    assert agent.custom_data_pool["day"] == 1
    assert 0 <= agent.custom_data_pool["mood"] <= 1
    assert agent.custom_data_pool["score"] != 620.0


def test_decision_from_json_fallback_on_malformed():
    malformed = "this is not json"
    decision = Decision.from_json(malformed, profile={"name": "小明"}, pool={}, context="")
    assert isinstance(decision, Decision)
    assert decision.primary_action.type == "study"
    assert decision.primary_action.method == "review_errors"
    assert "小明" in decision.narrative


def test_decision_from_json_handles_empty_string():
    decision = Decision.from_json("", profile={"name": "小红"}, pool={}, context="")
    assert isinstance(decision, Decision)
    assert "小红" in decision.narrative


def test_decision_from_json_extracts_from_markdown_fence():
    fenced = '```json\n{"narrative":"测试","primary_action":{"type":"rest","method":"sleep","duration_hours":1.0,"intensity":0.5,"subject":null,"target_peer_id":null},"secondary_action":null,"emotion_report":{"mood_shift":0,"anxiety_shift":0,"fatigue_shift":0},"reflection":"","future_memory_referenced":false}\n```'
    decision = Decision.from_json(fenced)
    assert decision.primary_action.type == "rest"
    assert decision.primary_action.method == "sleep"
    assert decision.narrative == "测试"


def test_action_spec_coerce_clamps_values():
    from v1.blocks.decision_schema import ActionSpec
    action = ActionSpec.coerce({
        "type": "study",
        "method": "unknown_method",
        "duration_hours": 99.0,
        "intensity": 5.0,
        "subject": "invalid_subject",
    })
    assert action.method != "unknown_method"
    assert action.method in {"review_errors", "drill_practice", "review_notes", "targeted_practice",
                              "summarize", "ask_peer", "ask_teacher", "free_study"}
    assert 0.25 <= action.duration_hours <= 4.0
    assert 0.0 <= action.intensity <= 1.0
    assert action.subject is None


def test_apply_decision_to_pool_runs():
    from v1.blocks.decision_effects import apply_decision_to_pool
    decision = Decision.from_json(VALID_DECISION_JSON)
    pool = {
        "mood": 0.5, "anxiety_level": 0.5, "sleep_hours": 6.5,
        "fatigue": 0.35, "motivation": 0.6, "confidence": 0.55,
        "discipline_risk": 0.3, "strategy_clarity": 0.5,
    }
    profile = {"personality": {"resilience": 0.5, "discipline": 0.5, "social": 0.5}}
    deltas = apply_decision_to_pool(decision, pool, profile, context="今天有一次小测")
    assert "mood" in deltas
    assert "score_method" in deltas
    assert deltas["score_method"] > 0
