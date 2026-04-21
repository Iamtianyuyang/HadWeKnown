from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from v1.blocks.study_block import StudyBlock, StudyBlockParams


class SimpleMemory:
    def __init__(self) -> None:
        self._messages: list[dict[str, Any]] = []

    async def add_message(self, **message: Any) -> None:
        self._messages.append(message)

    async def get_all_messages(self) -> list[dict[str, Any]]:
        return list(self._messages)

    async def clear(self) -> None:
        self._messages.clear()


@dataclass
class StudentAgentParams:
    enable_mobility: bool = False
    enable_economy: bool = False


class StudentAgent:
    def __init__(
        self,
        agent_id: str,
        name: str,
        profile: dict[str, Any],
        data_pool: dict[str, Any],
        llm: Any,
        params: StudentAgentParams | None = None,
        rng_seed: int | None = None,
        score_model: dict[str, Any] | None = None,
    ) -> None:
        self.id = agent_id
        self.name = name
        self.profile = {"name": name, **profile}
        self.custom_data_pool = dict(data_pool)
        self.initial_data_pool = dict(data_pool)
        self.custom_data_pool.setdefault("study_hours_base", float(data_pool.get("study_hours", 8)))
        self.memory = SimpleMemory()
        self.llm = llm
        self.params = params or StudentAgentParams()
        self.study_block = StudyBlock(
            llm=self.llm,
            agent=self,
            params=StudyBlockParams(),
            rng_seed=rng_seed,
            score_model=score_model,
        )

    async def run(self, context: str) -> str:
        decision = await self.study_block.forward(context)
        await self.memory.add_message(
            role="agent",
            content=f"Day {self.custom_data_pool['day']}: {decision}",
        )
        return decision

    async def interact_with_peer(self, peer: "StudentAgent") -> str:
        msg = (
            f"嘿，你今天复习得怎么样？我现在{self.custom_data_pool['score']:.0f}分，"
            f"感觉{self._mood_desc()}。"
        )
        await self.memory.add_message(role="agent", content=f"to {peer.id}: {msg}")
        await peer.memory.add_message(role="peer", content=f"from {self.id}: {msg}")
        return msg

    def _mood_desc(self) -> str:
        mood = float(self.custom_data_pool.get("mood", 0.5))
        if mood >= 0.75:
            return "状态很好"
        if mood >= 0.5:
            return "还算稳定"
        if mood >= 0.3:
            return "有点焦虑"
        return "压力很大"
