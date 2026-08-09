"""配置模块（backend/config/settings.py）测试。"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.config.settings import (
    AppConfig,
    CacheConfig,
    CircuitBreakerConfig,
    ConcurrencyConfig,
    EnvironmentTuning,
    LLMProviderConfig,
    MemoryConfig,
    RateLimitConfig,
    ScoreModelConfig,
    SimulationConfig,
)


class TestLLMProviderConfig:
    def test_defaults(self):
        cfg = LLMProviderConfig()
        assert cfg.provider == "openai"
        assert cfg.api_key == ""
        assert cfg.base_url == "https://api.deepseek.com/v1"
        assert cfg.model == "deepseek-chat"
        assert cfg.temperature == 0.7
        assert cfg.max_tokens == 512
        assert cfg.timeout == 30.0
        assert cfg.max_retries == 3

    def test_custom_values(self):
        cfg = LLMProviderConfig(provider="rule_based", api_key="abc", model="m", temperature=1.0)
        assert cfg.provider == "rule_based"
        assert cfg.temperature == 1.0

    def test_temperature_out_of_range(self):
        with pytest.raises(ValidationError):
            LLMProviderConfig(temperature=2.5)
        with pytest.raises(ValidationError):
            LLMProviderConfig(temperature=-0.1)

    def test_temperature_boundary(self):
        assert LLMProviderConfig(temperature=0.0).temperature == 0.0
        assert LLMProviderConfig(temperature=2.0).temperature == 2.0

    def test_max_tokens_out_of_range(self):
        with pytest.raises(ValidationError):
            LLMProviderConfig(max_tokens=32)
        with pytest.raises(ValidationError):
            LLMProviderConfig(max_tokens=8192)

    def test_max_retries_out_of_range(self):
        with pytest.raises(ValidationError):
            LLMProviderConfig(max_retries=11)

    def test_timeout_must_be_positive(self):
        with pytest.raises(ValidationError):
            LLMProviderConfig(timeout=0)

    def test_env_var_expansion(self, monkeypatch):
        monkeypatch.setenv("TEST_API_KEY", "env-secret-123")
        cfg = LLMProviderConfig(api_key="${TEST_API_KEY}")
        assert cfg.api_key == "env-secret-123"

    def test_env_var_expansion_missing(self, monkeypatch):
        monkeypatch.delenv("NONEXISTENT_VAR_XYZ", raising=False)
        cfg = LLMProviderConfig(api_key="${NONEXISTENT_VAR_XYZ}")
        assert cfg.api_key == "${NONEXISTENT_VAR_XYZ}"

    def test_no_env_var_unchanged(self):
        cfg = LLMProviderConfig(api_key="plain-key")
        assert cfg.api_key == "plain-key"


class TestSubConfigs:
    def test_rate_limit(self):
        cfg = RateLimitConfig()
        assert cfg.max_tokens == 20
        assert cfg.refill_rate == 5.0
        assert RateLimitConfig(max_tokens=100, refill_rate=10.0).max_tokens == 100

    def test_circuit_breaker(self):
        cfg = CircuitBreakerConfig()
        assert cfg.failure_threshold == 5
        assert cfg.recovery_timeout == 30.0
        with pytest.raises(ValidationError):
            CircuitBreakerConfig(failure_threshold=0)
        with pytest.raises(ValidationError):
            CircuitBreakerConfig(recovery_timeout=-1)

    def test_cache(self):
        cfg = CacheConfig()
        assert cfg.enabled is True
        assert cfg.max_entries == 500
        assert cfg.semantic_key is True
        assert CacheConfig(enabled=False, max_entries=10).max_entries == 10

    def test_concurrency(self):
        cfg = ConcurrencyConfig()
        assert cfg.max_concurrent == 8
        with pytest.raises(ValidationError):
            ConcurrencyConfig(max_concurrent=0)

    def test_environment_tuning(self):
        cfg = EnvironmentTuning()
        assert cfg.peer_interaction_probability == 0.1
        with pytest.raises(ValidationError):
            EnvironmentTuning(peer_interaction_probability=1.5)
        with pytest.raises(ValidationError):
            EnvironmentTuning(family_pressure_interval_days=0)

    def test_score_model(self):
        cfg = ScoreModelConfig()
        assert cfg.score_min == 200.0
        assert cfg.score_max == 750.0
        with pytest.raises(ValidationError):
            ScoreModelConfig(mood_weight=1.5)

    def test_simulation_config(self):
        cfg = SimulationConfig()
        assert cfg.start_date == "2024-08-01"
        assert cfg.end_day == 365
        assert cfg.rewind_day == 180
        assert cfg.rng_seed == 42
        assert cfg.timeline_mode == "both"

    def test_simulation_timeline_mode_validation(self):
        with pytest.raises(ValidationError):
            SimulationConfig(timeline_mode="c")
        assert SimulationConfig(timeline_mode="a").timeline_mode == "a"
        assert SimulationConfig(timeline_mode="b").timeline_mode == "b"

    def test_memory_config(self):
        cfg = MemoryConfig()
        assert cfg.window_size == 30
        assert cfg.decay_factor == 0.95
        with pytest.raises(ValidationError):
            MemoryConfig(decay_factor=1.5)


class TestAppConfig:
    def test_defaults(self):
        cfg = AppConfig()
        assert cfg.llm.provider == "openai"
        assert cfg.simulation.start_day == 0
        assert cfg.simulation.end_day == 365
        assert cfg.environment_tuning.peer_interaction_probability == 0.1
        assert cfg.score_model.score_max == 750.0

    def test_nested_override(self):
        cfg = AppConfig(
            llm=LLMProviderConfig(api_key="k", temperature=0.3),
            simulation=SimulationConfig(end_day=100, rewind_day=50),
        )
        assert cfg.llm.temperature == 0.3
        assert cfg.simulation.end_day == 100
        assert cfg.simulation.rewind_day == 50

    def test_from_yaml_missing_file(self, tmp_path):
        cfg = AppConfig.from_yaml(tmp_path / "nonexistent.yaml")
        assert cfg.llm.provider == "openai"
        assert cfg.simulation.end_day == 365

    def test_from_yaml_full(self, tmp_path):
        yaml_path = tmp_path / "simulation.yaml"
        yaml_path.write_text(
            """\
llm_request:
  request_type: rule_based
  api_key: ${MY_KEY}
  base_url: http://localhost:9999/v1
  model: my-model
  temperature: 0.5
  max_tokens: 1024
  timeout_seconds: 15.0
  max_retries: 1
  rate_limit_max_tokens: 50
  rate_limit_refill_rate: 10.0
  circuit_failure_threshold: 3
  circuit_recovery_timeout: 10.0
  enable_response_cache: false
  cache_max_entries: 100
  cache_semantic_key: false
  enable_concurrency_limit: false
  max_concurrent_requests: 4
run:
  start_date: "2025-01-01"
  start_day: 10
  end_day: 300
  rewind_day: 150
  rng_seed: 7
  request_interval_seconds: 0.5
  timeline_mode: a
environment_tuning:
  peer_interaction_probability: 0.05
score_model:
  score_min: 300.0
  score_max: 700.0
""",
            encoding="utf-8",
        )
        cfg = AppConfig.from_yaml(yaml_path)
        assert cfg.llm.provider == "rule_based"
        assert cfg.llm.model == "my-model"
        assert cfg.llm.temperature == 0.5
        assert cfg.llm.max_tokens == 1024
        assert cfg.llm.timeout == 15.0
        assert cfg.rate_limit.max_tokens == 50
        assert cfg.circuit_breaker.failure_threshold == 3
        assert cfg.cache.enabled is False
        assert cfg.cache.semantic_key is False
        assert cfg.concurrency.enabled is False
        assert cfg.concurrency.max_concurrent == 4
        assert cfg.simulation.start_date == "2025-01-01"
        assert cfg.simulation.start_day == 10
        assert cfg.simulation.end_day == 300
        assert cfg.simulation.rewind_day == 150
        assert cfg.simulation.rng_seed == 7
        assert cfg.simulation.timeline_mode == "a"
        assert cfg.concurrency.request_interval == 0.5
        assert cfg.environment_tuning.peer_interaction_probability == 0.05
        assert cfg.score_model.score_min == 300.0

    def test_from_yaml_env_expansion(self, tmp_path, monkeypatch):
        monkeypatch.setenv("MY_KEY", "expanded-key")
        yaml_path = tmp_path / "simulation.yaml"
        yaml_path.write_text(
            "llm_request:\n  request_type: openai\n  api_key: ${MY_KEY}\n", encoding="utf-8"
        )
        cfg = AppConfig.from_yaml(yaml_path)
        assert cfg.llm.api_key == "expanded-key"

    def test_to_yaml_dict_structure(self):
        cfg = AppConfig()
        data = cfg.to_yaml_dict()
        assert "llm_request" in data
        assert "run" in data
        assert "environment_tuning" in data
        assert "score_model" in data
        assert "memory" in data
        assert data["llm_request"]["request_type"] == "openai"
        assert data["run"]["end_day"] == 365
        assert data["llm_request"]["rate_limit_max_tokens"] == 20
        assert data["llm_request"]["circuit_failure_threshold"] == 5

    def test_to_yaml_roundtrip(self, tmp_path):
        cfg = AppConfig(llm=LLMProviderConfig(temperature=0.4, model="roundtrip-model"))
        yaml_path = tmp_path / "simulation.yaml"
        import yaml

        yaml_path.write_text(
            yaml.safe_dump(cfg.to_yaml_dict(), allow_unicode=True), encoding="utf-8"
        )
        loaded = AppConfig.from_yaml(yaml_path)
        assert loaded.llm.model == "roundtrip-model"
        assert loaded.llm.temperature == 0.4
