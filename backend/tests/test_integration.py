"""集成测试 — 验证新模块协同工作"""

import pytest
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from backend.config.settings import AppConfig, LLMProviderConfig
from backend.core.event_bus import EventBus
from backend.core.simulation import SimulationEngine
from backend.llm.base import LLMResponse
from backend.llm.registry import LLMRegistry
from backend.llm.cache import SemanticCache


# 导入 Provider 以触发注册
import backend.llm.providers.rule_based  # noqa: F401


class TestEventBus:
    """测试事件总线"""

    @pytest.mark.asyncio
    async def test_event_emit(self):
        """测试事件触发"""
        bus = EventBus()
        received = []

        async def handler(data):
            received.append(data)

        bus.on("test_event", handler)
        await bus.emit("test_event", {"value": 42})

        assert len(received) == 1
        assert received[0]["value"] == 42

    @pytest.mark.asyncio
    async def test_multiple_handlers(self):
        """测试多个处理器"""
        bus = EventBus()
        results = []

        async def handler1(data):
            results.append("h1")

        async def handler2(data):
            results.append("h2")

        bus.on("test", handler1)
        bus.on("test", handler2)
        await bus.emit("test")

        assert "h1" in results
        assert "h2" in results

    @pytest.mark.asyncio
    async def test_handler_error_isolation(self):
        """测试处理器错误隔离"""
        bus = EventBus()
        results = []

        async def bad_handler(data):
            raise ValueError("Oops")

        async def good_handler(data):
            results.append("ok")

        bus.on("test", bad_handler)
        bus.on("test", good_handler)
        await bus.emit("test")

        assert results == ["ok"]  # 好的处理器仍然执行


class TestSimulationEngine:
    """测试仿真引擎"""

    def test_engine_initialization(self):
        """测试引擎初始化"""
        llm = LLMRegistry.get("rule_based")()
        bus = EventBus()
        engine = SimulationEngine(
            llm=llm,
            event_bus=bus,
            output_dir=Path("/tmp/test_output"),
        )

        assert not engine.is_running
        assert engine.current_day == 0

    @pytest.mark.asyncio
    async def test_engine_day_complete_event(self):
        """测试一天完成事件"""
        llm = LLMRegistry.get("rule_based")()
        bus = EventBus()
        engine = SimulationEngine(
            llm=llm,
            event_bus=bus,
            output_dir=Path("/tmp/test_output"),
        )

        day_data = []

        async def on_day(data):
            day_data.append(data)

        bus.on("day_complete", on_day)

        # 创建模拟 Agent
        mock_agent = MagicMock()
        mock_agent.id = "test_001"
        mock_agent.name = "Test"
        mock_agent.custom_data_pool = {"score": 500, "mood": 0.5, "anxiety_level": 0.5}
        mock_agent.profile = {"name": "Test"}
        mock_agent.study_block = MagicMock()
        mock_agent.study_block.build_prompt.return_value = "test prompt"
        mock_agent.study_block.update_from_decision = MagicMock()
        mock_agent.study_block._fallback_decision.return_value = "fallback"

        # 创建模拟环境
        mock_env = MagicMock()
        mock_env.get_exam_label.return_value = None
        mock_env.apply_rest_effects = MagicMock()
        mock_env.get_context = AsyncMock(return_value="test context")
        mock_env.roll_events = MagicMock()
        mock_env.total_days = 365

        # 运行一天
        rows = await engine.run_day(
            agents=[mock_agent],
            env=mock_env,
            day=1,
            daily_history=[],
        )

        assert len(rows) == 1
        assert rows[0]["agent_id"] == "test_001"
        assert len(day_data) == 1


class TestConfigIntegration:
    """测试配置集成"""

    def test_config_creation(self):
        """测试配置创建"""
        config = AppConfig()

        assert config.llm.provider == "openai"
        assert config.simulation.start_day == 0
        assert config.simulation.end_day == 365

    def test_config_to_yaml(self):
        """测试配置转 YAML"""
        config = AppConfig()
        yaml_dict = config.to_yaml_dict()

        assert "llm_request" in yaml_dict
        assert "run" in yaml_dict
        assert yaml_dict["llm_request"]["request_type"] == "openai"

    def test_config_validation(self):
        """测试配置验证"""
        # 有效配置
        config = AppConfig(
            llm=LLMProviderConfig(
                api_key="test",
                base_url="http://test.com",
                model="test-model",
                temperature=0.7,
            )
        )
        assert config.llm.temperature == 0.7

        # 无效温度
        with pytest.raises(Exception):
            AppConfig(
                llm=LLMProviderConfig(temperature=3.0)  # 超出范围
            )
