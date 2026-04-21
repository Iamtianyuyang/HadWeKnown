from __future__ import annotations

from pathlib import Path
from typing import Any

from v1.memory.inject import generate_regret, inject_future_memory
from v1.memory.snapshot import load_snapshot, save_snapshot


class SnapshotService:
    async def save(self, agents: list[Any], tag: str, base_dir: Path) -> Path:
        return await save_snapshot(agents=agents, tag=tag, base_dir=base_dir)

    async def load(self, agents: list[Any], path: Path) -> None:
        await load_snapshot(path=path, agents=agents)

    async def build_regrets(self, agents: list[Any]) -> dict[str, dict[str, Any]]:
        regrets: dict[str, dict[str, Any]] = {}
        for agent in agents:
            regrets[agent.id] = await generate_regret(agent)
        return regrets

    def inject_memories(
        self,
        agents: list[Any],
        regrets: dict[str, dict[str, Any]],
        rewind_day: int | None = None,
        rewind_date: str | None = None,
    ) -> None:
        for agent in agents:
            inject_future_memory(
                agent,
                regrets[agent.id],
                reset_dynamic_state=False,
                rewind_day=rewind_day,
                rewind_date=rewind_date,
            )
