"""ScenarioConfig 抽象 + GaokaoConfig 实装的单元测试。"""

import json
import tempfile
from pathlib import Path

import pytest

from v1.scenarios.config import (
    MemoryConfig,
    MilestoneConfig,
    NarrativeConfig,
    ScenarioConfig,
    ScoreDimension,
    TimeConfig,
)
from v1.scenarios.gaokao_config import GaokaoConfig


def test_gaokao_config_build_returns_valid_config():
    cfg = GaokaoConfig.build()
    assert isinstance(cfg, ScenarioConfig)
    assert cfg.scenario_id == "gaokao"
    assert cfg.scenario_name == "高考冲刺"
    assert cfg.scenario_category == "education"
    errors = cfg.validate()
    assert errors == [], f"GaokaoConfig should be valid, got errors: {errors}"


def test_gaokao_config_has_six_subjects():
    cfg = GaokaoConfig.build()
    assert len(cfg.subjects) == 6
    names = [s.name for s in cfg.subjects]
    assert names == ["chinese", "math", "english", "physics", "chemistry", "biology"]


def test_gaokao_config_subject_max_scores():
    cfg = GaokaoConfig.build()
    math = cfg.get_subject("math")
    assert math is not None
    assert math.max_score == 150
    physics = cfg.get_subject("physics")
    assert physics.max_score == 100


def test_gaokao_config_milestones_include_final():
    cfg = GaokaoConfig.build()
    assert 365 in cfg.milestones.schedule
    assert cfg.milestones.schedule[365] == "高考"
    assert cfg.milestones.final_milestone_label == "高考"
    assert cfg.milestones.final_milestone_label in cfg.milestones.schedule.values()


def test_gaokao_config_destination_tiers_descending():
    cfg = GaokaoConfig.build()
    tiers = cfg.memory.destination_tiers
    assert len(tiers) >= 3
    for i in range(len(tiers) - 1):
        assert tiers[i][0] > tiers[i + 1][0], "Tiers should be descending by threshold"
    assert tiers[0][1] == "清华大学"


def test_gaokao_config_get_destination_by_absolute_score():
    cfg = GaokaoConfig.build()
    # gaokao thresholds are absolute (680, 650, ...) with score_max=750
    assert cfg.get_destination(700) == "清华大学"
    assert cfg.get_destination(660) == "浙江大学"
    assert cfg.get_destination(510) == "普通二本大学"
    assert cfg.get_destination(400) == "专科院校"


def test_gaokao_config_get_destination_by_ratio():
    cfg = GaokaoConfig.build()
    # 0.95 * 750 = 712.5 >= 680 -> 清华
    assert cfg.get_destination(0.95, score_max=750) == "清华大学"
    # 0.9 * 750 = 675 >= 650 but < 680 -> 浙大
    assert cfg.get_destination(0.9, score_max=750) == "浙江大学"
    # 0.5 * 750 = 375 < 500 -> 专科
    assert cfg.get_destination(0.5, score_max=750) == "专科院校"


def test_startup_config_get_destination_uses_ratio_thresholds():
    from v1.scenarios.config import load_scenario
    cfg = load_scenario("startup")
    # startup thresholds are ratios (0.85, 0.7, 0.5, 0.3), score_max=500 (5 subjects × 100)
    # score=450/500=0.9 >= 0.85 -> 独角兽
    assert cfg.get_destination(450, score_max=500) == "独角兽"
    # score=300/500=0.6 >= 0.5 -> 被收购
    assert cfg.get_destination(300, score_max=500) == "被收购"
    # score=100/500=0.2 < 0.3 -> 破产清算 (last tier)
    assert cfg.get_destination(100, score_max=500) == "破产清算"


def test_scenario_config_build_default_returns_gaokao():
    cfg = ScenarioConfig.build_default()
    assert cfg.scenario_id == "gaokao"


def test_scenario_config_to_dict_roundtrip():
    original = GaokaoConfig.build()
    data = original.to_dict()
    restored = ScenarioConfig.from_dict(data)
    assert restored.scenario_id == original.scenario_id
    assert restored.scenario_name == original.scenario_name
    assert [s.name for s in restored.subjects] == [s.name for s in original.subjects]
    assert restored.milestones.final_milestone_label == original.milestones.final_milestone_label
    assert restored.validate() == []


def test_scenario_config_to_json_and_from_json_roundtrip():
    original = GaokaoConfig.build()
    json_str = original.to_json()
    restored = ScenarioConfig.from_json(json_str)
    assert restored.scenario_id == original.scenario_id
    assert restored.validate() == []


def test_scenario_config_from_json_handles_malformed():
    restored = ScenarioConfig.from_json("not json at all")
    # Falls back to build_default (gaokao)
    assert restored.scenario_id == "gaokao"


def test_scenario_config_from_json_handles_empty():
    restored = ScenarioConfig.from_json("")
    assert restored.scenario_id == "gaokao"


def test_scenario_config_save_and_load_file():
    original = GaokaoConfig.build()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        path = f.name
    try:
        original.save_to_file(path)
        loaded = ScenarioConfig.load_from_file(path)
        assert loaded.scenario_id == original.scenario_id
        assert loaded.validate() == []
    finally:
        Path(path).unlink(missing_ok=True)


def test_scenario_config_validate_detects_missing_fields():
    broken = ScenarioConfig(
        scenario_id="",
        scenario_name="",
        time=TimeConfig(total_days=0),
        subjects=[],
        milestones=MilestoneConfig(schedule={}, final_milestone_label=""),
        narrative=NarrativeConfig(days_until_target=""),
        memory=MemoryConfig(destination_tiers=[], future_memory_template=""),
    )
    errors = broken.validate()
    assert len(errors) >= 5
    assert any("scenario_id" in e for e in errors)
    assert any("total_days" in e for e in errors)
    assert any("subjects is empty" in e for e in errors)
    assert any("milestones.schedule is empty" in e for e in errors)
    assert any("destination_tiers is empty" in e for e in errors)


def test_scenario_config_validate_detects_final_milestone_not_in_schedule():
    cfg = GaokaoConfig.build()
    cfg.milestones.final_milestone_label = "nonexistent"
    errors = cfg.validate()
    assert any("not found in milestones.schedule" in e for e in errors)


def test_load_scenario_builtin_gaokao():
    from v1.scenarios.config import load_scenario
    cfg = load_scenario("gaokao")
    assert cfg.scenario_id == "gaokao"


def test_load_scenario_generated_startup():
    from v1.scenarios.config import load_scenario
    cfg = load_scenario("startup")
    assert cfg.scenario_id == "startup"
    assert cfg.scenario_category == "startup"
    assert cfg.validate() == []


def test_load_scenario_not_found_raises():
    from v1.scenarios.config import load_scenario
    with pytest.raises(FileNotFoundError):
        load_scenario("nonexistent_scenario_12345")


def test_list_scenarios_includes_gaokao_and_startup():
    from v1.scenarios.config import list_scenarios
    scenarios = list_scenarios()
    ids = [s["id"] for s in scenarios]
    assert "gaokao" in ids
    assert "startup" in ids
