from pathlib import Path

from v1.memory.snapshot import load_snapshot, save_snapshot


class DummyMemory:
    def __init__(self) -> None:
        self.messages = []

    async def get_all_messages(self):
        return list(self.messages)

    async def clear(self):
        self.messages.clear()

    async def add_message(self, **msg):
        self.messages.append(msg)


class DummyAgent:
    def __init__(self) -> None:
        self.id = "agent_001"
        self.profile = {"name": "陈明"}
        self.custom_data_pool = {"score": 620, "mood": 0.6}
        self.memory = DummyMemory()


def test_snapshot_roundtrip(tmp_path: Path, asyncio_run):
    agent = DummyAgent()
    asyncio_run(agent.memory.add_message(role="agent", content="hello"))

    path = asyncio_run(save_snapshot([agent], tag="unit", base_dir=tmp_path))

    agent.custom_data_pool["score"] = 1
    asyncio_run(agent.memory.clear())

    asyncio_run(load_snapshot(path, [agent]))

    assert agent.custom_data_pool["score"] == 620
    assert agent.memory.messages[0]["content"] == "hello"
