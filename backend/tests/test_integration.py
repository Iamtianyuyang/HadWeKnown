"""集成测试 — 验证新模块协同工作"""

import asyncio

import pytest

from v1.simulation.event_bus import EventBus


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
