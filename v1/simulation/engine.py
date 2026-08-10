"""仿真引擎 — 唯一的每日循环实现（v1 无 FastAPI 依赖）。

统一了此前三份实现：
- backend/services/simulation_service.py::_run_timeline（Web：暂停/单步/重试/广播）
- v1/simulation/run.py::_run_timeline（CLI：完整行字段/教师事件/打印）
- backend/core/simulation.py::SimulationEngine（死代码）

职责：
- 每日循环：暂停/单步/停止、context 准备、决策执行（并发/批处理）、
  快照回滚重试、结果行构建（唯一实现）、同伴互动、教师自动事件
- 通过 EventBus 发出事件，由调用方订阅副作用（广播/落盘/日志/打印）

不负责：
- WebSocket/HTTP 通信、文件持久化、日志面板 —— 全部由事件 handler 完成
"""

from __future__ import annotations

import asyncio
import copy
import logging
import random
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

from v1.simulation.event_bus import (
    EventBus,
    AGENT_RETRYING,
    AGENT_UPDATED,
    DAY_COMPLETED,
    DAY_STARTED,
    TIMELINE_COMPLETED,
)


class NoopController:
    """无控制语义的控制器（CLI 使用）：不暂停、不停止、无延迟。"""

    pause_flag = False
    step_once_budget = 0
    stop_requested = False
    delay = 0.0


def _decision_text(decision: Any) -> str:
    """将 Decision 或 str 统一为可展示/可序列化文本。"""
    from v1.blocks.decision_schema import Decision

    if isinstance(decision, Decision):
        return decision.to_json()
    return str(decision or "").strip()


def _fallback_decision(agent: Any, context: str) -> Any:
    """LLM 失败时的兜底决策。"""
    from v1.blocks.decision_schema import Decision

    return Decision.from_json(
        "", profile=agent.profile, pool=agent.custom_data_pool, context=context
    )


def _snapshot_agent_runtime(agent: Any) -> dict[str, Any]:
    """深拷贝 agent 运行时状态，用于失败回滚。"""
    return {
        "custom_data_pool": copy.deepcopy(agent.custom_data_pool),
        "subject_manager": copy.deepcopy(getattr(agent, "subject_manager", None)),
        "memory": copy.deepcopy(getattr(agent, "memory", None)),
        "relationship_manager": copy.deepcopy(getattr(agent, "relationship_manager", None)),
    }


def _restore_agent_runtime(agent: Any, snapshot: dict[str, Any]) -> None:
    """恢复 agent 运行时状态。"""
    agent.custom_data_pool = copy.deepcopy(snapshot["custom_data_pool"])
    if "subject_manager" in snapshot:
        agent.subject_manager = copy.deepcopy(snapshot["subject_manager"])
    if "memory" in snapshot:
        agent.memory = copy.deepcopy(snapshot["memory"])
    if "relationship_manager" in snapshot:
        agent.relationship_manager = copy.deepcopy(snapshot["relationship_manager"])


def _entertainment_activity(decision: str) -> str:
    """将决策文本归类为娱乐/学习活动标签（前端展示用）。"""
    text = (decision or "").strip()
    if not text:
        return "未记录"
    keywords = {
        "课堂发呆": ["发呆", "走神", "开小差", "胡思乱想", "分心", "没听", "没学", "荒废", "乱画", "涂鸦"],
        "课堂睡觉": ["课上睡觉", "课堂睡觉", "趴桌子", "假睡"],
        "课堂听音乐": ["听音乐", "戴耳机", "耳机"],
        "课堂看小说": ["看小说", "漫画", "课本里"],
        "课堂传纸条": ["传纸条", "邻座", "小声讨论"],
        "课堂玩手机": ["玩手机", "刷手机", "抽屉里", "书本下", "查题"],
        "旅游出行": ["旅游", "旅行", "出去玩", "去玩", "逛街", "爬山", "公园", "出游", "度假", "参观"],
        "游戏娱乐": ["游戏", "打游戏", "玩游戏", "手游", "电脑游戏"],
        "视频娱乐": ["刷视频", "追剧", "看电影", "看剧", "综艺", "短视频"],
        "阅读娱乐": ["看小说", "漫画", "课外书"],
        "体育运动": ["跑步", "运动", "打球", "健身", "篮球", "足球", "羽毛球", "游泳", "骑车", "跑操"],
        "社交活动": ["聊天", "同学", "朋友", "社交", "聚会", "聚餐", "打电话", "视频", "约会", "早恋"],
        "休息恢复": ["休息", "睡觉", "午休", "早睡", "睡眠", "躺平", "补觉", "散步", "校园散步", "什么也不做"],
        "课堂学习": ["听课", "上课", "听讲", "课堂", "老师", "问老师", "提问"],
        "自习复习": ["自习", "复习", "刷题", "做题", "练习", "错题", "巩固", "看书", "整理笔记", "专项", "复盘"],
    }
    for label, words in keywords.items():
        if any(w in text for w in words):
            return label
    return "学习复盘"


class SimulationEngine:
    """仿真引擎核心

    用法:
        engine = SimulationEngine(env=env, event_bus=bus, controller=ctrl, rng_seed=42)
        payload = await engine.run_timeline(agents, timeline="A", start_day=0, end_day=10)
    """

    def __init__(
        self,
        *,
        env: Any,
        event_bus: EventBus,
        controller: Any = None,
        rng_seed: Optional[int] = None,
    ) -> None:
        self.env = env
        self.event_bus = event_bus
        self.controller = controller if controller is not None else NoopController()
        self.rng_seed = rng_seed
        self._rng = random.Random(rng_seed)

    async def run_timeline(
        self,
        agents: list,
        *,
        timeline: str,
        start_day: int,
        end_day: int,
        request_interval_seconds: float = 0.0,
        llm_max_concurrency: int = 1,
        llm_enable_batch: bool = False,
        llm_batch_size: int = 4,
        snapshot_callback: Optional[Callable[[int, list], Awaitable[None]]] = None,
        rewind_day: int = 180,
        enable_relationships: bool = False,
    ) -> dict[str, Any]:
        """执行一条时间线。

        Args:
            agents: StudentAgent 列表
            timeline: "A" / "B"
            start_day / end_day: 起止天数（含端点）
            request_interval_seconds: 每个 agent 决策后的等待秒数
            llm_max_concurrency: 并发决策数
            llm_enable_batch: 使用 llm.acompletion_batch（若 provider 支持）
            llm_batch_size: 批大小
            snapshot_callback: 每天开始时调用（用于 rewind 日保存快照）

        Returns:
            payload: {timeline, start_day, end_day, steps, daily, final, teacher_events}
        """
        daily: list[dict[str, Any]] = []
        teacher_events: list[dict[str, Any]] = []
        previous_daily_score: dict[str, float] = {
            a.id: float(a.custom_data_pool.get("score", 0.0)) for a in agents
        }

        # 固定全局 random 种子：random_events 等模块使用全局 random，
        # 不 seed 会导致同 rng_seed 下运行结果不可复现（复现性承诺见 README）。
        if self.rng_seed is not None:
            random.seed(self.rng_seed)

        # 关系系统（可选启用：初始化关系网并注入 agent）
        # 若 agent 已有关联管理器（如 B 线从 A 线快照恢复），保留不重置
        if enable_relationships and not any(
            getattr(a, "relationship_manager", None) is not None for a in agents
        ):
            from v1.simulation.relationship import initialize_relationships
            managers = initialize_relationships(agents, rng_seed=self.rng_seed)
            for agent in agents:
                agent.relationship_manager = managers[agent.id]

        for day in range(start_day, end_day + 1):
            # === 暂停 / 单步控制 ===
            while self.controller.pause_flag and self.controller.step_once_budget <= 0:
                await asyncio.sleep(0.2)
            single_step_mode = False
            if self.controller.pause_flag and self.controller.step_once_budget > 0:
                self.controller.step_once_budget -= 1
                single_step_mode = True

            if snapshot_callback is not None:
                await snapshot_callback(day, agents)

            exam_label = self.env.get_exam_label(day)
            rest_type = self.env.get_rest_type(day)
            await self.event_bus.emit(DAY_STARTED, {
                "timeline": timeline,
                "day": day,
                "exam_label": exam_label,
                "rest_type": rest_type,
            })

            # === 为所有 agent 准备 context ===
            agent_contexts: list[tuple[Any, str]] = []
            for agent in agents:
                self.env.apply_rest_effects(agent.custom_data_pool, day, profile=agent.profile)
                recent_scores = [d["score"] for d in daily if d["agent_id"] == agent.id][-30:]
                context = await self.env.get_context(
                    agent.id,
                    day=day,
                    recent_scores=recent_scores,
                    profile=agent.profile,
                    agent_pool=agent.custom_data_pool,
                )
                agent_contexts.append((agent, context))

            # === 决策执行 ===
            day_rows: list[dict[str, Any]] = []
            retry_candidates: list[dict[str, Any]] = []

            async def _simulate_one(agent: Any, context: str) -> dict[str, Any]:
                previous_score = previous_daily_score.get(
                    agent.id, float(agent.custom_data_pool["score"])
                )
                snapshot = _snapshot_agent_runtime(agent)
                try:
                    decision = await agent.run(context)
                    row = self._build_row(agent, decision, day, exam_label, previous_score)
                    return {"kind": "result", "agent": agent, "row": row}
                except asyncio.CancelledError:
                    if self.controller.stop_requested:
                        raise
                    _restore_agent_runtime(agent, snapshot)
                    return {
                        "kind": "retry", "agent": agent, "context": context,
                        "snapshot": snapshot, "previous_score": previous_score,
                        "error": "请求被取消",
                    }
                except Exception as exc:
                    _restore_agent_runtime(agent, snapshot)
                    return {
                        "kind": "retry", "agent": agent, "context": context,
                        "snapshot": snapshot, "previous_score": previous_score,
                        "error": str(exc),
                    }

            async def _emit_agent_updated(agent: Any, row: dict[str, Any]) -> None:
                await self.event_bus.emit(AGENT_UPDATED, {
                    "timeline": timeline,
                    "day": day,
                    "agent_id": agent.id,
                    "row": row,
                    "agents_done": len(day_rows),
                    "agents_total": len(agents),
                })

            if llm_enable_batch and len(agent_contexts) > 1 and hasattr(
                agents[0].llm, "acompletion_batch"
            ):
                # 批处理模式：先收集全部决策，再逐个应用（保持确定性顺序）
                all_decisions: list[Any] = []
                for i in range(0, len(agent_contexts), max(2, int(llm_batch_size))):
                    batch = agent_contexts[i:i + max(2, int(llm_batch_size))]
                    prompts = [agent.study_block.build_prompt(context) for agent, context in batch]
                    try:
                        responses = await agents[0].llm.acompletion_batch(prompts)
                    except Exception as exc:
                        self._push_retry_log(timeline, day, batch, exc)
                        # 批量失败：逐 agent 发重试事件（进入 Web 日志面板/状态标记）
                        for batch_agent, _ in batch:
                            await self.event_bus.emit(AGENT_RETRYING, {
                                "timeline": timeline,
                                "day": day,
                                "agent_id": batch_agent.id,
                                "reason": f"batch 请求失败: {exc}",
                            })
                        responses = [None] * len(batch)
                    all_decisions.extend(responses)

                for idx, (agent, context) in enumerate(agent_contexts):
                    decision = all_decisions[idx] if idx < len(all_decisions) else None
                    if decision is None or not str(decision or "").strip():
                        # 批处理失败项：走单发重试
                        result = await _simulate_one(agent, context)
                        if result["kind"] == "result":
                            day_rows.append(result["row"])
                            await _emit_agent_updated(agent, result["row"])
                        else:
                            retry_candidates.append(result)
                        continue
                    agent.study_block.update_from_decision(decision, context)
                    previous_score = previous_daily_score.get(
                        agent.id, float(agent.custom_data_pool["score"])
                    )
                    row = self._build_row(agent, decision, day, exam_label, previous_score)
                    day_rows.append(row)
                    await _emit_agent_updated(agent, row)
            else:
                # 并发模式：信号量限流，流式上报完成顺序
                semaphore = asyncio.Semaphore(max(1, int(llm_max_concurrency)))

                async def _run_limited(agent: Any, context: str) -> dict[str, Any]:
                    async with semaphore:
                        return await _simulate_one(agent, context)

                tasks = [asyncio.create_task(_run_limited(agent, context)) for agent, context in agent_contexts]
                try:
                    for task_result in asyncio.as_completed(tasks):
                        payload = await task_result
                        if payload["kind"] == "result":
                            day_rows.append(payload["row"])
                            await _emit_agent_updated(payload["agent"], payload["row"])
                        else:
                            retry_candidates.append(payload)
                            await self.event_bus.emit(AGENT_RETRYING, {
                                "timeline": timeline,
                                "day": day,
                                "agent_id": payload["agent"].id,
                                "reason": payload["error"],
                            })
                except BaseException:
                    for t in tasks:
                        if not t.done():
                            t.cancel()
                    raise

            # === 重试失败项（按 agent 顺序，保持确定性） ===
            for retry in sorted(retry_candidates, key=lambda r: r["agent"].id):
                agent = retry["agent"]
                _restore_agent_runtime(agent, retry["snapshot"])
                try:
                    decision = await agent.run(retry["context"])
                    row = self._build_row(agent, decision, day, exam_label, retry["previous_score"])
                    row["retried"] = True
                    day_rows.append(row)
                    await _emit_agent_updated(agent, row)
                except asyncio.CancelledError:
                    if self.controller.stop_requested:
                        raise
                    row = await self._apply_fallback(agent, retry["context"], day, exam_label,
                                                     retry["previous_score"])
                    row["retried"] = True
                    row["retry_fallback"] = True
                    day_rows.append(row)
                    await _emit_agent_updated(agent, row)
                except Exception as exc:
                    row = await self._apply_fallback(agent, retry["context"], day, exam_label,
                                                     retry["previous_score"])
                    row["retried"] = True
                    row["retry_fallback"] = True
                    day_rows.append(row)
                    await _emit_agent_updated(agent, row)

            # === 同伴互动 + 请求间隔（按 agent 顺序，确定性 rng 序列） ===
            peer_interactions_count = 0
            row_by_agent = {r["agent_id"]: r for r in day_rows}
            for agent in agents:
                row = row_by_agent.get(agent.id)
                if row is None:
                    continue
                daily.append(row)
                # 更新当日基线（score_delta = 当日变化；此前从未更新，
                # delta 恒等于"累计变化"，前端"当日涨跌"显示错误）
                previous_daily_score[agent.id] = float(row["daily_score"])
                if self._rng.random() < self.env.peer_interaction_probability and len(agents) > 1:
                    peer = self._rng.choice([a for a in agents if a.id != agent.id])
                    await agent.interact_with_peer(peer)
                    peer_interactions_count += 1
                    # 关系系统：互动加深关系（双向）
                    if (
                        enable_relationships
                        and agent.relationship_manager is not None
                        and peer.relationship_manager is not None
                    ):
                        agent.relationship_manager.update_relationship(
                            peer.id, delta=0.02, reason="peer_interaction"
                        )
                        peer.relationship_manager.update_relationship(
                            agent.id, delta=0.02, reason="peer_interaction"
                        )
                if request_interval_seconds > 0:
                    await asyncio.sleep(request_interval_seconds)

            # === 教师自动事件（全班平均情绪过低时） ===
            if day > 0 and day_rows:
                from v1.teacher.interaction import build_teacher_interaction
                avg_mood = round(
                    sum(float(r["mood"]) for r in day_rows) / max(len(day_rows), 1), 3
                )
                if avg_mood < 0.42:
                    teacher_events.append(build_teacher_interaction(
                        day=day,
                        timeline=timeline,
                        source="llm_teacher",
                        scope="class",
                        teacher_role="班主任",
                        target_agent_ids=[],
                        message="别急着自乱阵脚，先把今天的错题整理出来。",
                        intent="安抚",
                        tone="坚定",
                    ))

            self.env.advance()
            await self.event_bus.emit(DAY_COMPLETED, {
                "timeline": timeline,
                "day": day,
                "rows": day_rows,
                "single_step_mode": single_step_mode,
                "peer_interactions_count": peer_interactions_count,
            })

            await asyncio.sleep(self.controller.delay)
            if single_step_mode and day < end_day:
                self.controller.pause_flag = True

        # === 最终汇总 ===
        final = self._build_final(agents, daily, rewind_day=rewind_day)
        payload = {
            "timeline": timeline,
            "start_day": start_day,
            "end_day": end_day,
            "steps": end_day - start_day + 1,
            "daily": daily,
            "final": final,
            "teacher_events": teacher_events,
        }
        await self.event_bus.emit(TIMELINE_COMPLETED, {
            "timeline": timeline,
            "payload": payload,
        })
        return payload

    # === 结果行构建（唯一实现，融合 CLI 完整字段 + Web 展示字段） ===

    def _build_row(
        self,
        agent: Any,
        decision: Any,
        day: int,
        exam_label: Optional[str],
        previous_score: float,
    ) -> dict[str, Any]:
        exam_score = None
        if exam_label is not None:
            exam_score = self.env.simulate_exam_score(
                agent.custom_data_pool, day, profile=agent.profile
            )

        current_score = float(agent.custom_data_pool["score"])
        delta = round(current_score - previous_score, 2)

        decision_text = _decision_text(decision)

        subject_scores = None
        weak_subjects = None
        if hasattr(agent, "subject_manager") and agent.subject_manager:
            subject_scores = agent.subject_manager.to_dict()
            weak_subjects = agent.subject_manager.get_weak_subjects()

        cheating_result = None
        emotional_valence = None
        if exam_label is not None and hasattr(self.env, "exam_events"):
            che = self.env.exam_events.check_cheating(
                agent.profile, agent.custom_data_pool, exam_label, "total"
            )
            if che.cheat_type is not None:
                cheating_result = {
                    "cheat_type": che.cheat_type,
                    "was_caught": che.was_caught,
                    "score_bonus": round(che.score_bonus, 1),
                }
        if hasattr(agent.memory, "emotional_index"):
            vals = [e.emotional_valence for e in agent.memory.window[-5:]]
            emotional_valence = round(sum(vals) / max(len(vals), 1), 3)

        # primary_action 字段（Decision 对象专用；str 决策时置空）
        primary_action_type = primary_action_method = primary_action_subject = None
        future_memory_referenced = False
        try:
            from v1.blocks.decision_schema import Decision
            if isinstance(decision, Decision):
                primary_action_type = decision.primary_action.type
                primary_action_method = decision.primary_action.method
                primary_action_subject = decision.primary_action.subject
                future_memory_referenced = decision.future_memory_referenced
        except Exception:
            pass

        return {
            "day": day,
            "agent_id": agent.id,
            "name": agent.name,
            "decision": decision_text,
            "primary_action_type": primary_action_type,
            "primary_action_method": primary_action_method,
            "primary_action_subject": primary_action_subject,
            "future_memory_referenced": future_memory_referenced,
            "daily_score": round(current_score, 2),
            "score": round(current_score, 2),
            "score_delta": delta,
            "mood": round(float(agent.custom_data_pool["mood"]), 4),
            "anxiety_level": round(float(agent.custom_data_pool.get("anxiety_level", 0.5)), 4),
            "sleep_hours": round(float(agent.custom_data_pool.get("sleep_hours", 6.5)), 2),
            "study_hours": round(float(agent.custom_data_pool.get("study_hours", 8)), 2),
            "fatigue": round(float(agent.custom_data_pool.get("fatigue", 0.35)), 4),
            "motivation": round(float(agent.custom_data_pool.get("motivation", 0.6)), 4),
            "confidence": round(float(agent.custom_data_pool.get("confidence", 0.55)), 4),
            "discipline_risk": round(float(agent.custom_data_pool.get("discipline_risk", 0.3)), 4),
            "strategy_clarity": round(float(agent.custom_data_pool.get("strategy_clarity", 0.5)), 4),
            "entertainment_activity": _entertainment_activity(decision_text),
            "exam_label": exam_label,
            "exam_score": exam_score,
            "future_memory": agent.custom_data_pool.get("future_memory"),
            "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
            "subject_scores": subject_scores,
            "weak_subjects": weak_subjects,
            "cheating_result": cheating_result,
            "emotional_valence": emotional_valence,
            "exam_difficulty": agent.custom_data_pool.get("exam_difficulty"),
        }

    async def _apply_fallback(
        self,
        agent: Any,
        context: str,
        day: int,
        exam_label: Optional[str],
        previous_score: float,
    ) -> dict[str, Any]:
        """兜底决策并构建结果行（重试仍失败时）。"""
        decision = _fallback_decision(agent, context)
        agent.study_block.update_from_decision(decision, context)
        return self._build_row(agent, decision, day, exam_label, previous_score)

    def _push_retry_log(self, timeline: str, day: int, batch: list, exc: Exception) -> None:
        """批处理失败时的事件日志。"""
        logger.warning(f"[{timeline}] Day {day} batch LLM failed for {len(batch)} agents: {exc}")

    def _build_final(
        self, agents: list, daily: list[dict[str, Any]], rewind_day: int = 180
    ) -> list[dict[str, Any]]:
        """最终汇总（与 CLI 版语义一致）。"""
        final = []
        for agent in agents:
            rows = [r for r in daily if r["agent_id"] == agent.id]
            avg_mood = sum(r["mood"] for r in rows) / len(rows) if rows else 0.0
            exam_rows = [r for r in rows if r.get("exam_score") is not None]
            final_exam_score = exam_rows[-1]["exam_score"] if exam_rows else None
            final.append(
                {
                    "agent_id": agent.id,
                    "name": agent.name,
                    "daily_score": round(float(agent.custom_data_pool["score"]), 2),
                    "score": round(float(agent.custom_data_pool["score"]), 2),
                    "final_exam_score": final_exam_score,
                    "avg_mood": round(avg_mood, 4),
                    "decision_day_rewind": next(
                        (r["decision"] for r in rows if r["day"] == rewind_day), ""
                    ),
                    "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
                    "subject_scores": rows[-1].get("subject_scores") if rows else None,
                    "cheating_result": rows[-1].get("cheating_result") if rows else None,
                }
            )
        return final
