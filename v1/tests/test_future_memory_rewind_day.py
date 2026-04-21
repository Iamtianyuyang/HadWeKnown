from v1.memory.inject import inject_future_memory


class _DummyAgent:
    def __init__(self) -> None:
        self.custom_data_pool = {}
        self.initial_data_pool = {"score": 500.0, "mood": 0.5, "study_hours": 8.0}


def test_future_memory_uses_rewind_day_and_date() -> None:
    agent = _DummyAgent()
    regret = {
        "final_score": 612.5,
        "university": "武汉大学",
        "biggest_regret": "复习节奏不稳",
        "key_change": "更早做错题复盘",
    }

    inject_future_memory(
        agent,
        regret,
        reset_dynamic_state=False,
        rewind_day=5,
        rewind_date="2024-08-06",
    )

    text = agent.custom_data_pool["future_memory"]
    assert "高三第 6 天（Day 5）" in text
    assert "日期 2024-08-06" in text
    assert "高三第一天" not in text
