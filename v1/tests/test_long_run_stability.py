from pathlib import Path

from v1.simulation.run import run_two_timelines


def test_long_run_score_and_mood_stability(tmp_path: Path, asyncio_run):
    result = asyncio_run(
        run_two_timelines(
            config_dir=Path("v1/config"),
            output_dir=tmp_path,
            start_day=0,
            end_day=364,
            rewind_day=180,
            request_interval_seconds=0.0,
            rng_seed=42,
        )
    )

    a_daily = result["timeline_a"]["daily"]
    b_daily = result["timeline_b"]["daily"]

    max_score = max(float(r["score"]) for r in a_daily + b_daily)
    min_score = min(float(r["score"]) for r in a_daily + b_daily)
    mood_ones = sum(1 for r in a_daily + b_daily if float(r["mood"]) >= 0.999)
    mood_ratio = mood_ones / len(a_daily + b_daily)

    assert min_score >= 200.0
    assert max_score <= 750.0
    assert mood_ratio < 0.35
