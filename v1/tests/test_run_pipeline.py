import json
from pathlib import Path

from v1.simulation.run import run_two_timelines


def test_run_two_timelines_outputs(tmp_path: Path, asyncio_run):
    result = asyncio_run(
        run_two_timelines(
            config_dir=Path("v1/config"),
            output_dir=tmp_path,
            steps=5,
            rng_seed=42,
        )
    )

    assert (tmp_path / "timeline_a" / "results.json").exists()
    assert (tmp_path / "timeline_b" / "results.json").exists()
    assert (tmp_path / "comparison.json").exists()

    payload = json.loads((tmp_path / "comparison.json").read_text(encoding="utf-8"))
    assert "summary" in payload
    assert len(result["agents"]) >= 3
