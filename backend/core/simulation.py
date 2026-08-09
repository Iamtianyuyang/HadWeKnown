"""仿真引擎核心 — 从 simulation_service 拆分

纯仿真逻辑，不依赖 FastAPI。
通过 EventBus 发送事件，解耦 WebSocket 等基础设施。
"""

from __future__ import annotations

import asyncio
import logging
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from backend.core.event_bus import EventBus
from backend.llm.base import BaseLLM

logger = logging.getLogger(__name__)



def _fallback_decision(agent, context):
    """LLM 失败时的兜底决策（对齐 v1 StudyBlock 的容错路径）。"""
    from v1.blocks.decision_schema import Decision
    return Decision.from_json(
        "", profile=agent.profile, pool=agent.custom_data_pool, context=context
    )


def _decision_text(decision) -> str:
    """将 Decision 或 str 统一为可展示/可序列化文本。"""
    from v1.blocks.decision_schema import Decision
    if isinstance(decision, Decision):
        return decision.to_json()
    return str(decision or "").strip()


class SimulationEngine:
    """仿真引擎核心

    职责：
    - 执行每日仿真循环
    - 管理 Agent 决策
    - 应用环境事件
    - 通过 EventBus 广播状态更新

    不负责：
    - HTTP/WebSocket 通信（由 router 处理）
    - 会话持久化（由 SessionService 处理）
    - 配置管理（由 AppConfig 处理）
    """

    def __init__(
        self,
        llm: BaseLLM,
        event_bus: EventBus,
        output_dir: Path,
        rng_seed: Optional[int] = None,
    ):
        self.llm = llm
        self.event_bus = event_bus
        self.output_dir = output_dir
        self._rng = random.Random(rng_seed)

        # 运行状态
        self._running = False
        self._paused = False
        self._current_day = 0
        self._total_days = 0
        self._timeline = "A"

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_paused(self) -> bool:
        return self._paused

    @property
    def current_day(self) -> int:
        return self._current_day

    @property
    def timeline(self) -> str:
        return self._timeline

    async def run_day(
        self,
        agents: list,
        env: Any,
        day: int,
        daily_history: list,
        request_interval: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """执行一天的仿真

        Args:
            agents: StudentAgent 列表
            env: HighSchoolEnvironment 实例
            day: 当前天数
            daily_history: 历史记录
            request_interval: 请求间隔（秒）

        Returns:
            当天所有 Agent 的结果列表
        """
        self._current_day = day
        exam_label = env.get_exam_label(day)
        day_rows = []

        # 1. 为所有 Agent 准备 context
        agent_contexts = []
        for agent in agents:
            env.apply_rest_effects(agent.custom_data_pool, day, profile=agent.profile)
            recent_scores = [d["score"] for d in daily_history if d["agent_id"] == agent.id][-30:]
            context = await env.get_context(
                agent.id,
                day=day,
                recent_scores=recent_scores,
                profile=agent.profile,
                agent_pool=agent.custom_data_pool,
            )
            agent_contexts.append((agent, context))

        # 2. 批量执行 LLM 决策
        BATCH_SIZE = 10
        for batch_start in range(0, len(agent_contexts), BATCH_SIZE):
            batch = agent_contexts[batch_start:batch_start + BATCH_SIZE]

            # 构建 prompts
            prompts = []
            for agent, context in batch:
                prompt = agent.study_block.build_prompt(context)
                prompts.append(prompt)

            # 调用 LLM
            try:
                responses = await self.llm.acompletion_batch(prompts)
                decisions = [r.content for r in responses]
            except Exception as e:
                logger.error(f"LLM batch failed: {e}")
                # 回退到默认决策
                decisions = [
                    _fallback_decision(agent, context)
                    for agent, context in batch
                ]

            # 应用决策
            for idx, (agent, context) in enumerate(batch):
                decision = decisions[idx] if idx < len(decisions) else ""
                agent.study_block.update_from_decision(decision, context)

                # 构建结果行
                row = self._build_result_row(agent, day, decision, exam_label, env)
                day_rows.append(row)

                # 请求间隔
                if request_interval > 0:
                    await asyncio.sleep(request_interval)

        # 3. 应用随机事件
        for agent in agents:
            env.roll_events(
                agent.custom_data_pool,
                self._rng,
                day,
                days_until=max(0, env.total_days - day),
            )

        # 4. 广播事件
        await self.event_bus.emit("day_complete", {
            "day": day,
            "timeline": self._timeline,
            "rows": day_rows,
        })

        return day_rows

    def _build_result_row(
        self,
        agent: Any,
        day: int,
        decision: str,
        exam_label: Optional[str],
        env: Any,
    ) -> Dict[str, Any]:
        """构建单个 Agent 的结果行"""
        exam_score = None
        if exam_label is not None:
            exam_score = env.simulate_exam_score(
                agent.custom_data_pool,
                day,
                profile=agent.profile,
                subject_manager=agent.subject_manager if hasattr(agent, "subject_manager") else None,
            )

        subject_scores = None
        if hasattr(agent, "subject_manager"):
            subject_scores = agent.subject_manager.to_dict()

        return {
            "day": day,
            "agent_id": agent.id,
            "name": agent.name,
            "decision": _decision_text(decision),
            "daily_score": round(float(agent.custom_data_pool.get("score", 0)), 2),
            "score": round(float(agent.custom_data_pool.get("score", 0)), 2),
            "mood": round(float(agent.custom_data_pool.get("mood", 0.5)), 4),
            "anxiety_level": round(float(agent.custom_data_pool.get("anxiety_level", 0.5)), 4),
            "sleep_hours": round(float(agent.custom_data_pool.get("sleep_hours", 6.5)), 2),
            "study_hours": round(float(agent.custom_data_pool.get("study_hours", 8)), 2),
            "exam_label": exam_label,
            "exam_score": exam_score,
            "subject_scores": subject_scores,
        }

    def pause(self) -> None:
        """暂停仿真"""
        self._paused = True

    def resume(self) -> None:
        """恢复仿真"""
        self._paused = False

    def stop(self) -> None:
        """停止仿真"""
        self._running = False
        self._paused = False
