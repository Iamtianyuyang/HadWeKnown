from pathlib import Path

from v1.simulation.run import run_two_timelines


def test_report_and_visualization_outputs(tmp_path: Path, asyncio_run):
    asyncio_run(
        run_two_timelines(
            config_dir=Path("v1/config"),
            output_dir=tmp_path,
            steps=8,
            rng_seed=123,
        )
    )

    assert (tmp_path / "final_report.md").exists()
    assert (tmp_path / "figures" / "score_lines.png").exists()
    assert (tmp_path / "figures" / "improvement_bar.png").exists()
    assert (tmp_path / "figures" / "mood_heatmap.png").exists()
