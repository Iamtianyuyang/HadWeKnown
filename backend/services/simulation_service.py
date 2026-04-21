from __future__ import annotations

import asyncio
import json
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

from backend.models.schemas import AgentState, DayUpdate
from backend.services.snapshot_service import SnapshotService
from backend.ws.manager import manager
from v1.agents.student_agent import StudentAgent
from v1.simulation.environment import HighSchoolEnvironment
from v1.simulation.run import _build_llm, _load_simulation_config, _resolve_run_params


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
        self.task: asyncio.Task | None = None

        self.agents: list[StudentAgent] = []
        self.llm: Any = None
        self.runtime: RuntimeConfig | None = None

        self.results_store: dict[str, dict[str, list[dict[str, Any]]]] = {"A": {}, "B": {}}
        self.timeline_payloads: dict[str, dict[str, Any]] = {}
        self.latest_day_update: dict[str, Any] | None = None
        self.regrets: dict[str, dict[str, Any]] = {}
        self.rewind_snapshot_path: Path | None = None

    @staticmethod
    def _entertainment_activity(decision: str) -> str:
        text = (decision or "").strip()
        if not text:
            return "未记录"
        keywords = {
            "娱乐放松": ["娱乐", "游戏", "刷视频", "追剧", "放松", "玩"],
            "体育运动": ["跑步", "运动", "打球", "健身"],
            "社交活动": ["聊天", "同学", "朋友", "社交"],
            "休息恢复": ["休息", "睡觉", "午休", "早睡"],
        }
        for label, words in keywords.items():
            if any(w in text for w in words):
                return label
        return "学习复盘"

    def load_agents(self, agents_dir: Path) -> list[dict[str, Any]]:
        files = sorted(agents_dir.glob("agent_*.yaml"))
        return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in files]

    def _build_agents(self, cfg: dict[str, Any], rng_seed: int | None) -> list[StudentAgent]:
        llm = _build_llm(cfg)
        agent_cfgs = self.load_agents(self.config_dir / "agents")
        score_model = cfg.get("score_model", {}) or {}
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
                "base_url": llm_cfg.get("base_url"),
                "model": llm_cfg.get("model"),
                "temperature": llm_cfg.get("temperature"),
                "max_tokens": llm_cfg.get("max_tokens"),
                "timeout_seconds": llm_cfg.get("timeout_seconds"),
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

        merged = {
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
        if merged["request_interval_seconds"] < 0:
            merged["request_interval_seconds"] = 0.0
        if merged["end_day"] < merged["start_day"]:
            merged["end_day"] = merged["start_day"]
        if merged["rewind_day"] < merged["start_day"]:
            merged["rewind_day"] = merged["start_day"]
        if merged["rewind_day"] > merged["end_day"]:
            merged["rewind_day"] = merged["end_day"]

        run_cfg.update(merged)
        raw["run"] = run_cfg
        cfg_path.write_text(yaml.safe_dump(raw, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return {"message": "参数已保存到 v1/config/simulation.yaml", "run": run_cfg}

    async def _run_timeline(self, timeline: str, start_day: int, end_day: int) -> dict[str, Any]:
        if self.runtime is None:
            raise RuntimeError("runtime not initialized")

        cfg = _load_simulation_config(self.config_dir)
        env = HighSchoolEnvironment(
            total_days=max(365, end_day + 1),
            start_date=self.runtime.start_date,
            rng_seed=self.runtime.rng_seed,
            environment_tuning=cfg.get("environment_tuning", {}) or {},
            score_model=cfg.get("score_model", {}) or {},
        )
        rng = random.Random(self.runtime.rng_seed)
        daily: list[dict[str, Any]] = []
        previous_daily_score: dict[str, float] = {
            a.id: float(a.custom_data_pool.get("score", 0.0)) for a in self.agents
        }

        for day in range(start_day, end_day + 1):
            while self.pause_flag:
                await asyncio.sleep(0.2)

            self.sim_state["current_day"] = day
            self.sim_state["timeline"] = timeline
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

            for agent in self.agents:
                env.apply_rest_effects(agent.custom_data_pool, day, profile=agent.profile)
                recent_scores = [d["score"] for d in daily if d["agent_id"] == agent.id][-30:]
                context = await env.get_context(agent.id, day=day, recent_scores=recent_scores, profile=agent.profile)
                decision = await agent.run(context)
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
                daily.append(row)
                previous_daily_score[agent.id] = current_score

                self.results_store[timeline].setdefault(agent.id, []).append(
                    {
                        "day": day,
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

                day_agents.append(
                    AgentState(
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
                    )
                )

                if rng.random() < env.peer_interaction_probability and len(self.agents) > 1:
                    peer = rng.choice([a for a in self.agents if a.id != agent.id])
                    await agent.interact_with_peer(peer)

                if self.runtime.request_interval_seconds > 0:
                    await asyncio.sleep(self.runtime.request_interval_seconds)

            update = DayUpdate(day=day, timeline=timeline, agents=day_agents, event=exam_label)
            self.latest_day_update = update.model_dump()
            await manager.broadcast(self.latest_day_update)

            env.advance()
            await asyncio.sleep(self.SPEED_DELAY.get(self.current_speed, 0.0))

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
        self.sim_state.update(
            {
                "status": "running",
                "timeline": "A",
                "current_day": self.runtime.start_day,
                "total_days": self.runtime.end_day,
                "total_agents": len(self.agents),
            }
        )
        self.results_store = {"A": {}, "B": {}}
        self.timeline_payloads = {}

        self.task = asyncio.create_task(self._run_a_flow())
        return {"message": f"Timeline A 已启动，共 {len(self.agents)} 个 Agent"}

    async def _run_a_flow(self) -> None:
        assert self.runtime is not None
        try:
            self.rewind_snapshot_path = None
            await self._run_timeline("A", self.runtime.start_day, self.runtime.end_day)
            self.sim_state["status"] = "done_a"
        except asyncio.CancelledError:
            return

    def launch_timeline_b(self) -> dict[str, Any]:
        if self.task and not self.task.done():
            return {"message": "当前仍在运行，无法回溯"}
        if not self.agents or self.runtime is None:
            return {"message": "请先运行 Timeline A"}

        self.pause_flag = False
        self.sim_state["status"] = "running"
        self.sim_state["timeline"] = "B"
        self.task = asyncio.create_task(self._run_b_flow())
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
        except asyncio.CancelledError:
            return

    def pause(self) -> dict[str, str]:
        self.pause_flag = True
        self.sim_state["status"] = "paused"
        return {"message": "已暂停"}

    def resume(self) -> dict[str, str]:
        self.pause_flag = False
        self.sim_state["status"] = "running"
        return {"message": "已恢复"}

    def stop(self) -> dict[str, str]:
        if self.task and not self.task.done():
            self.pause_flag = False
            self.task.cancel()
            self.sim_state["status"] = "stopped"
            return {"message": "已停止当前模拟"}
        if self.sim_state.get("status") == "paused":
            self.pause_flag = False
            self.sim_state["status"] = "stopped"
            return {"message": "已停止当前模拟"}
        return {"message": "当前没有运行中的模拟"}

    def reset(self) -> dict[str, str]:
        self.pause_flag = False
        self.sim_state.update({"status": "idle", "timeline": "A", "current_day": 0})
        self.latest_day_update = None
        return {"message": "已重置"}

    def set_speed(self, speed: str) -> dict[str, str]:
        if speed not in self.SPEED_DELAY:
            return {"message": f"非法速度: {speed}"}
        self.current_speed = speed
        return {"message": f"速度已切换为 {speed}"}


simulation_service = SimulationService(config_dir=Path("v1/config"), output_dir=Path("v1/results"))
