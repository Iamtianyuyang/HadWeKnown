from pathlib import Path

from v1.simulation.run import run_two_timelines


def test_daily_and_exam_scores_are_separated(tmp_path: Path, asyncio_run):
    result = asyncio_run(
        run_two_timelines(
            config_dir=Path("v1/config"),
            output_dir=tmp_path,
            start_day=29,
            end_day=31,
            rewind_day=30,
            request_interval_seconds=0.0,
            rng_seed=42,
        )
    )

    a_daily = result["timeline_a"]["daily"]
    exam_rows = [r for r in a_daily if r.get("exam_label")]
    non_exam_rows = [r for r in a_daily if not r.get("exam_label")]

    assert exam_rows
    assert all(r.get("exam_score") is not None for r in exam_rows)
    assert all(r.get("exam_score") is None for r in non_exam_rows)
    assert all("daily_score" in r for r in a_daily)

    a_final_first = result["timeline_a"]["final"][0]
    assert "daily_score" in a_final_first
    assert "final_exam_score" in a_final_first

    comp_first = result["comparison"]["agents"][0]
    assert "daily_score_delta" in comp_first
    assert "exam_score_delta" in comp_first
    assert comp_first["score_basis"] in {"daily_score", "exam_score"}
