"""事件总线 — 解耦仿真引擎与副作用（广播/落盘/日志）。

从 backend/core/event_bus.py 迁移至 v1（引擎层基础设施，保持 v1 无 FastAPI 依赖）。

增强：
- emit 并行执行 handler（asyncio.gather），单个 handler 超时不影响其他
- 事件名使用常量，避免字符串拼写错误
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Awaitable, Callable, Dict, List

logger = logging.getLogger(__name__)

# 事件名常量
DAY_STARTED = "day_started"                    # {timeline, day, exam_label, rest_type}
AGENT_UPDATED = "agent_updated"                # {timeline, day, agent_id, row, agents_done, agents_total}
AGENT_RETRYING = "agent_retrying"              # {timeline, day, agent_id, reason}
DAY_COMPLETED = "day_completed"                # {timeline, day, rows, single_step_mode}
TIMELINE_COMPLETED = "timeline_completed"      # {timeline, payload}

EventHandler = Callable[[Any], Awaitable[None]]


class EventBus:
    """异步事件总线

    用法:
        bus = EventBus()
        bus.on(DAY_COMPLETED, handler)
        await bus.emit(DAY_COMPLETED, {...})
    """

    def __init__(self, handler_timeout: float = 10.0) -> None:
        self._handlers: Dict[str, List[EventHandler]] = {}
        self._handler_timeout = handler_timeout

    def on(self, event: str, handler: EventHandler) -> None:
        """注册事件处理器"""
        if event not in self._handlers:
            self._handlers[event] = []
        self._handlers[event].append(handler)
        logger.debug(f"Registered handler for event '{event}': {handler.__name__}")

    def off(self, event: str, handler: EventHandler) -> None:
        """取消注册事件处理器"""
        if event in self._handlers:
            self._handlers[event] = [h for h in self._handlers[event] if h != handler]

    async def emit(self, event: str, data: Any = None) -> None:
        """触发事件 — 所有 handler 并行执行；单个失败/超时不影响其他。"""
        handlers = self._handlers.get(event, [])
        if not handlers:
            return

        async def _run(handler: EventHandler) -> None:
            try:
                await asyncio.wait_for(handler(data), timeout=self._handler_timeout)
            except asyncio.TimeoutError:
                logger.error(f"Event handler '{handler.__name__}' for '{event}' timed out")
            except Exception as e:
                logger.error(f"Error in event handler '{handler.__name__}' for '{event}': {e}")

        await asyncio.gather(*[_run(h) for h in handlers])

    def has_handlers(self, event: str) -> bool:
        return len(self._handlers.get(event, [])) > 0

    def clear(self) -> None:
        """清除所有处理器"""
        self._handlers.clear()
