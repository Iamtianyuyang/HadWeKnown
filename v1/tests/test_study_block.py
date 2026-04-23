from v1.blocks.study_block import StudyBlock, StudyBlockParams
from v1.blocks.subject_manager import SubjectManager
from v1.memory.episodic_memory import EpisodicMemory


class DummyLLM:
    async def acompletion(self, prompt: str) -> str:
        return "我会专注坚持，争取突破。"


class DummyAgent:
    def __init__(self) -> None:
        self.profile = {
            "name": "陈明",
            "background": "背景",
            "goal": "目标",
            "core_conflict": "冲突",
        }
        self.custom_data_pool = {
            "score": 620.0,
            "mood": 0.6,
            "study_hours": 8,
            "day": 0,
            "future_memory": "",
            "anxiety_level": 0.5,
            "sleep_hours": 6.5,
            "subjects": {},
        }
        self.subject_manager = SubjectManager(total_score=620.0)
        self.custom_data_pool["score"] = self.subject_manager.total_score()
        self.custom_data_pool["subjects"] = self.subject_manager.to_dict()
        self.memory = EpisodicMemory(window_size=30)


def test_study_block_updates_pool(asyncio_run):
    agent = DummyAgent()
    block = StudyBlock(llm=DummyLLM(), agent=agent, params=StudyBlockParams(days_until_gaokao=365), rng_seed=7)

    decision = asyncio_run(block.forward("今天有一次小测"))

    assert "专注" in decision
    assert agent.custom_data_pool["day"] == 1
    assert 0 <= agent.custom_data_pool["mood"] <= 1
    assert agent.custom_data_pool["score"] != 620.0
