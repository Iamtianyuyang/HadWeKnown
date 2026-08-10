from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _is_episodic_memory(memory: Any) -> bool:
    return hasattr(memory, "window") and hasattr(memory, "archive") and hasattr(memory, "emotional_index")


async def save_snapshot(agents: list[Any], tag: str, base_dir: str | Path = "v1/results/snapshots") -> Path:
    snapshot: dict[str, Any] = {}
    for agent in agents:
        memory_data: Any = await agent.memory.get_all_messages()
        if _is_episodic_memory(agent.memory):
            memory_data = {
                "type": "episodic",
                "window": [
                    {
                        "day": e.day,
                        "decision": e.decision,
                        "context": e.context,
                        "mood": e.mood,
                        "anxiety": e.anxiety,
                        "score": e.score,
                        "subject_deltas": e.subject_deltas,
                        "event_tags": e.event_tags,
                        "emotional_valence": e.emotional_valence,
                    }
                    for e in agent.memory.window
                ],
                "archive": [
                    {
                        "period_start": s.period_start,
                        "period_end": s.period_end,
                        "summary_text": s.summary_text,
                        "avg_mood": s.avg_mood,
                        "avg_anxiety": s.avg_anxiety,
                        "score_start": s.score_start,
                        "score_end": s.score_end,
                        "key_events": s.key_events,
                        "emotional_valence": s.emotional_valence,
                        "dominant_subject": s.dominant_subject,
                        "cheating_count": s.cheating_count,
                        "super_performance_count": s.super_performance_count,
                    }
                    for s in agent.memory.archive
                ],
                "emotional_index": {
                    "key_events": [
                        {"day": ke.day, "event_type": ke.event_type, "intensity": ke.intensity}
                        for ke in agent.memory.emotional_index.key_events
                    ],
                    "mood_trajectory": [
                        {"day": tp.day, "value": tp.value}
                        for tp in agent.memory.emotional_index.mood_trajectory
                    ],
                    "anxiety_peaks": [
                        {"day": ap.day, "value": ap.value, "trigger": ap.trigger}
                        for ap in agent.memory.emotional_index.anxiety_peaks
                    ],
                },
            }
        rm = getattr(agent, "relationship_manager", None)
        # 附带 score_model，供恢复时重建 subject_manager（科目分数随快照回滚）
        score_model = getattr(getattr(agent, "study_block", None), "_score_model", None) or {}
        snapshot[agent.id] = {
            "profile": agent.profile,
            "data_pool": dict(agent.custom_data_pool),
            "memory": memory_data,
            "relationship_manager": rm.to_dict() if rm is not None else None,
            "score_model": dict(score_model),
        }

    base_path = Path(base_dir)
    base_path.mkdir(parents=True, exist_ok=True)
    path = base_path / f"{tag}.json"
    path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


async def load_snapshot(path: str | Path, agents: list[Any]) -> None:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    for agent in agents:
        data = payload[agent.id]
        agent.custom_data_pool.clear()
        agent.custom_data_pool.update(data["data_pool"])
        # 恢复关系系统状态（A 线 rewind 点的关系网络；无则清空）
        rm_data = data.get("relationship_manager")
        if rm_data is not None:
            from v1.simulation.relationship import RelationshipManager
            agent.relationship_manager = RelationshipManager.from_dict(rm_data)
        else:
            agent.relationship_manager = None

        # 重建 subject_manager：科目分数必须回到快照点
        # （此前只恢复 data_pool，subject_manager 仍停留在 A 线末尾状态，
        #  导致 B 线起点科目分数错误）
        subjects_raw = agent.custom_data_pool.get("subjects")
        if isinstance(subjects_raw, dict) and subjects_raw:
            first_val = next(iter(subjects_raw.values()))
            if isinstance(first_val, dict):  # SubjectState dicts
                initial_scores = {
                    name: float(d.get("score", 0.0)) for name, d in subjects_raw.items()
                }
            else:  # bare numbers
                initial_scores = {name: float(v) for name, v in subjects_raw.items()}
            from v1.blocks.subject_manager import SubjectManager
            agent.subject_manager = SubjectManager(
                initial_scores=initial_scores,
                score_model=data.get("score_model") or {},
                config=getattr(agent, "_config", None),
            )
        await agent.memory.clear()
        mem_data = data.get("memory", [])
        if isinstance(mem_data, dict) and mem_data.get("type") == "episodic":
            if _is_episodic_memory(agent.memory):
                for entry_dict in mem_data.get("window", []):
                    from v1.memory.episodic_memory import MemoryEntry
                    agent.memory.add_entry(
                        MemoryEntry(
                            day=int(entry_dict["day"]),
                            decision=entry_dict["decision"],
                            context=entry_dict["context"],
                            mood=float(entry_dict["mood"]),
                            anxiety=float(entry_dict["anxiety"]),
                            score=float(entry_dict["score"]),
                            subject_deltas=dict(entry_dict.get("subject_deltas", {})),
                            event_tags=list(entry_dict.get("event_tags", [])),
                            emotional_valence=float(entry_dict.get("emotional_valence", 0)),
                        )
                    )
                for summary_dict in mem_data.get("archive", []):
                    from v1.memory.episodic_memory import MemorySummary
                    agent.memory.archive.append(
                        MemorySummary(
                            period_start=int(summary_dict["period_start"]),
                            period_end=int(summary_dict["period_end"]),
                            summary_text=summary_dict["summary_text"],
                            avg_mood=float(summary_dict["avg_mood"]),
                            avg_anxiety=float(summary_dict["avg_anxiety"]),
                            score_start=float(summary_dict["score_start"]),
                            score_end=float(summary_dict["score_end"]),
                            key_events=list(summary_dict.get("key_events", [])),
                            emotional_valence=float(summary_dict.get("emotional_valence", 0)),
                            dominant_subject=summary_dict.get("dominant_subject", ""),
                            cheating_count=int(summary_dict.get("cheating_count", 0)),
                            super_performance_count=int(summary_dict.get("super_performance_count", 0)),
                        )
                    )
                for ke_dict in mem_data.get("emotional_index", {}).get("key_events", []):
                    from v1.memory.episodic_memory import KeyEvent
                    agent.memory.emotional_index.key_events.append(
                        KeyEvent(
                            day=int(ke_dict["day"]),
                            event_type=ke_dict["event_type"],
                            intensity=float(ke_dict["intensity"]),
                        )
                    )
                for tp_dict in mem_data.get("emotional_index", {}).get("mood_trajectory", []):
                    from v1.memory.episodic_memory import TrajectoryPoint
                    agent.memory.emotional_index.mood_trajectory.append(
                        TrajectoryPoint(
                            day=int(tp_dict["day"]),
                            value=float(tp_dict["value"]),
                        )
                    )
                for ap_dict in mem_data.get("emotional_index", {}).get("anxiety_peaks", []):
                    from v1.memory.episodic_memory import AnxietyPeak
                    agent.memory.emotional_index.anxiety_peaks.append(
                        AnxietyPeak(
                            day=int(ap_dict["day"]),
                            value=float(ap_dict["value"]),
                            trigger=ap_dict["trigger"],
                        )
                    )
            else:
                for msg in mem_data.get("window", []):
                    await agent.memory.add_message(role="agent", content=msg.get("decision", ""))
        else:
            for msg in mem_data:
                await agent.memory.add_message(**msg)
