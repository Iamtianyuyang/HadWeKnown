"""backend 测试公共 fixtures — 提供隔离的 SimulationService 与 API 客户端。

所有测试使用临时目录（config_dir / output_dir），避免污染真实 v1/config 与 v1/results。
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from backend.services.simulation_service import SimulationService

MINIMAL_CONFIG_YAML = """\
llm_request:
  request_type: mock
  mock_mode: deterministic
  disable_api_under_pytest: true
  allow_openai_under_pytest: false
  api_key: test-key
  base_url: http://test.local/v1
  model: test-model
  temperature: 0.7
  max_tokens: 512
  timeout_seconds: 30
  max_concurrency: 4
  max_retries: 2
  enable_response_cache: true
  cache_max_entries: 100
  enable_batch_requests: false
  batch_size: 4
  circuit_failure_threshold: 5
  circuit_recovery_timeout: 30.0
  rate_limit_max_tokens: 20
  rate_limit_refill_rate: 5.0
  enable_concurrency_limit: true
  max_concurrent_requests: 8
run:
  start_date: "2024-08-01"
  start_day: 0
  end_day: 10
  rewind_day: 3
  request_interval_seconds: 0.0
  rng_seed: 42
score_model:
  score_min: 200.0
  score_max: 750.0
  daily_noise_sigma: 0.5
  exam_noise_sigma: 8.0
subjects:
  max_scores:
    语文: 150
    数学: 150
    英语: 150
    物理: 100
    化学: 100
    生物: 90
environment_tuning:
  peer_interaction_probability: 0.0
  breakdown_probability_base: 0.0
  breakthrough_probability_base: 0.0
  monthly_exam_interval_days: 30
  family_pressure_interval_days: 60
"""

MINIMAL_AGENT = {
    "id": "agent_001",
    "name": "测试学生甲",
    "profile": {
        "archetype": "diligent",
        "background": "普通家庭",
        "goal": "冲刺一本",
        "core_conflict": "时间管理",
        "personality": {"anxiety": 0.5, "perseverance": 0.7},
    },
    "data_pool": {
        "score": 500.0,
        "mood": 0.6,
        "study_hours": 8.0,
        "anxiety_level": 0.5,
        "sleep_hours": 6.5,
        "future_memory": None,
        "subjects": {"语文": 100, "数学": 110, "英语": 95, "物理": 80, "化学": 70, "生物": 45},
    },
}


def _dump_yaml(data: dict) -> str:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


@pytest.fixture
def make_service(tmp_path):
    """构造隔离的 SimulationService 实例工厂。

    make_service(agents=None, config_yaml=None) -> SimulationService
    """

    def _make(
        agents: list[dict] | None = None,
        config_yaml: str | None = None,
        agent_files: list[dict] | None = None,
    ) -> SimulationService:
        config_dir = tmp_path / "config"
        agents_dir = config_dir / "agents"
        agents_dir.mkdir(parents=True, exist_ok=True)
        (config_dir / "simulation.yaml").write_text(
            config_yaml or MINIMAL_CONFIG_YAML, encoding="utf-8"
        )
        agent_list = agents if agents is not None else [MINIMAL_AGENT]
        for i, agent_cfg in enumerate(agent_list):
            fname = f"agent_{i:03d}_{agent_cfg['id']}.yaml"
            (agents_dir / fname).write_text(_dump_yaml(agent_cfg), encoding="utf-8")
        if agent_files:
            for fname, cfg in agent_files.items():
                (agents_dir / fname).write_text(_dump_yaml(cfg), encoding="utf-8")
        output_dir = tmp_path / "output"
        output_dir.mkdir(exist_ok=True)
        return SimulationService(config_dir=config_dir, output_dir=output_dir)

    return _make


@pytest.fixture
def minimal_agent():
    """最小 Agent 配置（可直接用于 load_agents / _build_agents 的 stub 数据）。"""
    return MINIMAL_AGENT


@pytest.fixture
def api_client(make_service, monkeypatch):
    """FastAPI TestClient — monkeypatch 全局单例为隔离实例。

    返回 (client, service) 元组。
    """
    from fastapi.testclient import TestClient

    from backend.main import app
    from backend.routers import agents as agents_router
    from backend.routers import results as results_router
    from backend.routers import simulation as sim_router
    from backend.services import simulation_service as sim_module
    from backend.services.analysis_service import AnalysisService

    service = make_service()
    monkeypatch.setattr(sim_module, "simulation_service", service)
    monkeypatch.setattr(sim_router, "simulation_service", service)
    monkeypatch.setattr(agents_router, "simulation_service", service)
    monkeypatch.setattr(results_router, "simulation_service", service)
    monkeypatch.setattr(results_router, "analysis_service", AnalysisService(service.output_dir))

    with TestClient(app) as client:
        yield client, service


@pytest.fixture
def analysis_data_dir(tmp_path):
    """构造含 timeline_a/timeline_b results.json + regrets.json 的临时输出目录。"""
    import json

    output_dir = tmp_path / "output"
    (output_dir / "timeline_a").mkdir(parents=True)
    (output_dir / "timeline_b").mkdir(parents=True)

    def _make_row(agent_id: str, day: int, score: float, decision: str, **extra) -> dict:
        row = {
            "day": day,
            "agent_id": agent_id,
            "name": f"学生{agent_id[-2:]}",
            "decision": decision,
            "daily_score": score,
            "score": score,
            "score_delta": extra.pop("score_delta", 0.0),
            "mood": extra.pop("mood", 0.6),
            "anxiety_level": extra.pop("anxiety_level", 0.5),
            "sleep_hours": 6.5,
            "study_hours": 8.0,
            "exam_label": extra.pop("exam_label", None),
            "exam_score": extra.pop("exam_score", None),
            "entertainment_activity": extra.pop("entertainment_activity", "自习复习"),
            "future_memory": None,
            "had_future_memory": False,
        }
        row.update(extra)
        return row

    timeline_a = {
        "timeline": "A",
        "daily": [
            _make_row("agent_001", 1, 500.0, "按计划复习数学"),
            _make_row("agent_001", 2, 505.0, "刷题到深夜"),
            _make_row("agent_001", 3, 498.0, "考试紧张发挥失常", exam_label="月考", exam_score=490, score_delta=-20.0, mood=0.1),
            _make_row("agent_001", 4, 502.0, "重新调整计划"),
            _make_row("agent_002", 1, 600.0, "继续刷题"),
            _make_row("agent_002", 3, 610.0, "考试稳定发挥", exam_label="月考", exam_score=615),
        ],
        "final": [
            {
                "agent_id": "agent_001",
                "name": "学生01",
                "daily_score": 502.0,
                "score": 502.0,
                "final_exam_score": 502.0,
                "avg_mood": 0.6,
                "decision_day_180": "刷题到深夜",
                "had_future_memory": False,
            },
            {
                "agent_id": "agent_002",
                "name": "学生02",
                "daily_score": 610.0,
                "score": 610.0,
                "final_exam_score": 610.0,
                "avg_mood": 0.65,
                "decision_day_180": "继续刷题",
                "had_future_memory": False,
            },
        ],
    }
    timeline_b = {
        "timeline": "B",
        "daily": [
            _make_row("agent_001", 3, 560.0, "考试稳定发挥", exam_label="月考", exam_score=565),
            _make_row("agent_001", 4, 558.0, "保持状态"),
            _make_row("agent_002", 3, 600.0, "考试紧张", exam_label="月考", exam_score=590),
        ],
        "final": [
            {
                "agent_id": "agent_001",
                "name": "学生01",
                "daily_score": 558.0,
                "score": 558.0,
                "final_exam_score": 558.0,
                "avg_mood": 0.7,
                "decision_day_180": "考试稳定发挥",
                "had_future_memory": True,
            },
            {
                "agent_id": "agent_002",
                "name": "学生02",
                "daily_score": 600.0,
                "score": 600.0,
                "final_exam_score": 590.0,
                "avg_mood": 0.55,
                "decision_day_180": "考试紧张",
                "had_future_memory": True,
            },
        ],
    }
    (output_dir / "timeline_a" / "results.json").write_text(
        json.dumps(timeline_a, ensure_ascii=False), encoding="utf-8"
    )
    (output_dir / "timeline_b" / "results.json").write_text(
        json.dumps(timeline_b, ensure_ascii=False), encoding="utf-8"
    )
    (output_dir / "regrets.json").write_text(
        json.dumps(
            {
                "agent_001": {
                    "agent_id": "agent_001",
                    "regret": "不该考前熬夜刷题",
                    "future_memory": "考试前要保证睡眠",
                },
                "agent_002": {
                    "agent_id": "agent_002",
                    "regret": "过度自信",
                    "future_memory": "考前复习错题",
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return output_dir
