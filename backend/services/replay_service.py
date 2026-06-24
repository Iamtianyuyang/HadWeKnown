from __future__ import annotations

import json
import shutil
from datetime import date, timedelta, datetime
from pathlib import Path
from typing import Any


class ReplayService:
    """回放数据管理服务。

    职责：回放目录管理、每日数据持久化、回放数据读取。
    从 SimulationService 中提取。
    """

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.replay_days: dict[str, list[int]] = {"A": [], "B": []}
        self._agents_getter: Any = None
        self._results_store_getter: Any = None
        self._runtime_getter: Any = None
        self._config_getter: Any = None

    def set_agents_getter(self, getter) -> None:
        self._agents_getter = getter

    def set_results_store_getter(self, getter) -> None:
        self._results_store_getter = getter

    def set_runtime_getter(self, getter) -> None:
        self._runtime_getter = getter

    def set_config_getter(self, getter) -> None:
        self._config_getter = getter

    def prepare_dir(self, timeline: str, clear: bool = False) -> Path:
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

    def persist_day(self, timeline: str, day: int, day_payload: dict[str, Any]) -> None:
        replay_dir = self.prepare_dir(timeline, clear=False)
        (replay_dir / f"day_{day:03d}.json").write_text(
            json.dumps(day_payload, ensure_ascii=False, indent=2), encoding="utf-8",
        )
        if day not in self.replay_days[timeline]:
            self.replay_days[timeline].append(day)
            self.replay_days[timeline].sort()
        (replay_dir / "index.json").write_text(
            json.dumps({"timeline": timeline, "days": self.replay_days[timeline]}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def build_day_payload(
        self,
        timeline: str,
        day: int,
        exam_label: str | None,
        day_rows: list[dict[str, Any]],
        live_update: dict[str, Any],
    ) -> dict[str, Any]:
        agents = self._agents_getter() if self._agents_getter else []
        results_store = self._results_store_getter() if self._results_store_getter else {"A": {}, "B": {}}
        runtime = self._runtime_getter() if self._runtime_getter else None
        config_getter = self._config_getter
        run_cfg = config_getter() if config_getter else {}

        day_date = None
        if runtime is not None:
            try:
                day_date = (date.fromisoformat(runtime.start_date) + timedelta(days=day)).isoformat()
            except Exception:
                day_date = None

        n = max(1, len(day_rows))
        avg_score = round(sum(float(r.get("daily_score", 0.0)) for r in day_rows) / n, 2)
        avg_mood = round(sum(float(r.get("mood", 0.0)) for r in day_rows) / n, 4)
        avg_anxiety = round(sum(float(r.get("anxiety_level", 0.0)) for r in day_rows) / n, 4)
        avg_sleep = round(sum(float(r.get("sleep_hours", 0.0)) for r in day_rows) / n, 2)
        avg_study = round(sum(float(r.get("study_hours", 0.0)) for r in day_rows) / n, 2)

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
        agents_payload = []
        for agent in agents:
            aid = agent.id
            today_row = row_by_id.get(aid, {})
            history_rows = list(results_store.get(timeline, {}).get(aid, []))
            agents_payload.append({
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
            })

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

    def list_days(self, timeline: str) -> list[int]:
        key = str(timeline).upper()
        if key not in {"A", "B"}:
            return []
        replay_dir = self.prepare_dir(key, clear=False)
        index_path = replay_dir / "index.json"
        if index_path.exists():
            try:
                payload = json.loads(index_path.read_text(encoding="utf-8"))
                return [int(d) for d in payload.get("days", [])]
            except Exception:
                return list(self.replay_days.get(key, []))
        return list(self.replay_days.get(key, []))

    def get_day(self, timeline: str, day: int) -> dict[str, Any] | None:
        key = str(timeline).upper()
        if key not in {"A", "B"}:
            return None
        replay_dir = self.prepare_dir(key, clear=False)
        day_file = replay_dir / f"day_{int(day):03d}.json"
        if not day_file.exists():
            return None
        return json.loads(day_file.read_text(encoding="utf-8"))
