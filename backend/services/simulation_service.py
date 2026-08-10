from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Any

import yaml

from backend.models.schemas import AgentState, DaySummary, DayUpdate
from backend.services.replay_service import ReplayService
from backend.services.session_service import SessionService
from backend.services.simulation_controller import SimulationController
from backend.services.snapshot_service import SnapshotService
from backend.ws.manager import manager
from v1.agents.student_agent import StudentAgent
from v1.simulation.environment import HighSchoolEnvironment
from v1.simulation.run import _build_llm, _load_simulation_config, _resolve_run_params
from v1.simulation.llm import set_log_callback, set_log_context


def _decision_text(decision) -> str:
    """将 Decision 或 str 统一为可展示/可序列化文本。"""
    from v1.blocks.decision_schema import Decision
    if isinstance(decision, Decision):
        return decision.to_json()
    return str(decision or "").strip()




@dataclass
class RuntimeConfig:
    start_day: int
    end_day: int
    rewind_day: int
    start_date: str
    request_interval_seconds: float
    rng_seed: int | None


class SimulationService:

    def __init__(self, config_dir: Path, output_dir: Path) -> None:
        self.config_dir = config_dir
        self.output_dir = output_dir
        self.snapshot_service = SnapshotService()
        self.session_service = SessionService(output_dir, config_dir)
        self.session_service.set_runtime_getter(lambda: self.runtime)
        self.session_service.set_replay_days_getter(self.list_replay_days)
        self.replay_service = ReplayService(output_dir)
        self.replay_service.set_agents_getter(lambda: self.agents)
        self.replay_service.set_results_store_getter(lambda: self.results_store)
        self.replay_service.set_runtime_getter(lambda: self.runtime)
        self.replay_service.set_config_getter(self.get_public_config)
        
        self.sim_state: dict[str, Any] = {
            "status": "idle",
            "timeline": "A",
            "current_day": 0,
            "total_days": 365,
            "total_agents": 0,
        }
        
        self.controller = SimulationController()
        self.controller.set_state_ref(self.sim_state)
        self.controller.set_log_callback(self._push_log)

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
        self._load_teacher_interactions()
        self.logs: list[dict[str, Any]] = []
        self.log_seq: int = 0
        self._last_llm_call_count: int = 0

        # Set up log callback for LLM logs
        self._setup_llm_logging()

    # === 控制状态委托：统一读写 SimulationController，避免值拷贝不同步 ===
    # （此前在 __init__ 中值拷贝 controller 的 pause_flag/stop_requested 等，
    #   导致 pause/stop 后循环仍读旧值：暂停不生效、stop 状态误判为 error）

    @property
    def current_speed(self) -> str:
        return self.controller.current_speed

    @current_speed.setter
    def current_speed(self, value: str) -> None:
        self.controller.current_speed = value

    @property
    def pause_flag(self) -> bool:
        return self.controller.pause_flag

    @pause_flag.setter
    def pause_flag(self, value: bool) -> None:
        self.controller.pause_flag = value

    @property
    def step_once_budget(self) -> int:
        return self.controller.step_once_budget

    @step_once_budget.setter
    def step_once_budget(self, value: int) -> None:
        self.controller.step_once_budget = value

    @property
    def stop_requested(self) -> bool:
        return self.controller.stop_requested

    @stop_requested.setter
    def stop_requested(self, value: bool) -> None:
        self.controller.stop_requested = value

    @property
    def task(self):
        return self.controller.task

    @task.setter
    def task(self, value) -> None:
        self.controller.task = value

    @property
    def delay(self) -> float:
        return self.controller.delay

    def _setup_llm_logging(self) -> None:
        """Set up LLM log callback to forward logs to webui."""
        def _llm_log_callback(entry: dict[str, Any]) -> None:
            message = entry.get("message", "")
            # 仅转发日志；LLM 统计统一由 self.llm.stats() 提供（v1 BaseLLM）
            self._push_log(
                level=entry.get("level", "info"),
                message=message,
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
        # LLM 调用统计（来自 provider 的真实计数，替代日志文本解析）
        llm_total = int(getattr(self.llm, "call_count", 0)) if self.llm else 0
        llm_delta = max(0, llm_total - self._last_llm_call_count)
        self._last_llm_call_count = llm_total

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

    def get_llm_stats(self) -> dict[str, Any]:
        """获取 LLM 统计信息 — 直接来自 provider 的 stats()（v1 BaseLLM）。"""
        if not (self.llm and hasattr(self.llm, "stats")):
            return {
                "calls_total": 0,
                "errors_total": 0,
                "cache_hits_total": 0,
                "avg_latency": 0.0,
                "provider": "none",
            }

        s = self.llm.stats()
        stats = {
            "calls_total": s.get("call_count", 0),
            "errors_total": s.get("failed_requests", 0),
            "cache_hits_total": s.get("cache_hits", 0),
            "avg_latency": round(s.get("avg_latency_seconds", 0.0), 2),
            **s,
        }

        # 限流器状态（v1 BaseLLM 内置 rate_limiter）
        if hasattr(self.llm, "rate_limiter"):
            rl = self.llm.rate_limiter
            stats["rate_limiter"] = {
                "max_tokens": rl.max_tokens,
                "refill_rate": rl.refill_rate,
                "current_tokens": round(getattr(rl, "_tokens", 0.0), 1),
            }

        return stats

    def load_agents(self, agents_dir: Path) -> list[dict[str, Any]]:
        files = sorted(agents_dir.glob("agent_*.yaml"))
        return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in files]

    def _agent_states_from_timeline(self, key: str) -> list[dict[str, Any]] | None:
        """从指定时间线最后一天的 replay live_update 恢复 agent 状态。"""
        days = self.replay_days.get(key, []) or self.list_replay_days(key)
        if not days:
            return None
        payload = self.get_replay_day(key, max(days))
        if not payload:
            return None
        update = payload.get("live_update") or {}
        agents = update.get("agents", [])
        return agents if agents else None

    def list_agent_states(self, timeline: str = "current") -> list[dict[str, Any]]:
        """列出学生状态。

        timeline: current(进行中/最新线) / A / B。
        指定时间线时从该线最后一天的 replay live_update 恢复。
        """
        key = str(timeline).upper()
        if key in ("A", "B"):
            states = self._agent_states_from_timeline(key)
            if states is not None:
                return states
            return []
        if self.in_progress_day_update is not None:
            return self.in_progress_day_update.get("agents", [])
        if self.latest_day_update is not None:
            return self.latest_day_update.get("agents", [])
        return self.list_agent_roster()

    def get_agent(self, agent_id: str, timeline: str = "current") -> dict[str, Any] | None:
        """获取单个 agent 状态。

        timeline: current（进行中/最新线）/ A / B。指定时间线时从该线
        最后一天的 replay live_update 读取。
        """
        if str(timeline).upper() == "CURRENT":
            update = self.in_progress_day_update or self.latest_day_update
            if update:
                for agent in update.get("agents", []):
                    if agent.get("id") == agent_id:
                        return agent
            return None

        key = str(timeline).upper()
        if key not in {"A", "B"}:
            return None
        states = self._agent_states_from_timeline(key)
        if not states:
            return None
        for agent in states:
            if agent.get("id") == agent_id:
                return agent
        return None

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
        """获取所有学生的关系数据

        优先使用真实关系系统（RelationshipManager，模拟启用关系时注入）；
        未启用/无数据时回退到基于分数差的启发式（保持接口可用）。
        """
        agents_data = self.latest_day_update.get("agents", []) if self.latest_day_update else []
        if not agents_data:
            agents_data = self.list_agent_roster()

        if not agents_data:
            return {"students": [], "relationships": []}

        students = [
            {
                "id": agent.get("id"),
                "name": agent.get("name"),
                "score": float(agent.get("score", 0)),
                "mood": float(agent.get("mood", 0.5)),
            }
            for agent in agents_data
        ]

        # 真实关系系统：优先读取 agent 的 relationship_manager
        relationships: list[dict[str, Any]] = []
        manager_by_id = {
            a.id: a.relationship_manager for a in self.agents
            if getattr(a, "relationship_manager", None) is not None
        }
        if manager_by_id:
            seen: set[tuple[str, str]] = set()
            for agent_id, rm in manager_by_id.items():
                for rel in rm.relationships.values():
                    key = tuple(sorted((agent_id, rel.agent_id)))
                    if key in seen:
                        continue
                    seen.add(key)
                    relationships.append({
                        "source_id": agent_id,
                        "target_id": rel.agent_id,
                        "type": rel.relation_type.value,
                        "strength": round(rel.value, 3),
                    })

        # 回退：基于分数差的启发式
        if not relationships:
            for i, agent1 in enumerate(agents_data):
                for j, agent2 in enumerate(agents_data):
                    if i < j:
                        score_diff = abs(float(agent1.get("score", 0)) - float(agent2.get("score", 0)))
                        if score_diff < 50:
                            rel_type = "help"
                        elif score_diff > 100:
                            rel_type = "compete"
                        else:
                            rel_type = "social"
                        relationships.append({
                            "source_id": agent1.get("id"),
                            "target_id": agent2.get("id"),
                            "type": rel_type,
                            "strength": 1,
                        })

        return {"students": students, "relationships": relationships}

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

    def _teacher_file_path(self) -> Path:
        return self.output_dir / "teacher_interactions.json"

    def _load_teacher_interactions(self) -> None:
        """启动时从磁盘加载老师互动（重启不丢失）。"""
        try:
            path = self._teacher_file_path()
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                for key in ("A", "B"):
                    self.teacher_interactions.setdefault(key, []).extend(data.get(key, []))
        except Exception:
            pass

    def _save_teacher_interactions(self) -> None:
        try:
            self._teacher_file_path().write_text(
                json.dumps(self.teacher_interactions, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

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
        self._save_teacher_interactions()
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
            last_decision=_decision_text(decision) if decision else (row or {}).get("decision") or "本日决策生成中",
            future_memory=(row or {}).get("future_memory", data.get("future_memory")),
            recent_teacher_interactions=recent_teacher,
        )







    def _build_agents(self, cfg: dict[str, Any], rng_seed: int | None) -> list[StudentAgent]:
        from v1.simulation.factor_graph import FactorGraph
        llm = _build_llm(cfg)
        agent_cfgs = self.load_agents(self.config_dir / "agents")
        score_model = cfg.get("score_model", {}) or {}
        factor_graph = FactorGraph()
        # 记忆落盘目录（与 CLI 对齐；会话保存时随 memory 目录一起复制）
        memory_dir = self.output_dir / "memory"
        memory_dir.mkdir(parents=True, exist_ok=True)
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
                    memory_dir=memory_dir,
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

    # === 回放数据管理（委托给 ReplayService） ===

    def _prepare_replay_dir(self, timeline: str, clear: bool = False) -> Path:
        return self.replay_service.prepare_dir(timeline, clear=clear)

    def _persist_day_replay(self, timeline: str, day: int, day_payload: dict[str, Any]) -> None:
        self.replay_service.persist_day(timeline, day, day_payload)
        self.replay_days = self.replay_service.replay_days

    def _build_rich_day_replay_payload(self, timeline, day, exam_label, day_rows, live_update):
        return self.replay_service.build_day_payload(timeline, day, exam_label, day_rows, live_update)

    def list_replay_days(self, timeline: str) -> list[int]:
        return self.replay_service.list_days(timeline)

    def get_replay_day(self, timeline: str, day: int) -> dict[str, Any] | None:
        return self.replay_service.get_day(timeline, day)

    # === 回放会话管理（委托给 SessionService） ===

    def create_session(self, name: str | None = None, description: str = "") -> dict[str, Any]:
        return self.session_service.create(name=name, description=description)

    def list_sessions(self) -> list[dict[str, Any]]:
        return self.session_service.list_all()

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        return self.session_service.get(session_id)

    def save_current_to_session(self, session_id: str | None = None, name: str | None = None) -> dict[str, Any]:
        # 只保存本次运行实际产生的时间线（timeline_payloads 在 launch 时重置，
        # 避免旧残留 timeline_b 目录被复制进新会话）
        timelines = [k.lower() for k in ("A", "B") if self.timeline_payloads.get(k)]
        return self.session_service.save_current(
            session_id=session_id, name=name, timelines=timelines
        )

    async def load_session(self, session_id: str) -> bool:
        """加载会话并重建运行环境（内存数据 + agents + runtime + rewind 快照），
        使回放数据接口可用、且可基于 rewind 点继续 Timeline B。"""
        success = self.session_service.load(session_id)
        if success:
            meta = self.session_service.get(session_id)
            await self._rebuild_memory_from_output(meta)
        return success

    async def _rebuild_memory_from_output(self, meta: dict[str, Any] | None = None) -> None:
        """从 output_dir 的 results.json / replay 重建内存数据。

        加载会话只恢复文件；此方法重建 results_store / timeline_payloads /
        latest_day_update，使 history / heatmap / day-summary 等内存接口可用。
        """
        self.results_store = {"A": {}, "B": {}}
        self.timeline_payloads = {}
        for timeline in ("A", "B"):
            path = self.output_dir / f"timeline_{timeline.lower()}" / "results.json"
            if not path.exists():
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            self.timeline_payloads[timeline] = payload
            for row in payload.get("daily", []):
                aid = row.get("agent_id")
                if not aid:
                    continue
                self.results_store[timeline].setdefault(aid, []).append({
                    "day": row.get("day"),
                    "name": row.get("name"),
                    "score": row.get("daily_score"),
                    "exam_score": row.get("exam_score"),
                    "mood": row.get("mood"),
                    "score_delta": row.get("score_delta"),
                    "anxiety_level": row.get("anxiety_level"),
                    "sleep_hours": row.get("sleep_hours"),
                    "study_hours": row.get("study_hours"),
                    "entertainment_activity": row.get("entertainment_activity"),
                    "decision": row.get("decision"),
                    "future_memory": row.get("future_memory"),
                    "exam_label": row.get("exam_label"),
                })

        # 重建 replay 索引与最新日状态（供 get_agent / day-summary 使用）
        self.replay_days = {"A": [], "B": []}
        for timeline in ("A", "B"):
            self.replay_days[timeline] = self.replay_service.list_days(timeline)
        self.latest_day_update = None
        self.in_progress_day_update = None
        for timeline in ("A", "B"):
            days = self.replay_days.get(timeline, [])
            if not days:
                continue
            payload = self.get_replay_day(timeline, max(days))
            if payload and payload.get("live_update"):
                self.latest_day_update = payload["live_update"]

        # sim_state 摘要（供前端状态机）
        if self.timeline_payloads:
            a_payload = self.timeline_payloads.get("A")
            if a_payload:
                has_b = "B" in self.timeline_payloads
                self.sim_state.update({
                    "status": "done" if has_b else "done_a",
                    "timeline": "B" if has_b else "A",
                    "current_day": int(a_payload.get("end_day") or 0),
                    "total_days": int(a_payload.get("end_day") or 0),
                    "total_agents": len(self.results_store.get("A", {})),
                })

        # === 重建运行环境（此前缺失：加载会话后 runtime/agents 为 None，
        #    导致 rollback 被拒、无法继续 B 线） ===
        if meta:
            self.runtime = RuntimeConfig(
                start_day=int(meta.get("start_day", 0)),
                end_day=int(meta.get("end_day", 0)),
                rewind_day=int(meta.get("rewind_day", 0)),
                start_date=str(meta.get("start_date", "2024-08-01")),
                request_interval_seconds=0.0,
                rng_seed=meta.get("rng_seed"),
            )
            cfg = _load_simulation_config(self.config_dir)
            self.agents = self._build_agents(cfg, self.runtime.rng_seed)
            self.llm_max_concurrency = self._resolve_llm_concurrency(cfg)
            self.llm_enable_batch, self.llm_batch_size = self._resolve_llm_batch_config(cfg)
            self.sim_state["total_agents"] = len(self.agents)
            # rewind 快照路径（按 rewind_day 精确匹配，避免旧残留快照）
            snap_dir = self.output_dir / "snapshots"
            expected = snap_dir / f"day_{self.runtime.rewind_day:03d}_rewind.json"
            self.rewind_snapshot_path = expected if expected.exists() else None
            # 将 agents 恢复到 rewind 点状态（B 线起点与 A 线回溯点一致）
            if self.rewind_snapshot_path is not None:
                try:
                    await self.snapshot_service.load(self.agents, self.rewind_snapshot_path)
                except Exception:
                    pass

    def delete_session(self, session_id: str) -> bool:
        return self.session_service.delete(session_id)

    def _prune_auto_sessions(self, keep: int = 3) -> None:
        """限制自动保存（auto_* 前缀）会话数量，避免无限累积。"""
        try:
            auto = [
                s for s in self.session_service.list_all()
                if (s.get("name") or "").startswith(("auto_run_", "auto_complete_"))
            ]
            for s in sorted(auto, key=lambda x: x.get("created_at", ""), reverse=True)[keep:]:
                self.session_service.delete(s["id"])
        except Exception:
            pass

    def get_session_replay_day(self, session_id: str, timeline: str, day: int) -> dict[str, Any] | None:
        return self.session_service.get_replay_day(session_id, timeline, day)

    def list_session_replay_days(self, session_id: str, timeline: str) -> list[int]:
        return self.session_service.list_replay_days(session_id, timeline)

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
        return {"message": f"参数已保存到 {cfg_path}", "run": run_cfg, "llm_request": llm_cfg}

    async def _run_timeline(self, timeline: str, start_day: int, end_day: int) -> dict[str, Any]:
        """通过统一引擎执行一条时间线；事件 handler 负责广播/落盘/日志。"""
        if self.runtime is None:
            raise RuntimeError("runtime not initialized")

        from v1.simulation.engine import SimulationEngine
        from v1.simulation.event_bus import (
            AGENT_RETRYING,
            AGENT_UPDATED,
            DAY_COMPLETED,
            DAY_STARTED,
            EventBus,
            TIMELINE_COMPLETED,
        )
        from v1.scenarios.config import ScenarioConfig
        from v1.simulation.random_events import RandomEventPool

        cfg = _load_simulation_config(self.config_dir)
        scfg = ScenarioConfig.build_default()
        env = HighSchoolEnvironment(
            total_days=max(scfg.time.total_days, end_day + 1),
            start_date=self.runtime.start_date,
            rng_seed=self.runtime.rng_seed,
            environment_tuning=cfg.get("environment_tuning", {}) or {},
            score_model=cfg.get("score_model", {}) or {},
            random_event_pool=RandomEventPool(),
        )

        # 当日状态（事件 handler 之间共享）
        self._day_timeline = timeline
        self._day_exam_label: str | None = None
        # agent_id -> row；day_completed 时按 agents 顺序生成列表（稳定行序）
        self._day_rows: dict[str, dict[str, Any]] = {}
        self._day_partial_states: dict[str, AgentState] = {}

        bus = EventBus()
        bus.on(DAY_STARTED, self._on_day_started)
        bus.on(AGENT_UPDATED, self._on_agent_updated)
        bus.on(AGENT_RETRYING, self._on_agent_retrying)
        bus.on(DAY_COMPLETED, self._on_day_completed)
        bus.on(TIMELINE_COMPLETED, self._on_timeline_completed)

        engine = SimulationEngine(
            env=env,
            event_bus=bus,
            controller=self.controller,
            rng_seed=self.runtime.rng_seed,
        )
        return await engine.run_timeline(
            self.agents,
            timeline=timeline,
            start_day=start_day,
            end_day=end_day,
            request_interval_seconds=self.runtime.request_interval_seconds,
            llm_max_concurrency=self.llm_max_concurrency,
            llm_enable_batch=self.llm_enable_batch,
            llm_batch_size=self.llm_batch_size,
            snapshot_callback=self._maybe_save_rewind_snapshot,
            rewind_day=self.runtime.rewind_day,
            enable_relationships=True,
        )

    # === 引擎事件 handlers（广播/落盘/日志等副作用） ===

    async def _maybe_save_rewind_snapshot(self, day: int, agents: list) -> None:
        """A 线推进到回溯点时保存快照。"""
        if (
            self._day_timeline == "A"
            and self.runtime is not None
            and self.rewind_snapshot_path is None
            and day == self.runtime.rewind_day
        ):
            self.rewind_snapshot_path = await self.snapshot_service.save(
                self.agents,
                tag=f"day_{self.runtime.rewind_day:03d}_rewind",
                base_dir=self.output_dir / "snapshots",
            )

    async def _on_day_started(self, data: dict[str, Any]) -> None:
        """广播当日初始状态（所有 agent 显示"等待决策"）。"""
        timeline, day, exam_label = data["timeline"], data["day"], data["exam_label"]
        self.sim_state["current_day"] = day
        self.sim_state["timeline"] = timeline
        self._update_llm_log_context()
        self._push_log("info", f"Day {day} 开始", timeline=timeline, day=day)
        self._day_exam_label = exam_label
        self._day_rows = {}
        self._day_partial_states = {
            agent.id: self._build_runtime_agent_state(agent, day)
            for agent in self.agents
        }
        update = DayUpdate(
            day=day,
            timeline=timeline,
            agents=list(self._day_partial_states.values()),
            event=exam_label,
        ).model_dump()
        await manager.broadcast(update)

    def _row_to_state(self, agent: StudentAgent, row: dict[str, Any], day: int) -> AgentState:
        """引擎结果行 -> 前端 AgentState（含老师互动注入）。"""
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
        pool = agent.custom_data_pool
        return AgentState(
            id=agent.id,
            name=agent.name,
            archetype=agent.profile.get("archetype", ""),
            score=float(row.get("daily_score", 0.0)),
            mood=float(row.get("mood", 0.5)),
            study_hours=float(row.get("study_hours", 8.0)),
            exam_score=row.get("exam_score"),
            score_delta=row.get("score_delta", 0.0),
            anxiety_level=float(row.get("anxiety_level", 0.5)),
            sleep_hours=float(row.get("sleep_hours", 6.5)),
            entertainment_activity=row.get("entertainment_activity"),
            subject_scores=row.get("subject_scores"),
            weak_subjects=row.get("weak_subjects"),
            cheating_result=row.get("cheating_result"),
            emotional_valence=row.get("emotional_valence"),
            exam_difficulty=row.get("exam_difficulty") or pool.get("exam_difficulty"),
            day=day,
            last_decision=row.get("decision"),
            future_memory=row.get("future_memory"),
            motivation=float(row.get("motivation", pool.get("motivation", 0.6))),
            confidence=float(row.get("confidence", pool.get("confidence", 0.55))),
            stress_response=str(pool.get("stress_response", "stabilizing")),
            teacher_trust=float(pool.get("teacher_trust", 0.5)),
            strategy_clarity=float(row.get("strategy_clarity", pool.get("strategy_clarity", 0.5))),
            fatigue=float(row.get("fatigue", pool.get("fatigue", 0.35))),
            discipline_risk=float(row.get("discipline_risk", pool.get("discipline_risk", 0.3))),
            support_need=float(pool.get("support_need", 0.4)),
            recent_teacher_interactions=recent_teacher or None,
        )

    async def _on_agent_updated(self, data: dict[str, Any]) -> None:
        """单个 agent 决策完成：写 store、更新部分状态、广播进度。"""
        timeline, day = data["timeline"], data["day"]
        agent_id, row = data["agent_id"], data["row"]
        agent = next((a for a in self.agents if a.id == agent_id), None)
        if agent is None:
            return

        if row.get("retried"):
            if row.get("retry_fallback"):
                self._push_log(
                    "warn", f"{agent.name} 的请求重试仍失败，已使用默认决策",
                    timeline=timeline, day=day, agent_id=agent_id,
                )
            else:
                self._push_log(
                    "info", f"{agent.name} 的失败请求重试成功",
                    timeline=timeline, day=day, agent_id=agent_id,
                )

        self.results_store[timeline].setdefault(agent_id, []).append(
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
        self._day_rows[agent_id] = row
        self._day_partial_states[agent_id] = self._row_to_state(agent, row, day)
        update = DayUpdate(
            day=day,
            timeline=timeline,
            agents=list(self._day_partial_states.values()),
            event=self._day_exam_label,
            events=[self._day_exam_label] if self._day_exam_label else None,
            day_summary=self.compute_day_summary(
                [s.model_dump() for s in self._day_partial_states.values()],
                timeline=timeline,
                day=day,
            ),
        ).model_dump()
        await manager.broadcast(update)

    async def _on_agent_retrying(self, data: dict[str, Any]) -> None:
        """agent 首轮请求失败，标记为待重试并广播。"""
        timeline, day = data["timeline"], data["day"]
        agent_id = data["agent_id"]
        self._push_log(
            "warn", f"{agent_id} 首轮请求失败，准备重试: {data.get('reason', '')}",
            timeline=timeline, day=day, agent_id=agent_id,
        )
        agent = next((a for a in self.agents if a.id == agent_id), None)
        if agent is not None:
            self._day_partial_states[agent_id] = self._build_runtime_agent_state(
                agent, day, decision="本轮结束后重试"
            )
            update = DayUpdate(
                day=day,
                timeline=timeline,
                agents=list(self._day_partial_states.values()),
                event=self._day_exam_label,
            ).model_dump()
            await manager.broadcast(update)

    async def _on_day_completed(self, data: dict[str, Any]) -> None:
        """当日完成：事件索引、最终广播、replay 落盘、日志、单步暂停。"""
        timeline, day = data["timeline"], data["day"]
        exam_label = self._day_exam_label
        if exam_label:
            self.day_events_index[timeline].append(
                {
                    "day": day,
                    "timeline": timeline,
                    "name": exam_label,
                    "type": "exam" if "考" in exam_label else "event",
                }
            )
        day_agents = list(self._day_partial_states.values())
        update = DayUpdate(
            day=day,
            timeline=timeline,
            agents=day_agents,
            event=exam_label,
            events=[exam_label] if exam_label else None,
            day_summary=self.compute_day_summary(
                [a.model_dump() for a in day_agents], timeline=timeline, day=day
            ),
        )
        self.latest_day_update = update.model_dump()
        self.in_progress_day_update = None
        # 按 agents 顺序稳定排序后落盘（replay 行序确定）
        day_rows_ordered = [
            self._day_rows[a.id] for a in self.agents if a.id in self._day_rows
        ]
        rich_day_payload = self._build_rich_day_replay_payload(
            timeline=timeline,
            day=day,
            exam_label=exam_label,
            day_rows=day_rows_ordered,
            live_update=self.latest_day_update,
        )
        self._persist_day_replay(timeline, day, rich_day_payload)
        await manager.broadcast(self.latest_day_update)
        # 记忆落盘（与 CLI 对齐）
        for agent in self.agents:
            if hasattr(agent.memory, "_save_to_file"):
                agent.memory._save_to_file()
        self._push_log(
            "info", f"Day {day} 完成", timeline=timeline, day=day,
            agents=len(day_agents), event=exam_label,
        )
        if data.get("single_step_mode") and self.runtime is not None and day < self.runtime.end_day:
            self.sim_state["status"] = "paused"
            self._push_log(
                "info", f"单步执行完成，已暂停（下一天: {day + 1}）", timeline=timeline, day=day,
            )

    async def _on_timeline_completed(self, data: dict[str, Any]) -> None:
        """时间线完成：results.json 落盘。"""
        timeline = data["timeline"]
        payload = data["payload"]
        out = self.output_dir / f"timeline_{timeline.lower()}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "results.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self.timeline_payloads[timeline] = payload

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
        # 新一轮模拟清空上一轮的老师互动（避免污染新结果）
        self.teacher_interactions = {"A": [], "B": []}
        try:
            tpath = self._teacher_file_path()
            if tpath.exists():
                tpath.unlink()
        except Exception:
            pass

        self.runtime = self._resolve_runtime(
            start_day,
            end_day,
            rewind_day,
            start_date=start_date,
            request_interval_seconds=request_interval_seconds,
            rng_seed=rng_seed,
        )
        # 显式提示 rewind_day 被 clamp（_resolve_run_params 会静默修正到 [start, end]）
        if rewind_day is not None and self.runtime.rewind_day != int(rewind_day):
            return {
                "message": (
                    f"rewind_day={int(rewind_day)} 超出模拟范围 "
                    f"[{self.runtime.start_day}, {self.runtime.end_day}]，"
                    f"已修正为 {self.runtime.rewind_day}；如需回溯请调整 end_day"
                )
            }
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
        # Reset LLM call counter
        self._last_llm_call_count = 0
        # Update LLM log context
        self._update_llm_log_context()
        self.results_store = {"A": {}, "B": {}}
        self.timeline_payloads = {}
        self.day_events_index = {"A": [], "B": []}
        self._prepare_replay_dir("A", clear=True)
        self._prepare_replay_dir("B", clear=True)

        # 测试模式下使用最快速度
        # rule_based / mock provider 均为本地确定性实现，无需等待真实 API，直接拉满速度
        if self.llm and getattr(self.llm, 'provider', '') in ('mock', 'rule_based'):
            self.controller.set_speed('max')
        self.task = asyncio.create_task(self._run_a_flow())
        self.controller.task = self.task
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
            # 自动保存 Timeline A 到会话（限量，避免无限累积）
            try:
                session = self.save_current_to_session(name=f"auto_run_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
                self._prune_auto_sessions(keep=3)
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
        if self.sim_state.get("status") != "done_a":
            return {
                "message": f"Timeline A 未完成（当前状态: {self.sim_state.get('status')}），无法回溯"
            }
        if self.rewind_snapshot_path is None:
            return {
                "message": (
                    f"A 线未在回溯点 day {self.runtime.rewind_day} 保存快照"
                    f"（end_day={self.runtime.end_day} 需 >= rewind_day），无法回溯"
                )
            }

        self.pause_flag = False
        self.in_progress_day_update = None
        self.stop_requested = False
        self.sim_state["status"] = "running"
        self.sim_state["timeline"] = "B"
        self._prepare_replay_dir("B", clear=True)
        self.task = asyncio.create_task(self._run_b_flow())
        self.controller.task = self.task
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
            # 自动保存完整 A/B 流程到会话（限量，避免无限累积）
            try:
                session = self.save_current_to_session(name=f"auto_complete_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
                self._prune_auto_sessions(keep=3)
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

    # === 仿真控制（委托给 SimulationController） ===

    def pause(self) -> dict[str, str]:
        return self.controller.pause()

    def resume(self) -> dict[str, str]:
        return self.controller.resume()

    def step_once(self) -> dict[str, str]:
        return self.controller.step_once()

    def stop(self) -> dict[str, str]:
        result = self.controller.stop()
        self.in_progress_day_update = None
        return result

    async def reset(self) -> dict[str, str]:
        """停止并重置所有状态（运行中先取消任务并等待其结束，避免竞态）。"""
        if self.task and not self.task.done():
            self.controller.stop()
            try:
                await self.task
            except (asyncio.CancelledError, Exception):
                pass

        def _extra_reset():
            self.latest_day_update = None
            self.in_progress_day_update = None
            self.day_events_index = {"A": [], "B": []}
            self.teacher_interactions = {"A": [], "B": []}
            try:
                path = self._teacher_file_path()
                if path.exists():
                    path.unlink()
            except Exception:
                pass
            self.results_store = {"A": {}, "B": {}}
            self.timeline_payloads = {}
            self.logs = []
            self.log_seq = 0
            self._last_llm_call_count = 0
        return self.controller.reset(extra_reset=_extra_reset)

    def set_speed(self, speed: str) -> dict[str, str]:
        result = self.controller.set_speed(speed)
        self.current_speed = self.controller.current_speed
        return result


# 模块级单例（多实例部署可通过环境变量指定各自目录）
simulation_service = SimulationService(
    config_dir=Path(os.environ.get("HWK_CONFIG_DIR", "v1/config")),
    output_dir=Path(os.environ.get("HWK_OUTPUT_DIR", "v1/results")),
)
