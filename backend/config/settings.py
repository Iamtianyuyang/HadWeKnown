"""应用配置 — 使用 Pydantic 进行验证

所有配置项都有明确的类型和默认值，错误配置会在启动时报错而不是静默失败。
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field, field_validator


class LLMProviderConfig(BaseModel):
    """LLM 提供商配置

    支持任何 OpenAI 兼容的 API（DeepSeek, GLM, Kimi, Qwen 等）
    通过 base_url 切换提供商
    """
    provider: str = Field(default="openai", description="提供商类型: openai, rule_based")
    api_key: str = Field(default="", description="API Key")
    base_url: str = Field(default="https://api.deepseek.com/v1", description="API 基础 URL")
    model: str = Field(default="deepseek-chat", description="模型名称")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=64, le=4096)
    timeout: float = Field(default=30.0, gt=0)
    max_retries: int = Field(default=3, ge=0, le=10)

    @field_validator("api_key")
    @classmethod
    def expand_env_var(cls, v: str) -> str:
        """支持 ${ENV_VAR} 语法"""
        import os
        import re
        pattern = r"\$\{([^}]+)\}"
        match = re.match(pattern, v)
        if match:
            env_var = match.group(1)
            return os.environ.get(env_var, v)
        return v


class RateLimitConfig(BaseModel):
    """速率限制配置"""
    max_tokens: int = Field(default=20, description="令牌桶容量")
    refill_rate: float = Field(default=5.0, description="令牌补充速率/秒")


class CircuitBreakerConfig(BaseModel):
    """熔断器配置"""
    failure_threshold: int = Field(default=5, ge=1, description="连续失败阈值")
    recovery_timeout: float = Field(default=30.0, gt=0, description="恢复等待时间/秒")


class CacheConfig(BaseModel):
    """缓存配置"""
    enabled: bool = Field(default=True)
    max_entries: int = Field(default=500, ge=0)
    semantic_key: bool = Field(default=True, description="使用语义化缓存键")


class ConcurrencyConfig(BaseModel):
    """并发控制配置"""
    enabled: bool = Field(default=True)
    max_concurrent: int = Field(default=8, ge=1, description="最大并发请求数")
    request_interval: float = Field(default=0.0, ge=0, description="请求间隔/秒")


class EnvironmentTuning(BaseModel):
    """环境调优参数"""
    peer_interaction_probability: float = Field(default=0.1, ge=0, le=1)
    breakdown_probability_base: float = Field(default=0.05, ge=0, le=1)
    breakthrough_probability_base: float = Field(default=0.03, ge=0, le=1)
    family_pressure_interval_days: int = Field(default=60, ge=1)
    monthly_exam_interval_days: int = Field(default=30, ge=1)


class ScoreModelConfig(BaseModel):
    """评分模型配置"""
    score_min: float = Field(default=200.0)
    score_max: float = Field(default=750.0)
    daily_noise_sigma: float = Field(default=0.5, ge=0)
    mood_weight: float = Field(default=0.6, ge=0, le=1)
    method_weight: float = Field(default=0.4, ge=0, le=1)
    daily_gain_scale: float = Field(default=0.08, ge=0)
    anxiety_penalty_scale: float = Field(default=0.7, ge=0)
    exam_noise_sigma: float = Field(default=8.0, ge=0)
    exam_mood_bonus_scale: float = Field(default=12.0, ge=0)
    exam_anxiety_penalty_scale: float = Field(default=20.0, ge=0)


class SimulationConfig(BaseModel):
    """仿真运行配置"""
    start_date: str = Field(default="2024-08-01")
    start_day: int = Field(default=0, ge=0)
    end_day: int = Field(default=365, ge=1)
    rewind_day: int = Field(default=180, ge=0)
    rng_seed: Optional[int] = Field(default=42)
    verbose_daily_log: bool = Field(default=True)
    enable_report: bool = Field(default=True)
    enable_figures: bool = Field(default=True)
    timeline_mode: str = Field(default="both", pattern="^(both|a|b)$")


class MemoryConfig(BaseModel):
    """记忆系统配置"""
    window_size: int = Field(default=30, ge=1)
    compression_interval: int = Field(default=30, ge=1)
    decay_factor: float = Field(default=0.95, ge=0, le=1)


class AppConfig(BaseModel):
    """应用总配置"""
    llm: LLMProviderConfig = Field(default_factory=LLMProviderConfig)
    rate_limit: RateLimitConfig = Field(default_factory=RateLimitConfig)
    circuit_breaker: CircuitBreakerConfig = Field(default_factory=CircuitBreakerConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    concurrency: ConcurrencyConfig = Field(default_factory=ConcurrencyConfig)
    environment_tuning: EnvironmentTuning = Field(default_factory=EnvironmentTuning)
    score_model: ScoreModelConfig = Field(default_factory=ScoreModelConfig)
    simulation: SimulationConfig = Field(default_factory=SimulationConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)

    @classmethod
    def from_yaml(cls, path: Path) -> "AppConfig":
        """从 YAML 文件加载配置"""
        if not path.exists():
            return cls()

        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

        # 映射旧格式到新格式
        llm_raw = raw.get("llm_request", {}) or {}
        llm_config = LLMProviderConfig(
            provider=llm_raw.get("request_type", "openai"),
            api_key=llm_raw.get("api_key", ""),
            base_url=llm_raw.get("base_url", "https://api.deepseek.com/v1"),
            model=llm_raw.get("model", "deepseek-chat"),
            temperature=llm_raw.get("temperature", 0.7),
            max_tokens=llm_raw.get("max_tokens", 512),
            timeout=llm_raw.get("timeout_seconds", 30.0),
            max_retries=llm_raw.get("max_retries", 3),
        )

        run_raw = raw.get("run", {}) or {}
        sim_config = SimulationConfig(
            start_date=run_raw.get("start_date", "2024-08-01"),
            start_day=run_raw.get("start_day", 0),
            end_day=run_raw.get("end_day", 365),
            rewind_day=run_raw.get("rewind_day", 180),
            rng_seed=run_raw.get("rng_seed"),
            verbose_daily_log=run_raw.get("verbose_daily_log", True),
            enable_report=run_raw.get("enable_report", True),
            enable_figures=run_raw.get("enable_figures", True),
            timeline_mode=run_raw.get("timeline_mode", "both"),
        )

        return cls(
            llm=llm_config,
            rate_limit=RateLimitConfig(
                max_tokens=llm_raw.get("rate_limit_max_tokens", 20),
                refill_rate=llm_raw.get("rate_limit_refill_rate", 5.0),
            ),
            circuit_breaker=CircuitBreakerConfig(
                failure_threshold=llm_raw.get("circuit_failure_threshold", 5),
                recovery_timeout=llm_raw.get("circuit_recovery_timeout", 30.0),
            ),
            cache=CacheConfig(
                enabled=llm_raw.get("enable_response_cache", True),
                max_entries=llm_raw.get("cache_max_entries", 500),
                semantic_key=llm_raw.get("cache_semantic_key", True),
            ),
            concurrency=ConcurrencyConfig(
                enabled=llm_raw.get("enable_concurrency_limit", True),
                max_concurrent=llm_raw.get("max_concurrent_requests", 8),
                request_interval=run_raw.get("request_interval_seconds", 0.0),
            ),
            environment_tuning=EnvironmentTuning(**(raw.get("environment_tuning", {}) or {})),
            score_model=ScoreModelConfig(**(raw.get("score_model", {}) or {})),
            simulation=sim_config,
            memory=MemoryConfig(**(raw.get("memory", {}) or {})),
        )

    def to_yaml_dict(self) -> dict:
        """转换为 YAML 兼容的字典格式"""
        return {
            "llm_request": {
                "request_type": self.llm.provider,
                "api_key": self.llm.api_key,
                "base_url": self.llm.base_url,
                "model": self.llm.model,
                "temperature": self.llm.temperature,
                "max_tokens": self.llm.max_tokens,
                "timeout_seconds": self.llm.timeout,
                "max_retries": self.llm.max_retries,
                "rate_limit_max_tokens": self.rate_limit.max_tokens,
                "rate_limit_refill_rate": self.rate_limit.refill_rate,
                "circuit_failure_threshold": self.circuit_breaker.failure_threshold,
                "circuit_recovery_timeout": self.circuit_breaker.recovery_timeout,
                "enable_response_cache": self.cache.enabled,
                "cache_max_entries": self.cache.max_entries,
                "cache_semantic_key": self.cache.semantic_key,
                "enable_concurrency_limit": self.concurrency.enabled,
                "max_concurrent_requests": self.concurrency.max_concurrent,
            },
            "run": {
                "start_date": self.simulation.start_date,
                "start_day": self.simulation.start_day,
                "end_day": self.simulation.end_day,
                "rewind_day": self.simulation.rewind_day,
                "rng_seed": self.simulation.rng_seed,
                "request_interval_seconds": self.concurrency.request_interval,
                "verbose_daily_log": self.simulation.verbose_daily_log,
                "enable_report": self.simulation.enable_report,
                "enable_figures": self.simulation.enable_figures,
                "timeline_mode": self.simulation.timeline_mode,
            },
            "environment_tuning": self.environment_tuning.model_dump(),
            "score_model": self.score_model.model_dump(),
            "memory": self.memory.model_dump(),
        }
