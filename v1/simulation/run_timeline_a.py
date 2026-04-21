from __future__ import annotations

import asyncio
from pathlib import Path

from v1.simulation.run import _build_agents, _run_timeline


async def main(steps: int = 10) -> None:
    agents = _build_agents(Path("v1/config"), rng_seed=42)
    await _run_timeline(
        agents,
        start_day=0,
        end_day=steps - 1,
        output_dir=Path("v1/results/timeline_a"),
        timeline_name="A",
        rng_seed=42,
    )


if __name__ == "__main__":
    asyncio.run(main())
