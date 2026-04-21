import shutil
from pathlib import Path

from v1.simulation.environment import HighSchoolEnvironment
from v1.simulation.run import run_two_timelines


def test_config_params_take_effect(tmp_path: Path, asyncio_run):
    config_dir = tmp_path / "config"
    (config_dir / "agents").mkdir(parents=True)
    src_agents = Path("v1/config/agents")
    for f in src_agents.glob("agent_*.yaml"):
        shutil.copy2(f, config_dir / "agents" / f.name)

    (config_dir / "simulation.yaml").write_text(
        """
llm_request:
  request_type: rule_based
run:
  start_date: "2024-08-01"
  start_day: 0
  end_day: 3
  rewind_day: 2
  request_interval_seconds: 0.0
  rng_seed: 11
  timeline_mode: a
  verbose_daily_log: false
  max_students_in_console: 2
  enable_report: false
  enable_figures: false
environment_tuning:
  peer_interaction_probability: 0.0
  monthly_exam_interval_days: 10
score_model:
  score_min: 200
  score_max: 610
  daily_noise_sigma: 0.1
""".strip(),
        encoding="utf-8",
    )

    result = asyncio_run(run_two_timelines(config_dir=config_dir, output_dir=tmp_path / "out", steps=None))

    assert result["run_params"]["timeline_mode"] == "a"
    assert result["timeline_b"] is None
    assert result["report"] is None
    assert result["figures"] == []

    max_score = max(r["score"] for r in result["timeline_a"]["daily"])
    assert max_score <= 610


def test_environment_monthly_interval_effective(asyncio_run):
    env = HighSchoolEnvironment(total_days=365, environment_tuning={"monthly_exam_interval_days": 10}, rng_seed=1)
    ctx = asyncio_run(env.get_context("agent_001", day=10, profile={"personality": {}}))
    assert "按配置触发的月度考试节点" in ctx
