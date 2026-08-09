"""ScenarioGenerator (AI 辅助构建情景) 单元测试。"""

import asyncio
import json

import pytest

from v1.scenarios.config import ScenarioConfig
from v1.scenarios.generator_v2 import EXAMPLE_OUTPUT, ScenarioGenerator


class StubLLM:
    """Stub LLM that returns the example ScenarioConfig JSON."""
    provider = "stub"
    call_count = 0
    cache_hits = 0

    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1
        return EXAMPLE_OUTPUT


class GarbageLLM:
    """Stub LLM that returns garbage, forcing fallback."""
    provider = "garbage"
    call_count = 0

    async def acompletion(self, prompt: str) -> str:
        self.call_count += 1
        return "this is not json at all"


def test_scenario_generator_returns_valid_config():
    gen = ScenarioGenerator(StubLLM())
    config = asyncio.run(gen.generate_config("5人创业团队，从天使轮到 A 轮 365 天"))
    assert isinstance(config, ScenarioConfig)
    assert config.scenario_id == "startup"
    assert config.scenario_category == "startup"
    assert len(config.subjects) == 5
    assert config.milestones.final_milestone_label == "A轮close"
    errors = config.validate()
    assert errors == [], f"Generated config should be valid, got: {errors}"


def test_scenario_generator_handles_garbage_llm():
    gen = ScenarioGenerator(GarbageLLM())
    config = asyncio.run(gen.generate_config("..."))
    # Garbage LLM -> from_json fails -> falls back to build_default (gaokao)
    assert isinstance(config, ScenarioConfig)
    assert config.scenario_id == "gaokao"


def test_scenario_generator_includes_subjects():
    gen = ScenarioGenerator(StubLLM())
    config = asyncio.run(gen.generate_config("..."))
    subject_names = [s.name for s in config.subjects]
    assert "technical_skill" in subject_names
    assert "fundraising" in subject_names


def test_scenario_generator_destination_tiers():
    gen = ScenarioGenerator(StubLLM())
    config = asyncio.run(gen.generate_config("..."))
    tiers = config.memory.destination_tiers
    assert len(tiers) == 4
    assert tiers[0] == (0.85, "独角兽")
    # Verify descending
    for i in range(len(tiers) - 1):
        assert tiers[i][0] > tiers[i + 1][0]


def test_scenario_generator_future_memory_template_has_placeholders():
    gen = ScenarioGenerator(StubLLM())
    config = asyncio.run(gen.generate_config("..."))
    template = config.memory.future_memory_template
    assert "{score}" in template
    assert "{biggest_regret}" in template
    assert "{key_change}" in template
    assert "{rewind_context}" in template


def test_scenario_generator_repair_fills_missing_fields():
    """If LLM returns valid JSON missing some fields, _repair should fill them."""
    class PartialLLM:
        async def acompletion(self, prompt):
            return json.dumps({
                "scenario_id": "test_partial",
                "scenario_name": "测试情景",
                "scenario_category": "career",
                "subjects": [
                    {"name": "skill_a", "display_name": "技能A"},
                    {"name": "skill_b", "display_name": "技能B"},
                    {"name": "skill_c", "display_name": "技能C"},
                ],
                "milestones": {"schedule": {"30": "review", "90": "final"}, "final_milestone_label": "final"},
                "narrative": {"days_until_target": "final"},
                # memory is missing -> should be repaired
            })

    gen = ScenarioGenerator(PartialLLM())
    config = asyncio.run(gen.generate_config("..."))
    assert config.scenario_id == "test_partial"
    assert config.memory.future_memory_template  # filled by repair
    assert config.memory.destination_tiers  # filled by repair
    assert config.time.total_days > 0  # filled by default


def test_scenario_generator_generate_with_agents():
    gen = ScenarioGenerator(StubLLM())
    config, agents = asyncio.run(gen.generate_with_agents("...", agent_count=5))
    assert isinstance(config, ScenarioConfig)
    assert len(agents) == 5
    for agent in agents:
        assert "id" in agent
        assert "name" in agent
        assert "personality" in agent


def test_scenario_generator_prompt_includes_schema():
    gen = ScenarioGenerator(StubLLM())
    prompt = gen._build_prompt("test description")
    assert "ScenarioConfig" in prompt or "scenario_id" in prompt
    assert "test description" in prompt
