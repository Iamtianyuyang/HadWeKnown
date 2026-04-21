from __future__ import annotations

import asyncio
import json
from pathlib import Path

from v1.memory.inject import inject_future_memory
from v1.simulation.run import _build_agents, _run_timeline


async def main(steps: int = 10) -> None:
    agents = _build_agents(Path("v1/config"), rng_seed=43)
    regrets_path = Path("v1/results/regrets.json")
    if regrets_path.exists():
        regrets = json.loads(regrets_path.read_text(encoding="utf-8"))
        for agent in agents:
            if agent.id in regrets:
                inject_future_memory(agent, regrets[agent.id], rewind_day=0)

    await _run_timeline(
        agents,
        start_day=0,
        end_day=steps - 1,
        output_dir=Path("v1/results/timeline_b"),
        timeline_name="B",
        rng_seed=43,
    )


if __name__ == "__main__":
    asyncio.run(main())
