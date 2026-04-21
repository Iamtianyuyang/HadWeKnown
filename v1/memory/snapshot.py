from __future__ import annotations

import json
from pathlib import Path
from typing import Any


async def save_snapshot(agents: list[Any], tag: str, base_dir: str | Path = "v1/results/snapshots") -> Path:
    snapshot: dict[str, Any] = {}
    for agent in agents:
        snapshot[agent.id] = {
            "profile": agent.profile,
            "data_pool": dict(agent.custom_data_pool),
            "memory": await agent.memory.get_all_messages(),
        }

    base_path = Path(base_dir)
    base_path.mkdir(parents=True, exist_ok=True)
    path = base_path / f"{tag}.json"
    path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


async def load_snapshot(path: str | Path, agents: list[Any]) -> None:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    for agent in agents:
        data = payload[agent.id]
        agent.custom_data_pool.clear()
        agent.custom_data_pool.update(data["data_pool"])
        await agent.memory.clear()
        for msg in data["memory"]:
            await agent.memory.add_message(**msg)
