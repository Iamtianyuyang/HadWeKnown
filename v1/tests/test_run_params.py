from pathlib import Path

from v1.simulation.run import run_two_timelines


def test_start_end_rewind_params(tmp_path: Path, asyncio_run):
    result = asyncio_run(
        run_two_timelines(
            config_dir=Path("v1/config"),
            output_dir=tmp_path,
            steps=6,
            start_day=3,
            end_day=8,
            rewind_day=6,
            rng_seed=7,
        )
    )

    a_days = [d["day"] for d in result["timeline_a"]["daily"]]
    b_days = [d["day"] for d in result["timeline_b"]["daily"]]

    assert min(a_days) == 3
    assert max(a_days) == 8
    assert min(b_days) == 6
    assert max(b_days) == 8
    assert Path(result["rewind_snapshot"]).exists()
