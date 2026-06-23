from __future__ import annotations

import asyncio
import copy
import json
import random
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Any

import yaml

from backend.models.schemas import AgentState, DaySummary, DayUpdate
from backend.services.snapshot_service import SnapshotService
from backend.ws.manager import manager
from v1.agents.student_agent import StudentAgent
from v1.simulation.environment import HighSchoolEnvironment
from v1.simulation.run import _build_llm, _load_simulation_config, _resolve_run_params
from v1.simulation.llm import set_log_callback, set_log_context, clear_log_context


@dataclass
class RuntimeConfig:
    start_day: int
    end_day: int
    rewind_day: int
    start_date: str
    request_interval_seconds: float
    rng_seed: int | None


class SimulationService:
    SPEED_DELAY = {"normal": 2.0, "fast": 0.5, "max": 0.0}

    def __init__(self, config_dir: Path, output_dir: Path) -> None:
        self.config_dir = config_dir
        self.output_dir = output_dir
        self.snapshot_service = SnapshotService()

        self.sim_state: dict[str, Any] = {
            "status": "idle",
            "timeline": "A",
            "current_day": 0,
            "total_days": 365,
            "total_agents": 0,
        }
        self.current_speed = "normal"
        self.pause_flag = False
        self.step_once_budget = 0
        self.stop_requested = False
        self.task: asyncio.Task | None = None

        self.agents: list[StudentAgent] = []
        self.llm: Any = None
        self.runtime: RuntimeConfig | None = None

        self.results_store: dict[str, dict[str, list[dict[str, Any]]]] = {"A": {}, "B": {}}
        self.timeline_payloads: dict[str, dict[str, Any]] = {}
        self.latest_day_update: dict[str, Any] | None = None
        self.in_progress_day_update: dict[str, Any] | None = None
        self.regrets: dict[str, dict[str, Any]] = {}
        self.rewind_snapshot_path: Path | None = None
        self.llm_max_concurrency: int = 1
        self.llm_enable_batch: bool = False
        self.llm_batch_size: int = 4
        self.replay_days: dict[str, list[int]] = {"A": [], "B": []}
        self.day_events_index: dict[str, list[dict[str, Any]]] = {"A": [], "B": []}
        self.teacher_interactions: dict[str, list[dict[str, Any]]] = {"A": [], "B": []}
        self.logs: list[dict[str, Any]] = []
        self.log_seq: int = 0
        self.llm_calls_total: int = 0
        self.llm_calls_delta: int = 0

        # Set up log callback for LLM logs
        self._setup_llm_logging()

    def _setup_llm_logging(self) -> None:
        """Set up LLM log callback to forward logs to webui."""
        def _llm_log_callback(entry: dict[str, Any]) -> None:
            # Track LLM calls from log messages
            message_lower = entry.get("message", "").lower()
            if "llm api response received" in message_lower or "response received" in message_lower:
                self.llm_calls_total += 1
                self.llm_calls_delta += 1

            # Forward to webui logs
            self._push_log(
                level=entry.get("level", "info"),
                message=entry.get("message", ""),
                llm_logger=entry.get("logger_name"),
            )

        set_log_callback(_llm_log_callback)

    def _update_llm_log_context(self) -> None:
        """Update LLM log context with current timeline and day."""
        set_log_context(
            timeline=self.sim_state.get("timeline"),
            day=self.sim_state.get("current_day"),
        )

    @staticmethod
    async def _gather_with_limit(coros: list[Any], limit: int) -> list[Any]:
        safe_limit = max(1, int(limit))
        if safe_limit <= 1:
            out: list[Any] = []
            for coro in coros:
                out.append(await coro)
            return out

        semaphore = asyncio.Semaphore(safe_limit)

        async def _runner(coro: Any) -> Any:
            async with semaphore:
                return await coro

        return await asyncio.gather(*[_runner(c) for c in coros])

    @staticmethod
    def _entertainment_activity(decision: str) -> str:
        text = (decision or "").strip()
        if not text:
            return "未记录"
        keywords = {
            # 课堂小动作（低风险）
            "课堂发呆": ["发呆", "走神", "开小差", "胡思乱想", "分心", "没听", "没学", "荒废", "乱画", "涂鸦"],
            "课堂睡觉": ["课上睡觉", "课堂睡觉", "趴桌子", "假睡"],
            "课堂听音乐": ["听音乐", "戴耳机", "耳机"],
            "课堂看小说": ["看小说", "漫画", "课本里"],
            "课堂传纸条": ["传纸条", "邻座", "小声讨论"],
            # 课堂小动作（中风险）
            "课堂玩手机": ["玩手机", "刷手机", "抽屉里", "书本下", "查题"],
            # 娱乐活动
            "旅游出行": ["旅游", "旅行", "出去玩", "去玩", "逛街", "爬山", "公园", "出游", "度假", "参观"],
            "游戏娱乐": ["游戏", "打游戏", "玩游戏", "手游", "电脑游戏"],
            "视频娱乐": ["刷视频", "追剧", "看电影", "看剧", "综艺", "短视频"],
            "阅读娱乐": ["看小说", "漫画", "课外书"],
            "体育运动": ["跑步", "运动", "打球", "健身", "篮球", "足球", "羽毛球", "游泳", "骑车", "跑操"],
            "社交活动": ["聊天", "同学", "朋友", "社交", "聚会", "聚餐", "打电话", "视频", "约会", "早恋"],
            "休息恢复": ["休息", "睡觉", "午休", "早睡", "睡眠", "躺平", "补觉", "散步", "校园散步", "什么也不做"],
            # 学习活动
            "课堂学习": ["听课", "上课", "听讲", "课堂", "老师", "问老师", "提问"],
            "自习复习": ["自习", "复习", "刷题", "做题", "练习", "错题", "巩固", "看书", "整理笔记", "专项", "复盘"],
        }
        # 按顺序匹配，优先匹配更具体的类别
        for label, words in keywords.items():
            if any(w in text for w in words):
                return label
        return "学习复盘"

    @staticmethod
    def _compact_log_message(level: str, message: str) -> str:
        if level != "debug":
            return message
        max_len = 360
        text = message.replace("\n", " ")
        if len(text) <= max_len:
            return text
        return f"{text[:max_len]}...（调试日志已截断）"

    def _push_log(self, level: str, message: str, **extra: Any) -> None:
        self.log_seq += 1
        # Include LLM call stats
        llm_delta = self.llm_calls_delta
        llm_total = self.llm_calls_total
        # Reset delta after pushing log
        self.llm_calls_delta = 0

        entry = {
            "seq": self.log_seq,
            "level": level,
            "message": self._compact_log_message(level, message),
            "timeline": self.sim_state.get("timeline"),
            "day": self.sim_state.get("current_day"),
            "agents": len(self.agents),
            "llm_calls_delta": llm_delta,
            "llm_calls_total": llm_total,
            **extra,
        }
        self.logs.append(entry)
        if len(self.logs) > 1000:
            self.logs = self.logs[-1000:]

    def get_logs(self, since: int = 0, limit: int = 200, include_debug: bool = False) -> dict[str, Any]:
        safe_limit = max(1, min(int(limit), 1000))
        since_int = int(since)
        # 当日志序号被重置（例如 stop 后重新 start）时，旧 since 会大于当前序号。
        # 这种情况下自动回退到从头拉取，避免前端丢失新一轮日志。
        if since_int > self.log_seq:
            since_int = 0
        rows = [
            row for row in self.logs
            if int(row.get("seq", 0)) > since_int and (include_debug or row.get("level") != "debug")
        ]
        if len(rows) > safe_limit:
            rows = rows[-safe_limit:]
        return {"logs": rows, "latest_seq": self.log_seq}

    def load_agents(self, agents_dir: Path) -> list[dict[str, Any]]:
        files = sorted(agents_dir.glob("agent_*.yaml"))
        return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in files]

    def list_agent_states(self) -> list[dict[str, Any]]:
        if self.in_progress_day_update is not None:
            return self.in_progress_day_update.get("agents", [])
        if self.latest_day_update is not None:
            return self.latest_day_update.get("agents", [])
        return self.list_agent_roster()

    def list_agent_roster(self) -> list[dict[str, Any]]:
        return self._build_static_agent_state_rows()

    @staticmethod
    def _filter_fields(rows: list[dict[str, Any]], fields: str | None) -> list[dict[str, Any]]:
        if not fields:
            return rows
        allowed = {field.strip() for field in fields.split(",") if field.strip()}
        if not allowed:
            return rows
        return [{key: value for key, value in row.items() if key in allowed} for row in rows]

    def get_agent_history_rows(
        self,
        agent_id: str,
        timeline: str,
        metrics: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        rows = list(self.results_store.get(timeline, {}).get(agent_id, []))
        if metrics:
            allowed = {"day", "agent_id", "name"}
            allowed.update(part.strip() for part in metrics.split(",") if part.strip())
            rows = [{key: value for key, value in row.items() if key in allowed} for row in rows]
        if limit is not None and limit > 0:
            rows = rows[-limit:]
        return rows

    def get_relationships(self) -> dict[str, Any]:
        """获取所有学生的关系数据"""
        relationships = {}
        for agent in self.agents:
            if hasattr(agent, 'relationship_manager') and agent.relationship_manager:
                relationships[agent.id] = agent.relationship_manager.to_dict()
        return relationships

    def compute_day_summary(
        self,
        agents_data: list[dict[str, Any]],
        timeline: str | None = None,
        day: int | None = None,
    ) -> dict[str, Any]:
        resolved_timeline = timeline or str(self.sim_state.get("timeline", "A"))
        resolved_day = int(day if day is not None else self.sim_state.get("current_day", 0))
        if not agents_data:
            return DaySummary(day=resolved_day, timeline=resolved_timeline).model_dump()

        scores = [float(agent.get("score", 0.0) or 0.0) for agent in agents_data]
        moods = [float(agent.get("mood", 0.0) or 0.0) for agent in agents_data]
        anxieties = [float(agent.get("anxiety_level", 0.0) or 0.0) for agent in agents_data]
        sleep_hours = [float(agent.get("sleep_hours", 0.0) or 0.0) for agent in agents_data]
        study_hours = [float(agent.get("study_hours", 0.0) or 0.0) for agent in agents_data]
        anomaly_count = sum(
            1
            for agent in agents_data
            if agent.get("cheating_result") or float(agent.get("mood", 1.0) or 1.0) < 0.3
        )
        events = [
            event["name"]
            for event in self.day_events_index.get(resolved_timeline, [])
            if int(event.get("day", -1)) == resolved_day
        ]
        return DaySummary(
            day=resolved_day,
            timeline=resolved_timeline,
            avg_score=round(sum(scores) / max(1, len(scores)) * 2) / 2,
            avg_mood=round(sum(moods) / max(1, len(moods)), 2),
            avg_anxiety=round(sum(anxieties) / max(1, len(anxieties)), 2),
            avg_sleep_hours=round(sum(sleep_hours) / max(1, len(sleep_hours)), 1),
            avg_study_hours=round(sum(study_hours) / max(1, len(study_hours)), 1),
            score_spread=round(max(scores) - min(scores), 2),
            min_score=round(min(scores) * 2) / 2,
            max_score=round(max(scores) * 2) / 2,
            anomaly_count=anomaly_count,
            events=events,
        ).model_dump()

    def get_heatmap_data(
        self,
        metric: str = "mood",
        timeline: str = "A",
        start_day: int = 0,
        end_day: int | None = None,
    ) -> dict[str, Any]:
        rows_by_agent = self.results_store.get(timeline, {})
        if end_day is None:
            all_days = [int(row.get("day", 0)) for rows in rows_by_agent.values() for row in rows]
            end_day = max(all_days, default=start_day)

        agents = []
        for agent_id, rows in rows_by_agent.items():
            filtered = [row for row in rows if start_day <= int(row.get("day", 0)) <= end_day]
            if not filtered:
                continue
            agents.append(
                {
                    "id": agent_id,
                    "name": filtered[0].get("name", agent_id),
                    "days": [row.get("day") for row in filtered],
                    "values": [row.get(metric) for row in filtered],
                }
            )
        return {
            "metric": metric,
            "timeline": timeline,
            "start_day": start_day,
            "end_day": end_day,
            "agents": agents,
        }

    def list_events(self) -> list[dict[str, Any]]:
        return [event for timeline_events in self.day_events_index.values() for event in timeline_events]

    def list_teacher_interactions(self, timeline: str | None = None) -> list[dict[str, Any]]:
        key = str(timeline or self.sim_state.get("timeline", "A")).upper()
        if key not in self.teacher_interactions:
            return []
        return list(self.teacher_interactions[key])

    def create_teacher_interaction(self, payload: dict[str, Any]) -> dict[str, Any]:
        from v1.teacher.interaction import build_teacher_interaction
        key = str(self.sim_state.get("timeline", "A")).upper()
        event = build_teacher_interaction(
            day=int(self.sim_state.get("current_day", 0)),
            timeline=key,
            source="user_teacher",
            scope=payload["scope"],
            teacher_role=payload["teacher_role"],
            target_agent_ids=payload.get("target_agent_ids", []),
            message=payload["message"],
        )
        if key not in self.teacher_interactions:
            self.teacher_interactions[key] = []
        self.teacher_interactions[key].append(event)
        return event

    def _recent_teacher_events_for_agent(self, agent_id: str, timeline: str, limit: int = 5) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        for event in reversed(self.teacher_interactions.get(timeline, [])):
            if agent_id in event.get("target_agent_ids", []) or event.get("scope") == "class":
                events.append(event)
                if len(events) >= limit:
                    break
        return list(reversed(events))

    def _build_static_agent_state_rows(self) -> list[dict[str, Any]]:
        cfg = _load_simulation_config(self.config_dir)
        max_scores = ((cfg.get("subjects", {}) or {}).get("max_scores", {}) or {})
        rows: list[dict[str, Any]] = []
        for agent_cfg in self.load_agents(self.config_dir / "agents"):
            data_pool = agent_cfg.get("data_pool", {}) or {}
            profile = agent_cfg.get("profile", {}) or {}
            raw_subjects = data_pool.get("subjects", {}) or {}
            subject_scores = {
                subject: {
                    "score": score,
                    "max_score": max_scores.get(subject),
                    "is_weak": False,
                }
                for subject, score in raw_subjects.items()
            }
            rows.append(
                {
                    "id": agent_cfg.get("id", ""),
                    "name": agent_cfg.get("name", ""),
                    "archetype": profile.get("archetype", ""),
                    "score": float(data_pool.get("score", 0.0) or 0.0),
                    "mood": float(data_pool.get("mood", 0.0) or 0.0),
                    "study_hours": float(data_pool.get("study_hours", 0.0) or 0.0),
                    "exam_score": None,
                    "score_delta": 0.0,
                    "anxiety_level": profile.get("personality", {}).get("anxiety"),
                    "sleep_hours": None,
                    "entertainment_activity": "未开始",
                    "subject_scores": subject_scores,
                    "weak_subjects": [],
                    "cheating_result": None,
                    "emotional_valence": None,
                    "exam_difficulty": None,
                    "day": int(data_pool.get("day", 0) or 0),
                    "last_decision": "尚未开始模拟",
                    "future_memory": data_pool.get("future_memory"),
                }
            )
        return rows

    def _build_runtime_agent_state(
        self,
        agent: StudentAgent,
        day: int,
        row: dict[str, Any] | None = None,
        decision: str | None = None,
    ) -> AgentState:
        data = agent.custom_data_pool
        subject_scores = None
        weak_subjects = None
        if hasattr(agent, "subject_manager") and agent.subject_manager:
            subject_scores = agent.subject_manager.to_dict()
            weak_subjects = agent.subject_manager.get_weak_subjects()

        timeline = self.sim_state.get("timeline", "A")
        recent_teacher = self._recent_teacher_events_for_agent(agent.id, timeline)
        if recent_teacher:
            agent.custom_data_pool["recent_teacher_interactions"] = recent_teacher
            for ti in recent_teacher:
                if ti.get("scope") == "class" or agent.id in ti.get("target_agent_ids", []):
                    agent.custom_data_pool["pending_teacher_effect"] = {
                        "motivation": 0.08,
                        "confidence": 0.06,
                    }

        return AgentState(
            id=agent.id,
            name=agent.name,
            archetype=agent.profile.get("archetype", ""),
            score=float((row or {}).get("daily_score", data.get("score", 0.0))),
            mood=float((row or {}).get("mood", data.get("mood", 0.0))),
            study_hours=float((row or {}).get("study_hours", data.get("study_hours", 0.0))),
            exam_score=(row or {}).get("exam_score"),
            score_delta=(row or {}).get("score_delta", 0.0),
            anxiety_level=float((row or {}).get("anxiety_level", data.get("anxiety_level", 0.5))),
            sleep_hours=float((row or {}).get("sleep_hours", data.get("sleep_hours", 6.5))),
            entertainment_activity=(row or {}).get("entertainment_activity", "处理中" if decision else "等待决策"),
            subject_scores=subject_scores,
            weak_subjects=weak_subjects,
            cheating_result=(row or {}).get("cheating_result"),
            emotional_valence=(row or {}).get("emotional_valence"),
            exam_difficulty=(row or {}).get("exam_difficulty") or data.get("exam_difficulty"),
            day=day,
            last_decision=decision or (row or {}).get("decision") or "本日决策生成中",
            future_memory=(row or {}).get("future_memory", data.get("future_memory")),
            recent_teacher_interactions=recent_teacher,
        )

    async def _simulate_agent_day(
        self,
        agent: StudentAgent,
        context: str,
        day: int,
        exam_label: str | None,
        env: Any,
        previous_daily_score: float,
    ) -> tuple[StudentAgent, dict[str, Any], AgentState]:
        try:
            decision = await agent.run(context)
        except asyncio.CancelledError:
            if self.stop_requested:
                raise
            agent.custom_data_pool.setdefault("anxiety_level", float(agent.profile.get("personality", {}).get("anxiety", 0.5)))
            agent.custom_data_pool.setdefault("sleep_hours", 6.5)
            decision = agent.study_block._fallback_decision(agent.profile, agent.custom_data_pool, context)
            agent.study_block.update_from_decision(decision, context)
            self._push_log("warn", f"{agent.name} 的 LLM 请求被取消，已回退到默认决策", agent_id=agent.id, day=day)
        except Exception as exc:
            agent.custom_data_pool.setdefault("anxiety_level", float(agent.profile.get("personality", {}).get("anxiety", 0.5)))
            agent.custom_data_pool.setdefault("sleep_hours", 6.5)
            decision = agent.study_block._fallback_decision(agent.profile, agent.custom_data_pool, context)
            agent.study_block.update_from_decision(decision, context)
            self._push_log("warn", f"{agent.name} 的 LLM 请求失败，已回退到默认决策: {exc}", agent_id=agent.id, day=day)

        exam_score = env.simulate_exam_score(agent.custom_data_pool, day, profile=agent.profile) if exam_label else None
        current_score = float(agent.custom_data_pool["score"])
        delta = round(current_score - previous_daily_score, 2)
        entertainment_activity = self._entertainment_activity(decision)

        row = {
            "day": day,
            "agent_id": agent.id,
            "name": agent.name,
            "decision": decision,
            "daily_score": round(current_score, 2),
            "score": round(current_score, 2),
            "score_delta": delta,
            "mood": round(float(agent.custom_data_pool["mood"]), 4),
            "anxiety_level": round(float(agent.custom_data_pool.get("anxiety_level", 0.5)), 4),
            "sleep_hours": round(float(agent.custom_data_pool.get("sleep_hours", 6.5)), 2),
            "study_hours": round(float(agent.custom_data_pool.get("study_hours", 8.0)), 2),
            "entertainment_activity": entertainment_activity,
            "exam_label": exam_label,
            "exam_score": exam_score,
            "future_memory": agent.custom_data_pool.get("future_memory"),
            "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
        }

        subject_scores = None
        weak_subjects = None
        if hasattr(agent, 'subject_manager') and agent.subject_manager:
            subject_scores = agent.subject_manager.to_dict()
            weak_subjects = agent.subject_manager.get_weak_subjects()

        cheating_result = None
        emotional_valence = None
        if 'subject_scores' in row:
            subject_scores = row.get('subject_scores')
            weak_subjects = [k for k, v in (subject_scores or {}).items() if v.get('is_weak')]
            cheating_result = row.get('cheating_result')
            emotional_valence = row.get('emotional_valence')

        state = AgentState(
            id=agent.id,
            name=agent.name,
            archetype=agent.profile.get("archetype", ""),
            score=row["daily_score"],
            mood=row["mood"],
            study_hours=float(row["study_hours"]),
            exam_score=row["exam_score"],
            score_delta=row["score_delta"],
            anxiety_level=row["anxiety_level"],
            sleep_hours=row["sleep_hours"],
            entertainment_activity=row["entertainment_activity"],
            day=day,
            last_decision=decision,
            future_memory=row["future_memory"],
            subject_scores=subject_scores,
            weak_subjects=weak_subjects,
            cheating_result=cheating_result,
            emotional_valence=emotional_valence,
            exam_difficulty=row.get("exam_difficulty") or agent.custom_data_pool.get("exam_difficulty"),
            motivation=float(agent.custom_data_pool.get("motivation", 0.6)),
            confidence=float(agent.custom_data_pool.get("confidence", 0.55)),
            stress_response=str(agent.custom_data_pool.get("stress_response", "stabilizing")),
            teacher_trust=float(agent.custom_data_pool.get("teacher_trust", 0.5)),
            strategy_clarity=float(agent.custom_data_pool.get("strategy_clarity", 0.5)),
            fatigue=float(agent.custom_data_pool.get("fatigue", 0.35)),
            discipline_risk=float(agent.custom_data_pool.get("discipline_risk", 0.3)),
            support_need=float(agent.custom_data_pool.get("support_need", 0.4)),
        )
        return agent, row, state

    def _build_agent_day_result_from_current_state(
        self,
        agent: StudentAgent,
        decision: str,
        day: int,
        exam_label: str | None,
        env: Any,
        previous_daily_score: float,
    ) -> tuple[StudentAgent, dict[str, Any], AgentState]:
        exam_score = env.simulate_exam_score(agent.custom_data_pool, day, profile=agent.profile) if exam_label else None
        current_score = float(agent.custom_data_pool["score"])
        delta = round(current_score - previous_daily_score, 2)
        entertainment_activity = self._entertainment_activity(decision)

        row = {
            "day": day,
            "agent_id": agent.id,
            "name": agent.name,
            "decision": decision,
            "daily_score": round(current_score, 2),
            "score": round(current_score, 2),
            "score_delta": delta,
            "mood": round(float(agent.custom_data_pool["mood"]), 4),
            "anxiety_level": round(float(agent.custom_data_pool.get("anxiety_level", 0.5)), 4),
            "sleep_hours": round(float(agent.custom_data_pool.get("sleep_hours", 6.5)), 2),
            "study_hours": round(float(agent.custom_data_pool.get("study_hours", 8.0)), 2),
            "entertainment_activity": entertainment_activity,
            "exam_label": exam_label,
            "exam_score": exam_score,
            "future_memory": agent.custom_data_pool.get("future_memory"),
            "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
        }

        subject_scores = None
        weak_subjects = None
        if hasattr(agent, 'subject_manager') and agent.subject_manager:
            subject_scores = agent.subject_manager.to_dict()
            weak_subjects = agent.subject_manager.get_weak_subjects()

        cheating_result = None
        emotional_valence = None
        if 'subject_scores' in row:
            subject_scores = row.get('subject_scores')
            weak_subjects = [k for k, v in (subject_scores or {}).items() if v.get('is_weak')]
            cheating_result = row.get('cheating_result')
            emotional_valence = row.get('emotional_valence')

        timeline = self.sim_state.get("timeline", "A")
        row["recent_teacher_interactions"] = self._recent_teacher_events_for_agent(agent.id, timeline)
        if row.get("recent_teacher_interactions"):
            agent.custom_data_pool["recent_teacher_interactions"] = row["recent_teacher_interactions"]
            for ti in row["recent_teacher_interactions"]:
                if ti.get("scope") == "class" or agent.id in ti.get("target_agent_ids", []):
                    agent.custom_data_pool["pending_teacher_effect"] = {
                        "motivation": 0.08,
                        "confidence": 0.06,
                    }

        state = AgentState(
            id=agent.id,
            name=agent.name,
            archetype=agent.profile.get("archetype", ""),
            score=row["daily_score"],
            mood=row["mood"],
            study_hours=float(row["study_hours"]),
            exam_score=row["exam_score"],
            score_delta=row["score_delta"],
            anxiety_level=row["anxiety_level"],
            sleep_hours=row["sleep_hours"],
            entertainment_activity=row["entertainment_activity"],
            day=day,
            last_decision=decision,
            future_memory=row["future_memory"],
            subject_scores=subject_scores,
            weak_subjects=weak_subjects,
            cheating_result=cheating_result,
            emotional_valence=emotional_valence,
            exam_difficulty=row.get("exam_difficulty") or agent.custom_data_pool.get("exam_difficulty"),
            motivation=float(agent.custom_data_pool.get("motivation", 0.6)),
            confidence=float(agent.custom_data_pool.get("confidence", 0.55)),
            stress_response=str(agent.custom_data_pool.get("stress_response", "stabilizing")),
            teacher_trust=float(agent.custom_data_pool.get("teacher_trust", 0.5)),
            strategy_clarity=float(agent.custom_data_pool.get("strategy_clarity", 0.5)),
            fatigue=float(agent.custom_data_pool.get("fatigue", 0.35)),
            discipline_risk=float(agent.custom_data_pool.get("discipline_risk", 0.3)),
            support_need=float(agent.custom_data_pool.get("support_need", 0.4)),
            recent_teacher_interactions=row.get("recent_teacher_interactions"),
        )
        return agent, row, state

    @staticmethod
    def _snapshot_agent_runtime(agent: StudentAgent) -> dict[str, Any]:
        return {
            "custom_data_pool": copy.deepcopy(agent.custom_data_pool),
            "subject_manager": copy.deepcopy(getattr(agent, "subject_manager", None)),
            "memory": copy.deepcopy(getattr(agent, "memory", None)),
        }

    @staticmethod
    def _restore_agent_runtime(agent: StudentAgent, snapshot: dict[str, Any]) -> None:
        agent.custom_data_pool = copy.deepcopy(snapshot["custom_data_pool"])
        if "subject_manager" in snapshot:
            agent.subject_manager = copy.deepcopy(snapshot["subject_manager"])
        if "memory" in snapshot:
            agent.memory = copy.deepcopy(snapshot["memory"])

    async def _request_agent_decision(self, agent: StudentAgent, context: str) -> str:
        prompt = agent.study_block.build_prompt(context)
        decision = await agent.llm.acompletion(prompt)
        if not str(decision or "").strip():
            raise RuntimeError("empty response from LLM")
        return str(decision).strip()

    async def _record_agent_memory(self, agent: StudentAgent, decision: str, context: str) -> None:
        pool = agent.custom_data_pool
        subject_deltas = {
            name: s.daily_delta for name, s in getattr(agent.subject_manager, "subjects", {}).items()
        } if hasattr(agent, "subject_manager") and agent.subject_manager else {}
        event_tags = agent._detect_event_tags(decision, context)
        await agent.memory.add_message(
            role="agent",
            content=f"Day {pool['day']}: {decision}",
            day=pool["day"],
            context=context,
            mood=pool["mood"],
            anxiety=pool.get("anxiety_level", 0.5),
            score=pool["score"],
            subject_deltas=subject_deltas,
            event_tags=event_tags,
        )

    async def _apply_agent_decision(
        self,
        agent: StudentAgent,
        context: str,
        decision: str,
        day: int,
        exam_label: str | None,
        env: Any,
        previous_daily_score: float,
    ) -> tuple[StudentAgent, dict[str, Any], AgentState]:
        agent.custom_data_pool.setdefault("anxiety_level", float(agent.profile.get("personality", {}).get("anxiety", 0.5)))
        agent.custom_data_pool.setdefault("sleep_hours", 6.5)
        final_decision = agent.study_block.update_from_decision(decision, context)
        await self._record_agent_memory(agent, final_decision, context)
        return self._build_agent_day_result_from_current_state(
            agent=agent,
            decision=final_decision,
            day=day,
            exam_label=exam_label,
            env=env,
            previous_daily_score=previous_daily_score,
        )

    def _build_agents(self, cfg: dict[str, Any], rng_seed: int | None) -> list[StudentAgent]:
        from v1.simulation.factor_graph import FactorGraph
        llm = _build_llm(cfg)
        agent_cfgs = self.load_agents(self.config_dir / "agents")
        score_model = cfg.get("score_model", {}) or {}
        factor_graph = FactorGraph()
        agents: list[StudentAgent] = []
        for idx, a in enumerate(agent_cfgs):
            agents.append(
                StudentAgent(
                    agent_id=a["id"],
                    name=a["name"],
                    profile=a["profile"],
                    data_pool=a["data_pool"],
                    llm=llm,
                    rng_seed=None if rng_seed is None else rng_seed + idx,
                    score_model=score_model,
                    factor_graph=factor_graph,
                )
            )
        self.llm = llm
        return agents

    def _resolve_runtime(
        self,
        start_day: int | None,
        end_day: int | None,
        rewind_day: int | None,
        start_date: str | None = None,
        request_interval_seconds: float | None = None,
        rng_seed: int | None = None,
    ) -> RuntimeConfig:
        cfg = _load_simulation_config(self.config_dir)
        params = _resolve_run_params(
            cfg,
            steps=None,
            start_date=start_date,
            start_day=start_day,
            end_day=end_day,
            rewind_day=rewind_day,
            request_interval_seconds=request_interval_seconds,
            rng_seed=rng_seed,
        )
        return RuntimeConfig(
            start_day=params["start_day"],
            end_day=params["end_day"],
            rewind_day=params["rewind_day"],
            start_date=params["start_date"],
            request_interval_seconds=params["request_interval_seconds"],
            rng_seed=params["rng_seed"],
        )

    def _prepare_replay_dir(self, timeline: str, clear: bool = False) -> Path:
        replay_dir = self.output_dir / f"timeline_{timeline.lower()}" / "replay"
        if clear and replay_dir.exists():
            shutil.rmtree(replay_dir, ignore_errors=True)
        replay_dir.mkdir(parents=True, exist_ok=True)
        if clear:
            self.replay_days[timeline] = []
            (replay_dir / "index.json").write_text(
                json.dumps({"timeline": timeline, "days": []}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        return replay_dir

    def _persist_day_replay(self, timeline: str, day: int, day_payload: dict[str, Any]) -> None:
        replay_dir = self._prepare_replay_dir(timeline, clear=False)
        (replay_dir / f"day_{day:03d}.json").write_text(
            json.dumps(day_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if day not in self.replay_days[timeline]:
            self.replay_days[timeline].append(day)
            self.replay_days[timeline].sort()
        (replay_dir / "index.json").write_text(
            json.dumps(
                {"timeline": timeline, "days": self.replay_days[timeline]},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def _build_rich_day_replay_payload(
        self,
        timeline: str,
        day: int,
        exam_label: str | None,
        day_rows: list[dict[str, Any]],
        live_update: dict[str, Any],
    ) -> dict[str, Any]:
        run_cfg = self.get_public_config()
        day_date = None
        if self.runtime is not None:
            try:
                day_date = (date.fromisoformat(self.runtime.start_date) + timedelta(days=day)).isoformat()
            except Exception:
                day_date = None

        avg_score = round(sum(float(r.get("daily_score", 0.0)) for r in day_rows) / max(1, len(day_rows)), 2)
        avg_mood = round(sum(float(r.get("mood", 0.0)) for r in day_rows) / max(1, len(day_rows)), 4)
        avg_anxiety = round(sum(float(r.get("anxiety_level", 0.0)) for r in day_rows) / max(1, len(day_rows)), 4)
        avg_sleep = round(sum(float(r.get("sleep_hours", 0.0)) for r in day_rows) / max(1, len(day_rows)), 2)
        avg_study = round(sum(float(r.get("study_hours", 0.0)) for r in day_rows) / max(1, len(day_rows)), 2)

        score_values = [float(r.get("daily_score", 0.0)) for r in day_rows]
        summary = {
            "agents_count": len(day_rows),
            "avg_daily_score": avg_score,
            "avg_mood": avg_mood,
            "avg_anxiety": avg_anxiety,
            "avg_sleep_hours": avg_sleep,
            "avg_study_hours": avg_study,
            "min_daily_score": round(min(score_values), 2) if score_values else None,
            "max_daily_score": round(max(score_values), 2) if score_values else None,
            "score_spread": round(max(score_values) - min(score_values), 2) if score_values else None,
        }

        row_by_id = {str(r.get("agent_id")): r for r in day_rows}
        agents_payload: list[dict[str, Any]] = []
        for agent in self.agents:
            aid = agent.id
            today_row = row_by_id.get(aid, {})
            history_rows = list(self.results_store.get(timeline, {}).get(aid, []))
            agents_payload.append(
                {
                    "id": aid,
                    "name": agent.name,
                    "archetype": agent.profile.get("archetype", ""),
                    "profile": {
                        "background": agent.profile.get("background"),
                        "goal": agent.profile.get("goal"),
                        "core_conflict": agent.profile.get("core_conflict"),
                        "personality": agent.profile.get("personality", {}),
                    },
                    "today": today_row,
                    "history": history_rows,
                    "state_snapshot": dict(agent.custom_data_pool),
                }
            )

        return {
            "version": 2,
            "saved_at": datetime.utcnow().isoformat() + "Z",
            "timeline": timeline,
            "day": day,
            "date": day_date,
            "event": exam_label,
            "summary": summary,
            "live_update": live_update,
            "agents": agents_payload,
            "simulation_config": run_cfg,
        }

    def list_replay_days(self, timeline: str) -> list[int]:
        key = str(timeline).upper()
        if key not in {"A", "B"}:
            return []
        replay_dir = self._prepare_replay_dir(key, clear=False)
        index_path = replay_dir / "index.json"
        if index_path.exists():
            try:
                payload = json.loads(index_path.read_text(encoding="utf-8"))
                days = payload.get("days", [])
                return [int(d) for d in days]
            except Exception:
                return list(self.replay_days.get(key, []))
        return list(self.replay_days.get(key, []))

    def get_replay_day(self, timeline: str, day: int) -> dict[str, Any] | None:
        key = str(timeline).upper()
        if key not in {"A", "B"}:
            return None
        replay_dir = self._prepare_replay_dir(key, clear=False)
        day_file = replay_dir / f"day_{int(day):03d}.json"
        if not day_file.exists():
            return None
        return json.loads(day_file.read_text(encoding="utf-8"))

    # === 回放会话管理 ===

    def _get_sessions_dir(self) -> Path:
        """获取回放会话存储目录。"""
        sessions_dir = self.output_dir / "sessions"
        sessions_dir.mkdir(parents=True, exist_ok=True)
        return sessions_dir

    def _create_session_metadata(
        self,
        session_id: str,
        name: str,
        start_day: int,
        end_day: int,
        rewind_day: int,
        start_date: str,
        rng_seed: int | None,
    ) -> dict[str, Any]:
        """创建会话元数据。"""
        return {
            "id": session_id,
            "name": name,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "updated_at": datetime.utcnow().isoformat() + "Z",
            "start_day": start_day,
            "end_day": end_day,
            "rewind_day": rewind_day,
            "start_date": start_date,
            "rng_seed": rng_seed,
            "has_timeline_a": False,
            "has_timeline_b": False,
            "timeline_a_days": [],
            "timeline_b_days": [],
            "description": "",
        }

    def create_session(self, name: str | None = None, description: str = "") -> dict[str, Any]:
        """创建新的回放会话。"""
        session_id = str(uuid.uuid4())[:8]
        session_name = name or f"session_{session_id}"

        if self.runtime is None:
            # 如果没有运行时配置，使用默认值
            metadata = self._create_session_metadata(
                session_id=session_id,
                name=session_name,
                start_day=0,
                end_day=364,
                rewind_day=100,
                start_date="2024-08-01",
                rng_seed=42,
            )
        else:
            metadata = self._create_session_metadata(
                session_id=session_id,
                name=session_name,
                start_day=self.runtime.start_day,
                end_day=self.runtime.end_day,
                rewind_day=self.runtime.rewind_day,
                start_date=self.runtime.start_date,
                rng_seed=self.runtime.rng_seed,
            )

        metadata["description"] = description

        # 创建会话目录
        session_dir = self._get_sessions_dir() / session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        # 保存元数据
        (session_dir / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return metadata

    def list_sessions(self) -> list[dict[str, Any]]:
        """列出所有回放会话。"""
        sessions_dir = self._get_sessions_dir()
        sessions = []

        if not sessions_dir.exists():
            return sessions

        for session_dir in sessions_dir.iterdir():
            if not session_dir.is_dir():
                continue
            metadata_path = session_dir / "metadata.json"
            if metadata_path.exists():
                try:
                    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                    sessions.append(metadata)
                except Exception:
                    pass

        # 按创建时间倒序排列
        sessions.sort(key=lambda s: s.get("created_at", ""), reverse=True)
        return sessions

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        """获取单个会话的元数据。"""
        session_dir = self._get_sessions_dir() / session_id
        metadata_path = session_dir / "metadata.json"
        if not metadata_path.exists():
            return None
        try:
            return json.loads(metadata_path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def _update_session_metadata(self, session_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        """更新会话元数据。"""
        metadata = self.get_session(session_id)
        if metadata is None:
            return None

        metadata.update(updates)
        metadata["updated_at"] = datetime.utcnow().isoformat() + "Z"

        session_dir = self._get_sessions_dir() / session_id
        (session_dir / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return metadata

    def save_current_to_session(self, session_id: str | None = None, name: str | None = None) -> dict[str, Any]:
        """将当前运行的数据保存到会话。"""
        # 如果没有指定会话 ID，创建新会话
        if session_id is None:
            metadata = self.create_session(name=name)
            session_id = metadata["id"]
        else:
            metadata = self.get_session(session_id)
            if metadata is None:
                metadata = self.create_session(name=name)
                session_id = metadata["id"]

        session_dir = self._get_sessions_dir() / session_id

        # 保存 Timeline A 数据
        timeline_a_src = self.output_dir / "timeline_a"
        if timeline_a_src.exists():
            timeline_a_dst = session_dir / "timeline_a"
            if timeline_a_dst.exists():
                shutil.rmtree(timeline_a_dst, ignore_errors=True)
            shutil.copytree(timeline_a_src, timeline_a_dst)
            metadata["has_timeline_a"] = True
            metadata["timeline_a_days"] = self.list_replay_days("A")

        # 保存 Timeline B 数据
        timeline_b_src = self.output_dir / "timeline_b"
        if timeline_b_src.exists():
            timeline_b_dst = session_dir / "timeline_b"
            if timeline_b_dst.exists():
                shutil.rmtree(timeline_b_dst, ignore_errors=True)
            shutil.copytree(timeline_b_src, timeline_b_dst)
            metadata["has_timeline_b"] = True
            metadata["timeline_b_days"] = self.list_replay_days("B")

        # 保存快照
        snapshots_src = self.output_dir / "snapshots"
        if snapshots_src.exists():
            snapshots_dst = session_dir / "snapshots"
            if snapshots_dst.exists():
                shutil.rmtree(snapshots_dst, ignore_errors=True)
            shutil.copytree(snapshots_src, snapshots_dst)

        # 保存 regrets.json
        regrets_src = self.output_dir / "regrets.json"
        if regrets_src.exists():
            shutil.copy2(regrets_src, session_dir / "regrets.json")

        # 保存 comparison.json
        comparison_src = self.output_dir / "comparison.json"
        if comparison_src.exists():
            shutil.copy2(comparison_src, session_dir / "comparison.json")

        # 保存配置
        config_src = self.config_dir / "simulation.yaml"
        if config_src.exists():
            shutil.copy2(config_src, session_dir / "simulation.yaml")

        # 更新元数据
        metadata = self._update_session_metadata(session_id, {
            "has_timeline_a": metadata["has_timeline_a"],
            "has_timeline_b": metadata["has_timeline_b"],
            "timeline_a_days": metadata["timeline_a_days"],
            "timeline_b_days": metadata["timeline_b_days"],
        })

        return metadata if metadata else {}

    def load_session(self, session_id: str) -> bool:
        """加载回放会话到当前输出目录。"""
        session_dir = self._get_sessions_dir() / session_id
        if not session_dir.exists():
            return False

        # 清空当前输出目录
        for item in self.output_dir.iterdir():
            if item.is_file():
                item.unlink()
            elif item.is_dir() and item.name != "sessions":
                shutil.rmtree(item, ignore_errors=True)

        # 复制会话内容到输出目录
        for item in session_dir.iterdir():
            if item.name == "metadata.json":
                continue
            if item.is_dir():
                shutil.copytree(item, self.output_dir / item.name)
            else:
                shutil.copy2(item, self.output_dir / item.name)

        # 更新内存中的回放天数索引
        self.replay_days["A"] = []
        self.replay_days["B"] = []

        metadata = self.get_session(session_id)
        if metadata:
            self.replay_days["A"] = metadata.get("timeline_a_days", [])
            self.replay_days["B"] = metadata.get("timeline_b_days", [])

        return True

    def delete_session(self, session_id: str) -> bool:
        """删除回放会话。"""
        session_dir = self._get_sessions_dir() / session_id
        if not session_dir.exists():
            return False
        shutil.rmtree(session_dir, ignore_errors=True)
        return True

    def get_session_replay_day(self, session_id: str, timeline: str, day: int) -> dict[str, Any] | None:
        """从指定会话获取某一天的回放数据。"""
        session_dir = self._get_sessions_dir() / session_id
        if not session_dir.exists():
            return None

        key = str(timeline).upper()
        if key not in {"A", "B"}:
            return None

        day_file = session_dir / f"timeline_{key.lower()}" / "replay" / f"day_{int(day):03d}.json"
        if not day_file.exists():
            return None

        return json.loads(day_file.read_text(encoding="utf-8"))

    def list_session_replay_days(self, session_id: str, timeline: str) -> list[int]:
        """列出指定会话中某个时间线的可用天数。"""
        metadata = self.get_session(session_id)
        if metadata is None:
            return []

        key = str(timeline).upper()
        if key == "A":
            return metadata.get("timeline_a_days", [])
        elif key == "B":
            return metadata.get("timeline_b_days", [])
        return []

    @staticmethod
    def _resolve_llm_concurrency(cfg: dict[str, Any]) -> int:
        llm_cfg = cfg.get("llm_request", {}) or {}
        try:
            return max(1, int(llm_cfg.get("max_concurrency", 1)))
        except Exception:
            return 1

    @staticmethod
    def _resolve_llm_batch_config(cfg: dict[str, Any]) -> tuple[bool, int]:
        llm_cfg = cfg.get("llm_request", {}) or {}
        try:
            enable_batch = bool(llm_cfg.get("enable_batch_requests", False))
        except Exception:
            enable_batch = False
        try:
            batch_size = max(2, int(llm_cfg.get("batch_size", 4)))
        except Exception:
            batch_size = 4
        return enable_batch, batch_size

    def get_public_config(self) -> dict[str, Any]:
        cfg = _load_simulation_config(self.config_dir)
        run_cfg = cfg.get("run", {}) or {}
        llm_cfg = cfg.get("llm_request", {}) or {}
        return {
            "run": {
                "start_date": run_cfg.get("start_date"),
                "start_day": run_cfg.get("start_day"),
                "end_day": run_cfg.get("end_day"),
                "rewind_day": run_cfg.get("rewind_day"),
                "timeline_mode": run_cfg.get("timeline_mode"),
                "request_interval_seconds": run_cfg.get("request_interval_seconds"),
                "rng_seed": run_cfg.get("rng_seed"),
            },
            "llm_request": {
                "request_type": llm_cfg.get("request_type"),
                "api_key": llm_cfg.get("api_key"),
                "base_url": llm_cfg.get("base_url"),
                "model": llm_cfg.get("model"),
                "temperature": llm_cfg.get("temperature"),
                "max_tokens": llm_cfg.get("max_tokens"),
                "timeout_seconds": llm_cfg.get("timeout_seconds"),
                "max_concurrency": llm_cfg.get("max_concurrency"),
                "max_retries": llm_cfg.get("max_retries"),
                "retry_base_seconds": llm_cfg.get("retry_base_seconds"),
                "retry_max_seconds": llm_cfg.get("retry_max_seconds"),
                "enable_response_cache": llm_cfg.get("enable_response_cache"),
                "cache_max_entries": llm_cfg.get("cache_max_entries"),
                "cache_semantic_key": llm_cfg.get("cache_semantic_key"),
                "enable_batch_requests": llm_cfg.get("enable_batch_requests"),
                "batch_size": llm_cfg.get("batch_size"),
                "batch_format": llm_cfg.get("batch_format"),
                # 防阻塞配置
                "circuit_failure_threshold": llm_cfg.get("circuit_failure_threshold"),
                "circuit_recovery_timeout": llm_cfg.get("circuit_recovery_timeout"),
                "rate_limit_max_tokens": llm_cfg.get("rate_limit_max_tokens"),
                "rate_limit_refill_rate": llm_cfg.get("rate_limit_refill_rate"),
                "request_timeout_soft": llm_cfg.get("request_timeout_soft"),
                "enable_concurrency_limit": llm_cfg.get("enable_concurrency_limit"),
                "max_concurrent_requests": llm_cfg.get("max_concurrent_requests"),
                "disable_api_under_pytest": llm_cfg.get("disable_api_under_pytest"),
                "allow_openai_under_pytest": llm_cfg.get("allow_openai_under_pytest"),
            },
            "score_model": cfg.get("score_model", {}) or {},
            "environment_tuning": cfg.get("environment_tuning", {}) or {},
            "runtime": None
            if self.runtime is None
            else {
                "start_day": self.runtime.start_day,
                "end_day": self.runtime.end_day,
                "rewind_day": self.runtime.rewind_day,
                "start_date": self.runtime.start_date,
                "request_interval_seconds": self.runtime.request_interval_seconds,
                "rng_seed": self.runtime.rng_seed,
            },
        }

    def save_run_config(self, updates: dict[str, Any]) -> dict[str, Any]:
        cfg_path = self.config_dir / "simulation.yaml"
        cfg = _load_simulation_config(self.config_dir)
        raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
        if raw is None:
            raw = {}
        run_cfg = dict(raw.get("run", {}) or {})
        llm_cfg = dict(raw.get("llm_request", {}) or {})

        # Update run config
        merged_run = {
            "start_date": updates.get("start_date", run_cfg.get("start_date", cfg.get("run", {}).get("start_date", "2024-08-01"))),
            "start_day": int(updates.get("start_day", run_cfg.get("start_day", cfg.get("run", {}).get("start_day", 0)))),
            "end_day": int(updates.get("end_day", run_cfg.get("end_day", cfg.get("run", {}).get("end_day", 10)))),
            "rewind_day": int(updates.get("rewind_day", run_cfg.get("rewind_day", cfg.get("run", {}).get("rewind_day", 0)))),
            "request_interval_seconds": float(
                updates.get(
                    "request_interval_seconds",
                    run_cfg.get("request_interval_seconds", cfg.get("run", {}).get("request_interval_seconds", 0.0)),
                )
            ),
            "rng_seed": updates.get("rng_seed", run_cfg.get("rng_seed", cfg.get("run", {}).get("rng_seed"))),
        }
        if merged_run["request_interval_seconds"] < 0:
            merged_run["request_interval_seconds"] = 0.0
        if merged_run["end_day"] < merged_run["start_day"]:
            merged_run["end_day"] = merged_run["start_day"]
        if merged_run["rewind_day"] < merged_run["start_day"]:
            merged_run["rewind_day"] = merged_run["start_day"]
        if merged_run["rewind_day"] > merged_run["end_day"]:
            merged_run["rewind_day"] = merged_run["end_day"]

        run_cfg.update(merged_run)
        raw["run"] = run_cfg

        # Update LLM config if provided
        llm_updates = updates.get("llm_request")
        if llm_updates and isinstance(llm_updates, dict):
            for key, value in llm_updates.items():
                if value is not None:
                    llm_cfg[key] = value
            raw["llm_request"] = llm_cfg

        cfg_path.write_text(yaml.safe_dump(raw, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return {"message": "参数已保存到 v1/config/simulation.yaml", "run": run_cfg, "llm_request": llm_cfg}

    async def _run_timeline(self, timeline: str, start_day: int, end_day: int) -> dict[str, Any]:
        if self.runtime is None:
            raise RuntimeError("runtime not initialized")

        from v1.simulation.random_events import RandomEventPool
        cfg = _load_simulation_config(self.config_dir)
        env = HighSchoolEnvironment(
            total_days=max(365, end_day + 1),
            start_date=self.runtime.start_date,
            rng_seed=self.runtime.rng_seed,
            environment_tuning=cfg.get("environment_tuning", {}) or {},
            score_model=cfg.get("score_model", {}) or {},
            random_event_pool=RandomEventPool(),
        )
        rng = random.Random(self.runtime.rng_seed)
        daily: list[dict[str, Any]] = []
        previous_daily_score: dict[str, float] = {
            a.id: float(a.custom_data_pool.get("score", 0.0)) for a in self.agents
        }

        for day in range(start_day, end_day + 1):
            while self.pause_flag and self.step_once_budget <= 0:
                await asyncio.sleep(0.2)
            single_step_mode = False
            if self.pause_flag and self.step_once_budget > 0:
                self.step_once_budget -= 1
                single_step_mode = True
                self.sim_state["status"] = "running"

            self.sim_state["current_day"] = day
            self.sim_state["timeline"] = timeline
            # Update LLM log context with current day and timeline
            self._update_llm_log_context()
            llm_calls_before = int(getattr(self.llm, "call_count", 0))
            self._push_log("info", f"Day {day} 开始", timeline=timeline, day=day)
            # 在 A 轮推进到回溯点当天时保存快照
            if (
                timeline == "A"
                and self.runtime is not None
                and self.rewind_snapshot_path is None
                and day == self.runtime.rewind_day
            ):
                self.rewind_snapshot_path = await self.snapshot_service.save(
                    self.agents,
                    tag=f"day_{self.runtime.rewind_day:03d}_rewind",
                    base_dir=self.output_dir / "snapshots",
                )

            exam_label = env.get_exam_label(day)
            day_agents: list[AgentState] = []
            day_rows: list[dict[str, Any]] = []
            partial_state_by_id = {
                agent.id: self._build_runtime_agent_state(agent, day)
                for agent in self.agents
            }
            self.in_progress_day_update = DayUpdate(
                day=day,
                timeline=timeline,
                agents=list(partial_state_by_id.values()),
                event=exam_label,
            ).model_dump()
            await manager.broadcast(self.in_progress_day_update)

            # 先为所有 agent 准备 context
            agent_contexts: list[tuple[StudentAgent, str]] = []
            for agent in self.agents:
                env.apply_rest_effects(agent.custom_data_pool, day, profile=agent.profile)
                recent_scores = [d["score"] for d in daily if d["agent_id"] == agent.id][-30:]
                context = await env.get_context(
                    agent.id, day=day, recent_scores=recent_scores,
                    profile=agent.profile, agent_pool=agent.custom_data_pool,
                )
                agent_contexts.append((agent, context))

            # 批量或单独执行 LLM 请求
            if self.llm_enable_batch and len(agent_contexts) > 1 and hasattr(self.agents[0].llm, 'acompletion_batch'):
                # 批量模式：先收集所有 prompt，然后批量执行
                decisions: list[str] = []
                # 分批处理
                for i in range(0, len(agent_contexts), self.llm_batch_size):
                    batch = agent_contexts[i:i + self.llm_batch_size]
                    prompts = []
                    # 为每个 agent 构建 prompt
                    for agent, context in batch:
                        prompt = agent.study_block.build_prompt(context)
                        prompts.append(prompt)
                    # 批量执行
                    batch_decisions = await agent.llm.acompletion_batch(prompts)
                    decisions.extend(batch_decisions)
                # 应用决策并构建结果
                agent_results = []
                for idx, (agent, context) in enumerate(agent_contexts):
                    decision = decisions[idx] if idx < len(decisions) else ""
                    agent.study_block.update_from_decision(decision, context)
                    exam_score = env.simulate_exam_score(agent.custom_data_pool, day, profile=agent.profile) if exam_label else None
                    current_score = float(agent.custom_data_pool["score"])
                    delta = round(current_score - previous_daily_score.get(agent.id, current_score), 2)
                    entertainment_activity = self._entertainment_activity(decision)

                    row = {
                        "day": day,
                        "agent_id": agent.id,
                        "name": agent.name,
                        "decision": decision,
                        "daily_score": round(current_score, 2),
                        "score": round(current_score, 2),
                        "score_delta": delta,
                        "mood": round(float(agent.custom_data_pool["mood"]), 4),
                        "anxiety_level": round(float(agent.custom_data_pool.get("anxiety_level", 0.5)), 4),
                        "sleep_hours": round(float(agent.custom_data_pool.get("sleep_hours", 6.5)), 2),
                        "study_hours": round(float(agent.custom_data_pool.get("study_hours", 8.0)), 2),
                        "entertainment_activity": entertainment_activity,
                        "exam_label": exam_label,
                        "exam_score": exam_score,
                        "future_memory": agent.custom_data_pool.get("future_memory"),
                        "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
                    }

                    # New fields from redesigned system
                    subject_scores = None
                    weak_subjects = None
                    if hasattr(agent, 'subject_manager') and agent.subject_manager:
                        subject_scores = agent.subject_manager.to_dict()
                        weak_subjects = agent.subject_manager.get_weak_subjects()

                    cheating_result = None
                    emotional_valence = None
                    if 'subject_scores' in row:
                        # Already handled in run.py
                        subject_scores = row.get('subject_scores')
                        weak_subjects = [k for k, v in (subject_scores or {}).items() if v.get('is_weak')]
                        cheating_result = row.get('cheating_result')
                        emotional_valence = row.get('emotional_valence')

                    state = AgentState(
                        id=agent.id,
                        name=agent.name,
                        archetype=agent.profile.get("archetype", ""),
                        score=row["daily_score"],
                        mood=row["mood"],
                        study_hours=float(row["study_hours"]),
                        exam_score=row["exam_score"],
                        score_delta=row["score_delta"],
                        anxiety_level=row["anxiety_level"],
                        sleep_hours=row["sleep_hours"],
                        entertainment_activity=row["entertainment_activity"],
                        day=day,
                        last_decision=decision,
                        future_memory=row["future_memory"],
                        subject_scores=subject_scores,
                        weak_subjects=weak_subjects,
                        cheating_result=cheating_result,
                        emotional_valence=emotional_valence,
                    )
                    agent_results.append((agent, row, state))
                    partial_state_by_id[agent.id] = state
                    self.in_progress_day_update = DayUpdate(
                        day=day,
                        timeline=timeline,
                        agents=list(partial_state_by_id.values()),
                        event=exam_label,
                    ).model_dump()
                    await manager.broadcast(self.in_progress_day_update)
            else:
                # 普通模式：逐个执行
                async def _simulate_one(agent_ctx: tuple[StudentAgent, str]) -> dict[str, Any]:
                    agent, context = agent_ctx
                    previous_score = previous_daily_score.get(agent.id, float(agent.custom_data_pool["score"]))
                    snapshot = self._snapshot_agent_runtime(agent)
                    try:
                        decision = await self._request_agent_decision(agent, context)
                        result = await self._apply_agent_decision(
                            agent=agent,
                            context=context,
                            decision=decision,
                            day=day,
                            exam_label=exam_label,
                            env=env,
                            previous_daily_score=previous_score,
                        )
                        return {"kind": "result", "result": result}
                    except asyncio.CancelledError:
                        if self.stop_requested:
                            raise
                        self._restore_agent_runtime(agent, snapshot)
                        return {
                            "kind": "retry",
                            "agent": agent,
                            "context": context,
                            "snapshot": snapshot,
                            "previous_daily_score": previous_score,
                            "error": "请求被取消",
                        }
                    except Exception as exc:
                        self._restore_agent_runtime(agent, snapshot)
                        return {
                            "kind": "retry",
                            "agent": agent,
                            "context": context,
                            "snapshot": snapshot,
                            "previous_daily_score": previous_score,
                            "error": str(exc),
                        }

                semaphore = asyncio.Semaphore(max(1, int(self.llm_max_concurrency)))

                async def _run_limited(ctx: tuple[StudentAgent, str]) -> tuple[StudentAgent, dict[str, Any], AgentState]:
                    async with semaphore:
                        return await _simulate_one(ctx)

                agent_results = []
                retry_candidates: list[dict[str, Any]] = []
                tasks = [asyncio.create_task(_run_limited(ctx)) for ctx in agent_contexts]
                try:
                    for task_result in asyncio.as_completed(tasks):
                        task_payload = await task_result
                        if task_payload["kind"] == "result":
                            result = task_payload["result"]
                            agent_results.append(result)
                            result_agent, _result_row, result_state = result
                            partial_state_by_id[result_agent.id] = result_state
                        else:
                            retry_candidates.append(task_payload)
                            retry_agent = task_payload["agent"]
                            partial_state_by_id[retry_agent.id] = self._build_runtime_agent_state(
                                retry_agent,
                                day,
                                decision="本轮结束后重试",
                            )
                        self.in_progress_day_update = DayUpdate(
                            day=day,
                            timeline=timeline,
                            agents=list(partial_state_by_id.values()),
                            event=exam_label,
                            events=[exam_label] if exam_label else None,
                            day_summary=self.compute_day_summary(
                                [state.model_dump() for state in partial_state_by_id.values()],
                                timeline=timeline,
                                day=day,
                            ),
                        ).model_dump()
                        await manager.broadcast(self.in_progress_day_update)
                except BaseException:
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    raise

                if retry_candidates:
                    self._push_log(
                        "warn",
                        f"Day {day} 首轮结束，准备重试 {len(retry_candidates)} 个失败请求",
                        timeline=timeline,
                        day=day,
                    )

                for retry in retry_candidates:
                    retry_agent = retry["agent"]
                    retry_context = retry["context"]
                    retry_snapshot = retry["snapshot"]
                    retry_previous_score = retry["previous_daily_score"]

                    self._restore_agent_runtime(retry_agent, retry_snapshot)
                    try:
                        decision = await self._request_agent_decision(retry_agent, retry_context)
                        result = await self._apply_agent_decision(
                            agent=retry_agent,
                            context=retry_context,
                            decision=decision,
                            day=day,
                            exam_label=exam_label,
                            env=env,
                            previous_daily_score=retry_previous_score,
                        )
                        self._push_log(
                            "info",
                            f"{retry_agent.name} 的失败请求在本轮结束后重试成功",
                            timeline=timeline,
                            day=day,
                            agent_id=retry_agent.id,
                        )
                    except asyncio.CancelledError:
                        if self.stop_requested:
                            raise
                        self._restore_agent_runtime(retry_agent, retry_snapshot)
                        fallback = retry_agent.study_block._fallback_decision(retry_agent.profile, retry_agent.custom_data_pool, retry_context)
                        result = await self._apply_agent_decision(
                            agent=retry_agent,
                            context=retry_context,
                            decision=fallback,
                            day=day,
                            exam_label=exam_label,
                            env=env,
                            previous_daily_score=retry_previous_score,
                        )
                        self._push_log(
                            "warn",
                            f"{retry_agent.name} 的请求在延迟重试时再次被取消，已使用默认决策",
                            timeline=timeline,
                            day=day,
                            agent_id=retry_agent.id,
                        )
                    except Exception as exc:
                        self._restore_agent_runtime(retry_agent, retry_snapshot)
                        fallback = retry_agent.study_block._fallback_decision(retry_agent.profile, retry_agent.custom_data_pool, retry_context)
                        result = await self._apply_agent_decision(
                            agent=retry_agent,
                            context=retry_context,
                            decision=fallback,
                            day=day,
                            exam_label=exam_label,
                            env=env,
                            previous_daily_score=retry_previous_score,
                        )
                        self._push_log(
                            "warn",
                            f"{retry_agent.name} 的请求在本轮结束后重试仍失败，已使用默认决策: {exc}",
                            timeline=timeline,
                            day=day,
                            agent_id=retry_agent.id,
                        )

                    agent_results.append(result)
                    result_agent, _result_row, result_state = result
                    partial_state_by_id[result_agent.id] = result_state
                    self.in_progress_day_update = DayUpdate(
                        day=day,
                        timeline=timeline,
                        agents=list(partial_state_by_id.values()),
                        event=exam_label,
                        events=[exam_label] if exam_label else None,
                        day_summary=self.compute_day_summary(
                            [state.model_dump() for state in partial_state_by_id.values()],
                            timeline=timeline,
                            day=day,
                        ),
                    ).model_dump()
                    await manager.broadcast(self.in_progress_day_update)

            for agent, row, state in agent_results:
                daily.append(row)
                day_rows.append(row)
                previous_daily_score[agent.id] = float(row["daily_score"])

                self.results_store[timeline].setdefault(agent.id, []).append(
                    {
                        "day": day,
                        "name": agent.name,
                        "score": row["daily_score"],
                        "exam_score": row["exam_score"],
                        "mood": row["mood"],
                        "score_delta": row["score_delta"],
                        "anxiety_level": row["anxiety_level"],
                        "sleep_hours": row["sleep_hours"],
                        "study_hours": row["study_hours"],
                        "entertainment_activity": row["entertainment_activity"],
                        "decision": row["decision"],
                        "future_memory": row["future_memory"],
                        "exam_label": row["exam_label"],
                    }
                )
                day_agents.append(state)

                if rng.random() < env.peer_interaction_probability and len(self.agents) > 1:
                    peer = rng.choice([a for a in self.agents if a.id != agent.id])
                    await agent.interact_with_peer(peer)

                if self.runtime.request_interval_seconds > 0:
                    await asyncio.sleep(self.runtime.request_interval_seconds)

            if exam_label:
                self.day_events_index[timeline].append(
                    {
                        "day": day,
                        "timeline": timeline,
                        "name": exam_label,
                        "type": "exam" if "考" in exam_label else "event",
                    }
                )

            update = DayUpdate(
                day=day,
                timeline=timeline,
                agents=day_agents,
                event=exam_label,
                events=[exam_label] if exam_label else None,
                day_summary=self.compute_day_summary(
                    [agent.model_dump() for agent in day_agents],
                    timeline=timeline,
                    day=day,
                ),
            )
            self.latest_day_update = update.model_dump()
            self.in_progress_day_update = None
            rich_day_payload = self._build_rich_day_replay_payload(
                timeline=timeline,
                day=day,
                exam_label=exam_label,
                day_rows=day_rows,
                live_update=self.latest_day_update,
            )
            self._persist_day_replay(timeline, day, rich_day_payload)
            await manager.broadcast(self.latest_day_update)
            llm_calls_after = int(getattr(self.llm, "call_count", 0))
            self._push_log(
                "info",
                f"Day {day} 完成",
                timeline=timeline,
                day=day,
                agents=len(day_agents),
                llm_calls_delta=max(0, llm_calls_after - llm_calls_before),
                llm_calls_total=llm_calls_after,
                event=exam_label,
            )

            env.advance()
            await asyncio.sleep(self.SPEED_DELAY.get(self.current_speed, 0.0))
            if single_step_mode and day < end_day:
                self.pause_flag = True
                self.sim_state["status"] = "paused"
                self._push_log(
                    "info",
                    f"单步执行完成，已暂停（下一天: {day + 1}）",
                    timeline=timeline,
                    day=day,
                )

        final = []
        for agent in self.agents:
            rows = [r for r in daily if r["agent_id"] == agent.id]
            avg_mood = sum(r["mood"] for r in rows) / len(rows)
            exams = [r for r in rows if r.get("exam_score") is not None]
            final_exam = exams[-1]["exam_score"] if exams else None
            final.append(
                {
                    "agent_id": agent.id,
                    "name": agent.name,
                    "daily_score": round(float(agent.custom_data_pool["score"]), 2),
                    "score": round(float(agent.custom_data_pool["score"]), 2),
                    "final_exam_score": final_exam,
                    "avg_mood": round(avg_mood, 4),
                    "decision_day_180": next((r["decision"] for r in rows if r["day"] == 180), ""),
                    "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
                }
            )

        payload = {
            "timeline": timeline,
            "start_day": start_day,
            "end_day": end_day,
            "steps": end_day - start_day + 1,
            "daily": daily,
            "final": final,
        }
        out = self.output_dir / f"timeline_{timeline.lower()}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.timeline_payloads[timeline] = payload
        return payload

    def launch_timeline_a(
        self,
        start_day: int = 0,
        end_day: int = 10,
        rewind_day: int = 0,
        start_date: str | None = None,
        request_interval_seconds: float | None = None,
        rng_seed: int | None = None,
    ) -> dict[str, Any]:
        if self.task and not self.task.done():
            return {"message": "已有模拟在运行"}
        self.pause_flag = False
        self.in_progress_day_update = None
        self.stop_requested = False
        self.logs = []
        self.log_seq = 0

        self.runtime = self._resolve_runtime(
            start_day,
            end_day,
            rewind_day,
            start_date=start_date,
            request_interval_seconds=request_interval_seconds,
            rng_seed=rng_seed,
        )
        cfg = _load_simulation_config(self.config_dir)
        self.agents = self._build_agents(cfg, self.runtime.rng_seed)
        self.llm_max_concurrency = self._resolve_llm_concurrency(cfg)
        self.llm_enable_batch, self.llm_batch_size = self._resolve_llm_batch_config(cfg)
        self.sim_state.update(
            {
                "status": "running",
                "timeline": "A",
                "current_day": self.runtime.start_day,
                "total_days": self.runtime.end_day,
                "total_agents": len(self.agents),
            }
        )
        # Reset LLM call counters
        self.llm_calls_total = 0
        self.llm_calls_delta = 0
        # Update LLM log context
        self._update_llm_log_context()
        self.results_store = {"A": {}, "B": {}}
        self.timeline_payloads = {}
        self.day_events_index = {"A": [], "B": []}
        self._prepare_replay_dir("A", clear=True)
        self._prepare_replay_dir("B", clear=True)

        self.task = asyncio.create_task(self._run_a_flow())
        self._push_log(
            "info",
            "Timeline A 已启动",
            timeline="A",
            day=self.runtime.start_day,
            start_day=self.runtime.start_day,
            end_day=self.runtime.end_day,
            rewind_day=self.runtime.rewind_day,
            llm_max_concurrency=self.llm_max_concurrency,
        )
        return {"message": f"Timeline A 已启动，共 {len(self.agents)} 个 Agent"}

    async def _run_a_flow(self) -> None:
        assert self.runtime is not None
        try:
            self.rewind_snapshot_path = None
            await self._run_timeline("A", self.runtime.start_day, self.runtime.end_day)
            self.sim_state["status"] = "done_a"
            self._push_log("info", "Timeline A 完成，等待回溯启动", timeline="A", day=self.runtime.end_day)
            # 自动保存 Timeline A 到会话
            try:
                session = self.save_current_to_session(name=f"auto_run_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
                self._push_log("info", f"Timeline A 已自动保存到会话: {session.get('id')}", timeline="A", day=self.runtime.end_day)
            except Exception as save_exc:
                self._push_log("warn", f"自动保存会话失败: {save_exc}", timeline="A", day=self.runtime.end_day)
        except asyncio.CancelledError:
            self.in_progress_day_update = None
            if self.stop_requested:
                self.sim_state["status"] = "stopped"
                self._push_log("warn", "Timeline A 已按停止请求结束", timeline="A", day=self.sim_state.get("current_day"))
            else:
                self.sim_state["status"] = "error"
                self._push_log("error", "Timeline A 被异常取消", timeline="A", day=self.sim_state.get("current_day"))
            return
        except Exception as exc:
            self.in_progress_day_update = None
            self.sim_state["status"] = "error"
            self._push_log("error", f"Timeline A 运行失败: {exc}", timeline="A", day=self.sim_state.get("current_day"))

    def launch_timeline_b(self) -> dict[str, Any]:
        if self.task and not self.task.done():
            return {"message": "当前仍在运行，无法回溯"}
        if not self.agents or self.runtime is None:
            return {"message": "请先运行 Timeline A"}

        self.pause_flag = False
        self.in_progress_day_update = None
        self.stop_requested = False
        self.sim_state["status"] = "running"
        self.sim_state["timeline"] = "B"
        self._prepare_replay_dir("B", clear=True)
        self.task = asyncio.create_task(self._run_b_flow())
        self._push_log(
            "info",
            "Timeline B 已启动",
            timeline="B",
            day=self.runtime.rewind_day,
            start_day=self.runtime.rewind_day,
            end_day=self.runtime.end_day,
        )
        return {"message": "记忆注入完成，Timeline B 已启动"}

    async def save_manual_snapshot(self, tag: str) -> dict[str, str]:
        if not self.agents:
            return {"message": "当前没有可保存的 Agent 状态"}
        path = await self.snapshot_service.save(
            self.agents,
            tag=tag,
            base_dir=self.output_dir / "snapshots",
        )
        return {"message": f"快照已保存: {path}"}

    async def _run_b_flow(self) -> None:
        try:
            assert self.runtime is not None
            self.regrets = await self.snapshot_service.build_regrets(self.agents)
            (self.output_dir / "regrets.json").write_text(
                json.dumps(self.regrets, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            if self.rewind_snapshot_path is not None:
                await self.snapshot_service.load(self.agents, self.rewind_snapshot_path)
            rewind_date = None
            try:
                rewind_date = (date.fromisoformat(self.runtime.start_date) + timedelta(days=self.runtime.rewind_day)).isoformat()
            except ValueError:
                rewind_date = None
            self.snapshot_service.inject_memories(
                self.agents,
                self.regrets,
                rewind_day=self.runtime.rewind_day,
                rewind_date=rewind_date,
            )
            await self._run_timeline("B", self.runtime.rewind_day, self.runtime.end_day)
            self.sim_state["status"] = "done"
            self._push_log("info", "A/B 全流程完成", timeline="B", day=self.runtime.end_day)
            # 自动保存完整 A/B 流程到会话
            try:
                session = self.save_current_to_session(name=f"auto_complete_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
                self._push_log("info", f"完整 A/B 流程已自动保存到会话: {session.get('id')}", timeline="B", day=self.runtime.end_day)
            except Exception as save_exc:
                self._push_log("warn", f"自动保存会话失败: {save_exc}", timeline="B", day=self.runtime.end_day)
        except asyncio.CancelledError:
            self.in_progress_day_update = None
            if self.stop_requested:
                self.sim_state["status"] = "stopped"
                self._push_log("warn", "Timeline B 已按停止请求结束", timeline="B", day=self.sim_state.get("current_day"))
            else:
                self.sim_state["status"] = "error"
                self._push_log("error", "Timeline B 被异常取消", timeline="B", day=self.sim_state.get("current_day"))
            return
        except Exception as exc:
            self.in_progress_day_update = None
            self.sim_state["status"] = "error"
            self._push_log("error", f"Timeline B 运行失败: {exc}", timeline="B", day=self.sim_state.get("current_day"))

    def pause(self) -> dict[str, str]:
        self.pause_flag = True
        self.step_once_budget = 0
        self.sim_state["status"] = "paused"
        self._push_log("warn", "模拟已暂停")
        return {"message": "已暂停"}

    def resume(self) -> dict[str, str]:
        self.pause_flag = False
        self.step_once_budget = 0
        self.sim_state["status"] = "running"
        self._push_log("info", "模拟已恢复")
        return {"message": "已恢复"}

    def step_once(self) -> dict[str, str]:
        if not self.task or self.task.done():
            return {"message": "当前没有运行中的模拟，无法单步"}
        if self.sim_state.get("status") != "paused":
            return {"message": "请先暂停后再单步"}
        self.pause_flag = True
        self.step_once_budget = 1
        self.sim_state["status"] = "running"
        self._push_log("info", "收到单步请求，准备推进一天")
        return {"message": "单步执行已触发"}

    def stop(self) -> dict[str, str]:
        if self.task and not self.task.done():
            self.pause_flag = False
            self.step_once_budget = 0
            self.in_progress_day_update = None
            self.stop_requested = True
            self.task.cancel()
            self.sim_state["status"] = "stopped"
            self._push_log("warn", "模拟已停止", day=self.sim_state.get("current_day"))
            clear_log_context()
            return {"message": "已停止当前模拟"}
        if self.sim_state.get("status") == "paused":
            self.pause_flag = False
            self.step_once_budget = 0
            self.in_progress_day_update = None
            self.sim_state["status"] = "stopped"
            self._push_log("warn", "模拟已停止", day=self.sim_state.get("current_day"))
            clear_log_context()
            return {"message": "已停止当前模拟"}
        clear_log_context()
        return {"message": "当前没有运行中的模拟"}

    def reset(self) -> dict[str, str]:
        self.pause_flag = False
        self.step_once_budget = 0
        self.stop_requested = False
        self.sim_state.update({"status": "idle", "timeline": "A", "current_day": 0})
        self.latest_day_update = None
        self.in_progress_day_update = None
        self.day_events_index = {"A": [], "B": []}
        self.teacher_interactions = {"A": [], "B": []}
        self.logs = []
        self.log_seq = 0
        self.llm_calls_total = 0
        self.llm_calls_delta = 0
        clear_log_context()
        self._push_log("info", "状态已重置")
        return {"message": "已重置"}

    def set_speed(self, speed: str) -> dict[str, str]:
        if speed not in self.SPEED_DELAY:
            return {"message": f"非法速度: {speed}"}
        self.current_speed = speed
        return {"message": f"速度已切换为 {speed}"}


simulation_service = SimulationService(config_dir=Path("v1/config"), output_dir=Path("v1/results"))
