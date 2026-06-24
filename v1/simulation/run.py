from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values

from v1.agents.student_agent import StudentAgent
from v1.analysis.compare import compare_timelines
from v1.analysis.report import write_final_report
from v1.analysis.visualize import render_figures
from v1.memory.inject import generate_regret, inject_future_memory
from v1.memory.snapshot import load_snapshot, save_snapshot
from v1.simulation.environment import HighSchoolEnvironment
from v1.simulation.factor_graph import FactorGraph
from v1.simulation.llm import MockLLM, OpenAICompatConfig, OpenAICompatibleLLM, RuleBasedLLM
from v1.simulation.random_events import RandomEventPool
from v1.teacher.interaction import build_teacher_interaction

_ENV_VAR_PATTERN = re.compile(r"^\$\{([A-Za-z_][A-Za-z0-9_]*)\}$")


def _to_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "on"}
    return bool(value)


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


def _load_simulation_config(config_dir: Path) -> dict[str, Any]:
    cfg_path = config_dir / "simulation.yaml"
    if not cfg_path.exists():
        return {}
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}

    env_map: dict[str, str] = {}
    env_file = Path(".env")
    if env_file.exists():
        env_map.update({k: str(v) for k, v in dotenv_values(env_file).items() if k and v is not None})
    env_map.update({k: v for k, v in os.environ.items()})

    def _expand(value: Any) -> Any:
        if isinstance(value, dict):
            return {k: _expand(v) for k, v in value.items()}
        if isinstance(value, list):
            return [_expand(v) for v in value]
        if isinstance(value, str):
            m = _ENV_VAR_PATTERN.match(value.strip())
            if m:
                return env_map.get(m.group(1), value)
        return value

    return _expand(raw)


def _build_llm(cfg: dict[str, Any]):
    llm_cfg = cfg.get("llm_request", {}) or {}
    request_type = str(llm_cfg.get("request_type", "rule_based")).lower()
    
    # 测试模式：使用 MockLLM，不需要真实 API
    if request_type == "mock":
        mode = str(llm_cfg.get("mock_mode", "deterministic")).lower()
        return MockLLM(mode=mode)
    
    if request_type == "openai":
        disable_under_pytest = _to_bool(llm_cfg.get("disable_api_under_pytest"), True)
        allow_under_pytest = _to_bool(llm_cfg.get("allow_openai_under_pytest"), False)
        if os.getenv("PYTEST_CURRENT_TEST") and disable_under_pytest and not allow_under_pytest:
            return RuleBasedLLM()
        required = ["api_key", "base_url", "model"]
        missing = [k for k in required if not llm_cfg.get(k)]
        if missing:
            raise RuntimeError(f"llm_request missing required fields for openai: {missing}")
        return OpenAICompatibleLLM(
            OpenAICompatConfig(
                api_key=str(llm_cfg["api_key"]),
                base_url=str(llm_cfg["base_url"]),
                model=str(llm_cfg["model"]),
                temperature=float(llm_cfg.get("temperature", 0.7)),
                max_tokens=int(llm_cfg.get("max_tokens", 512)),
                timeout_seconds=int(llm_cfg.get("timeout_seconds", 30)),
                max_retries=int(llm_cfg.get("max_retries", 2)),
                retry_base_seconds=float(llm_cfg.get("retry_base_seconds", 0.8)),
                retry_max_seconds=float(llm_cfg.get("retry_max_seconds", 8.0)),
                enable_response_cache=_to_bool(llm_cfg.get("enable_response_cache"), False),
                cache_max_entries=int(llm_cfg.get("cache_max_entries", 500)),
                cache_semantic_key=_to_bool(llm_cfg.get("cache_semantic_key"), True),
                enable_batch_requests=_to_bool(llm_cfg.get("enable_batch_requests"), False),
                batch_size=int(llm_cfg.get("batch_size", 4)),
                batch_format=str(llm_cfg.get("batch_format", "separator")),
                # 防阻塞配置
                circuit_failure_threshold=int(llm_cfg.get("circuit_failure_threshold", 5)),
                circuit_recovery_timeout=float(llm_cfg.get("circuit_recovery_timeout", 30.0)),
                rate_limit_max_tokens=int(llm_cfg.get("rate_limit_max_tokens", 20)),
                rate_limit_refill_rate=float(llm_cfg.get("rate_limit_refill_rate", 5.0)),
                request_timeout_soft=float(llm_cfg.get("request_timeout_soft", 10.0)),
                enable_concurrency_limit=_to_bool(llm_cfg.get("enable_concurrency_limit", True)),
                max_concurrent_requests=int(llm_cfg.get("max_concurrent_requests", 8)),
            )
        )
    return RuleBasedLLM()


def _resolve_run_params(
    cfg: dict[str, Any],
    *,
    steps: int | None,
    start_date: str | None,
    start_day: int | None,
    end_day: int | None,
    rewind_day: int | None,
    request_interval_seconds: float | None,
    rng_seed: int | None,
) -> dict[str, Any]:
    run_cfg = cfg.get("run", {})

    resolved_start = start_day if start_day is not None else int(run_cfg.get("start_day", 0))
    resolved_steps = steps if steps is not None else run_cfg.get("steps")
    resolved_end = end_day if end_day is not None else run_cfg.get("end_day")
    if resolved_end is None:
        resolved_steps = int(resolved_steps or 10)
        resolved_end = resolved_start + resolved_steps - 1
    resolved_end = int(resolved_end)

    resolved_rewind = rewind_day if rewind_day is not None else run_cfg.get("rewind_day", resolved_start)
    resolved_rewind = int(resolved_rewind)
    resolved_rewind = max(resolved_start, min(resolved_rewind, resolved_end))

    resolved_interval = (
        request_interval_seconds
        if request_interval_seconds is not None
        else float(run_cfg.get("request_interval_seconds", 0.0))
    )
    resolved_seed = rng_seed if rng_seed is not None else run_cfg.get("rng_seed")
    resolved_seed = None if resolved_seed is None else int(resolved_seed)

    return {
        "start_day": resolved_start,
        "end_day": resolved_end,
        "rewind_day": resolved_rewind,
        "request_interval_seconds": max(0.0, float(resolved_interval)),
        "rng_seed": resolved_seed,
        "start_date": str(start_date or run_cfg.get("start_date", "2024-08-01")),
        "verbose_daily_log": _to_bool(run_cfg.get("verbose_daily_log"), True),
        "max_students_in_console": run_cfg.get("max_students_in_console"),
        "enable_report": _to_bool(run_cfg.get("enable_report"), True),
        "enable_figures": _to_bool(run_cfg.get("enable_figures"), True),
        "timeline_mode": str(run_cfg.get("timeline_mode", "both")).lower(),
    }


def _load_agent_configs(config_dir: Path) -> list[dict[str, Any]]:
    files = sorted((config_dir / "agents").glob("agent_*.yaml"))
    agents = []
    for f in files:
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        agents.append(data)
    return agents


def _build_agents(
    config_dir: Path,
    llm: Any,
    rng_seed: int | None = None,
    score_model: dict[str, Any] | None = None,
    factor_graph: FactorGraph | None = None,
    memory_dir: Path | None = None,
) -> list[StudentAgent]:
    cfgs = _load_agent_configs(config_dir)
    agents: list[StudentAgent] = []
    for idx, cfg in enumerate(cfgs):
        agents.append(
            StudentAgent(
                agent_id=cfg["id"],
                name=cfg["name"],
                profile=cfg["profile"],
                data_pool=cfg["data_pool"],
                llm=llm,
                rng_seed=None if rng_seed is None else rng_seed + idx,
                score_model=score_model,
                factor_graph=factor_graph,
                memory_dir=memory_dir,
            )
        )
    return agents


def _print_students_info(agents: list[StudentAgent]) -> None:
    print(f"[HadWeKnown] students={len(agents)}")
    for agent in agents:
        profile = agent.profile
        pool = agent.custom_data_pool
        print(
            "  -",
            f"id={agent.id}",
            f"name={agent.name}",
            f"archetype={profile.get('archetype', '')}",
            f"score={pool.get('score')}",
            f"mood={pool.get('mood')}",
            f"study_hours={pool.get('study_hours')}",
        )


async def _run_timeline(
    agents: list[StudentAgent],
    start_day: int,
    end_day: int,
    output_dir: Path,
    timeline_name: str,
    rng_seed: int | None = None,
    request_interval_seconds: float = 0.0,
    start_date: str = "2024-08-01",
    snapshot_day: int | None = None,
    snapshot_tag: str | None = None,
    snapshot_base_dir: Path | None = None,
    verbose_daily_log: bool = True,
    max_students_in_console: int | None = None,
    environment_tuning: dict[str, Any] | None = None,
    score_model: dict[str, Any] | None = None,
    llm_max_concurrency: int = 1,
    llm_enable_batch: bool = False,
    llm_batch_size: int = 4,
    random_event_pool: RandomEventPool | None = None,
) -> dict[str, Any]:
    env = HighSchoolEnvironment(
        total_days=max(365, end_day + 1),
        start_date=start_date,
        rng_seed=rng_seed,
        environment_tuning=environment_tuning,
        score_model=score_model,
        random_event_pool=random_event_pool,
    )
    rng = random.Random(rng_seed)

    daily: list[dict[str, Any]] = []
    teacher_events: list[dict[str, Any]] = []
    rewind_snapshot_path: str | None = None
    previous_daily_score: dict[str, float] = {
        a.id: float(a.custom_data_pool.get("score", 0.0)) for a in agents
    }

    for day in range(start_day, end_day + 1):
        if (
            snapshot_day is not None
            and snapshot_tag is not None
            and snapshot_base_dir is not None
            and day == snapshot_day
        ):
            rewind_snapshot_path = str(await save_snapshot(agents, tag=snapshot_tag, base_dir=snapshot_base_dir))
        exam_label = env.get_exam_label(day)
        day_rows: list[dict[str, Any]] = []
        peer_interactions_count = 0
        rest_type = env.get_rest_type(day)

        # 先为所有 agent 准备 context
        agent_contexts: list[tuple[StudentAgent, str]] = []
        for agent in agents:
            env.apply_rest_effects(agent.custom_data_pool, day, profile=agent.profile)
            recent_scores = [d["score"] for d in daily if d["agent_id"] == agent.id][-30:]
            context = await env.get_context(
                agent.id, day=day, recent_scores=recent_scores,
                profile=agent.profile, agent_pool=agent.custom_data_pool,
            )
            agent_contexts.append((agent, context))

        # 批量模式：每10个学生一组发送请求
        BATCH_SIZE = 10
        day_results = []

        # 分批处理
        for batch_start in range(0, len(agent_contexts), BATCH_SIZE):
            batch = agent_contexts[batch_start:batch_start + BATCH_SIZE]

            # 构建批量 prompt
            batch_prompts = []
            for agent, context in batch:
                prompt = agent.study_block.build_prompt(context)
                batch_prompts.append(prompt)

            # 逐个执行 LLM 请求（带间隔）
            batch_decisions = []
            for prompt in batch_prompts:
                try:
                    decision = await agent.llm.acompletion(prompt)
                except Exception:
                    decision = agent.study_block._fallback_decision(
                        agent.profile, agent.custom_data_pool, context
                    )
                batch_decisions.append(decision)
                # 请求间隔，避免触发限流
                if request_interval_seconds > 0:
                    await asyncio.sleep(request_interval_seconds)

            # 应用决策
            for idx, (agent, context) in enumerate(batch):
                decision = batch_decisions[idx] if idx < len(batch_decisions) else ""
                agent.study_block.update_from_decision(decision, context)
                exam_score = None
                if exam_label is not None:
                    exam_score = env.simulate_exam_score(agent.custom_data_pool, day, profile=agent.profile)
                # Build new fields from new modules
                subject_scores = None
                if hasattr(agent, "subject_manager"):
                    subject_scores = agent.subject_manager.to_dict()
                cheating_result = None
                if exam_label is not None and hasattr(env, "exam_events"):
                    che = env.exam_events.check_cheating(agent.profile, agent.custom_data_pool, exam_label, "total")
                    if che.cheat_type is not None:
                        cheating_result = {
                            "cheat_type": che.cheat_type,
                            "was_caught": che.was_caught,
                            "score_bonus": round(che.score_bonus, 1),
                        }
                emotional_valence = 0.0
                if hasattr(agent.memory, "emotional_index"):
                    vals = [e.emotional_valence for e in agent.memory.window[-5:]]
                    emotional_valence = round(sum(vals) / max(len(vals), 1), 3)
                row = {
                    "day": day,
                    "agent_id": agent.id,
                    "name": agent.name,
                    "decision": decision,
                    "daily_score": round(float(agent.custom_data_pool["score"]), 2),
                    "score": round(float(agent.custom_data_pool["score"]), 2),
                    "mood": round(float(agent.custom_data_pool["mood"]), 4),
                    "anxiety_level": round(float(agent.custom_data_pool.get("anxiety_level", 0.5)), 4),
                    "sleep_hours": round(float(agent.custom_data_pool.get("sleep_hours", 6.5)), 2),
                    "study_hours": round(float(agent.custom_data_pool.get("study_hours", 8)), 2),
                    "exam_label": exam_label,
                    "exam_score": exam_score,
                    "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
                    "subject_scores": subject_scores,
                    "cheating_result": cheating_result,
                    "emotional_valence": emotional_valence,
                    "exam_difficulty": agent.custom_data_pool.get("exam_difficulty"),
                }
                day_results.append((agent, row))
        else:
            # 普通模式：逐个执行
            async def _simulate_one(agent_ctx: tuple[StudentAgent, str]) -> tuple[StudentAgent, dict[str, Any]]:
                agent, context = agent_ctx
                decision = await agent.run(context)
                exam_score = None
                if exam_label is not None:
                    exam_score = env.simulate_exam_score(agent.custom_data_pool, day, profile=agent.profile)

                subject_scores = None
                if hasattr(agent, "subject_manager"):
                    subject_scores = agent.subject_manager.to_dict()
                cheating_result = None
                if exam_label is not None and hasattr(env, "exam_events"):
                    che = env.exam_events.check_cheating(agent.profile, agent.custom_data_pool, exam_label, "total")
                    if che.cheat_type is not None:
                        cheating_result = {
                            "cheat_type": che.cheat_type,
                            "was_caught": che.was_caught,
                            "score_bonus": round(che.score_bonus, 1),
                        }
                emotional_valence = 0.0
                if hasattr(agent.memory, "emotional_index"):
                    vals = [e.emotional_valence for e in agent.memory.window[-5:]]
                    emotional_valence = round(sum(vals) / max(len(vals), 1), 3)
                row = {
                    "day": day,
                    "agent_id": agent.id,
                    "name": agent.name,
                    "decision": decision,
                    "daily_score": round(float(agent.custom_data_pool["score"]), 2),
                    "score": round(float(agent.custom_data_pool["score"]), 2),
                    "mood": round(float(agent.custom_data_pool["mood"]), 4),
                    "anxiety_level": round(float(agent.custom_data_pool.get("anxiety_level", 0.5)), 4),
                    "sleep_hours": round(float(agent.custom_data_pool.get("sleep_hours", 6.5)), 2),
                    "study_hours": round(float(agent.custom_data_pool.get("study_hours", 8)), 2),
                    "exam_label": exam_label,
                    "exam_score": exam_score,
                    "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
                    "subject_scores": subject_scores,
                    "cheating_result": cheating_result,
                    "emotional_valence": emotional_valence,
                    "exam_difficulty": agent.custom_data_pool.get("exam_difficulty"),
                }
                return agent, row

            day_results = await _gather_with_limit(
                [_simulate_one(ctx) for ctx in agent_contexts],
                llm_max_concurrency,
            )

        for agent, row in day_results:
            daily.append(row)
            day_rows.append(row)

            # 保存记忆到文件
            agent.memory._save_to_file()

            if rng.random() < env.peer_interaction_probability and len(agents) > 1:
                peer = rng.choice([a for a in agents if a.id != agent.id])
                await agent.interact_with_peer(peer)
                peer_interactions_count += 1
            if request_interval_seconds > 0:
                await asyncio.sleep(request_interval_seconds)

        if verbose_daily_log:
            date_str = (env.start_date + timedelta(days=day)).isoformat()
            avg_score = round(sum(float(r["score"]) for r in day_rows) / max(len(day_rows), 1), 2)
            avg_mood = round(sum(float(r["mood"]) for r in day_rows) / max(len(day_rows), 1), 3)
            avg_anxiety = round(sum(float(r["anxiety_level"]) for r in day_rows) / max(len(day_rows), 1), 3)
            avg_sleep = round(sum(float(r["sleep_hours"]) for r in day_rows) / max(len(day_rows), 1), 2)
            avg_study_hours = round(sum(float(r["study_hours"]) for r in day_rows) / max(len(day_rows), 1), 2)
            exam_scores = [float(r["exam_score"]) for r in day_rows if r["exam_score"] is not None]
            avg_exam = round(sum(exam_scores) / len(exam_scores), 2) if exam_scores else None
            score_values = [float(r["daily_score"]) for r in day_rows]
            score_min = round(min(score_values), 2)
            score_max = round(max(score_values), 2)
            score_spread = round(score_max - score_min, 2)
            top3 = sorted(day_rows, key=lambda x: float(x["daily_score"]), reverse=True)[:3]
            bottom3 = sorted(day_rows, key=lambda x: float(x["daily_score"]))[:3]
            print(
                f"[{timeline_name}] Day {day:03d} {date_str} "
                f"rest={rest_type} "
                f"avg_daily_score={avg_score} min={score_min} max={score_max} spread={score_spread} "
                f"avg_mood={avg_mood} avg_anxiety={avg_anxiety} avg_sleep={avg_sleep}h avg_study={avg_study_hours}h "
                f"peer_interactions={peer_interactions_count}"
                + (f" avg_exam_score={avg_exam}" if avg_exam is not None else "")
                + (f" exam={exam_label}" if exam_label else "")
            )
            print(
                "    top3:",
                ", ".join(f"{r['name']}({r['daily_score']})" for r in top3),
                "| bottom3:",
                ", ".join(f"{r['name']}({r['daily_score']})" for r in bottom3),
            )
            rows_to_print = day_rows
            if isinstance(max_students_in_console, int):
                rows_to_print = day_rows[: max_students_in_console]
            for r in rows_to_print:
                exam_part = f" exam_score={r['exam_score']}" if r["exam_score"] is not None else ""
                prev = previous_daily_score.get(r["agent_id"], float(r["daily_score"]))
                delta = round(float(r["daily_score"]) - float(prev), 2)
                delta_str = f"+{delta}" if delta >= 0 else f"{delta}"
                print(
                    "   ",
                    f"{r['agent_id']} {r['name']}",
                    f"daily_score={r['daily_score']}",
                    f"delta={delta_str}",
                    f"mood={r['mood']}",
                    f"anxiety={r['anxiety_level']}",
                    f"sleep={r['sleep_hours']}h",
                    f"study={r['study_hours']}h",
                    f"future_mem={'Y' if r['had_future_memory'] else 'N'}",
                    exam_part,
                )
                previous_daily_score[r["agent_id"]] = float(r["daily_score"])

        # Auto teacher event for low mood / low confidence
        avg_mood = round(sum(float(r["mood"]) for r in day_rows) / max(len(day_rows), 1), 3)
        if day > 0 and avg_mood < 0.42:
            teacher_events.append(build_teacher_interaction(
                day=day,
                timeline=timeline_name,
                source="llm_teacher",
                scope="class",
                teacher_role="班主任",
                target_agent_ids=[],
                message="别急着自乱阵脚，先把今天的错题整理出来。",
                intent="安抚",
                tone="坚定",
            ))

        env.advance()

    final = []
    for agent in agents:
        rows = [r for r in daily if r["agent_id"] == agent.id]
        avg_mood = sum(r["mood"] for r in rows) / len(rows)
        exam_rows = [r for r in rows if r.get("exam_score") is not None]
        final_exam_score = None
        if exam_rows:
            # Prefer gaokao score when present; fallback to latest exam
            gaokao_row = next((r for r in reversed(exam_rows) if r.get("exam_label") == "高考"), None)
            final_exam_score = gaokao_row["exam_score"] if gaokao_row is not None else exam_rows[-1]["exam_score"]
        avg_exam_score = round(sum(float(r["exam_score"]) for r in exam_rows) / len(exam_rows), 2) if exam_rows else None
        day_180 = next((r["decision"] for r in rows if r["day"] == 180), "")
        last_row = rows[-1] if rows else {}
        final.append(
            {
                "agent_id": agent.id,
                "name": agent.name,
                "daily_score": round(float(agent.custom_data_pool["score"]), 2),
                # backward compatibility
                "score": round(float(agent.custom_data_pool["score"]), 2),
                "final_exam_score": final_exam_score,
                "avg_exam_score": avg_exam_score,
                "avg_mood": round(avg_mood, 4),
                "decision_day_180": day_180,
                "had_future_memory": bool(agent.custom_data_pool.get("future_memory")),
                "subject_scores": last_row.get("subject_scores"),
                "cheating_result": last_row.get("cheating_result"),
            }
        )

    payload = {
        "timeline": timeline_name,
        "start_day": start_day,
        "end_day": end_day,
        "steps": end_day - start_day + 1,
        "daily": daily,
        "final": final,
        "teacher_events": teacher_events,
    }
    if rewind_snapshot_path is not None:
        payload["rewind_snapshot"] = rewind_snapshot_path
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


async def run_two_timelines(
    config_dir: Path = Path("v1/config"),
    output_dir: Path = Path("v1/results"),
    steps: int | None = 10,
    start_date: str | None = None,
    start_day: int | None = None,
    end_day: int | None = None,
    rewind_day: int | None = None,
    request_interval_seconds: float | None = None,
    rng_seed: int | None = None,
) -> dict[str, Any]:
    cfg = _load_simulation_config(config_dir)
    run_params = _resolve_run_params(
        cfg,
        steps=steps,
        start_date=start_date,
        start_day=start_day,
        end_day=end_day,
        rewind_day=rewind_day,
        request_interval_seconds=request_interval_seconds,
        rng_seed=rng_seed,
    )
    resolved_start_day = run_params["start_day"]
    resolved_end_day = run_params["end_day"]
    resolved_rewind_day = run_params["rewind_day"]
    resolved_interval = run_params["request_interval_seconds"]
    resolved_seed = run_params["rng_seed"]
    resolved_start_date = run_params["start_date"]
    verbose_daily_log = run_params["verbose_daily_log"]
    max_students_in_console = run_params["max_students_in_console"]
    enable_report = run_params["enable_report"]
    enable_figures = run_params["enable_figures"]
    timeline_mode = run_params["timeline_mode"]

    environment_tuning = cfg.get("environment_tuning", {}) or {}
    score_model = cfg.get("score_model", {}) or {}
    llm = _build_llm(cfg)
    llm_cfg = cfg.get("llm_request", {}) or {}
    try:
        llm_max_concurrency = max(1, int(llm_cfg.get("max_concurrency", 1)))
    except Exception:
        llm_max_concurrency = 1
    llm_enable_batch = _to_bool(llm_cfg.get("enable_batch_requests", False))
    try:
        llm_batch_size = max(2, int(llm_cfg.get("batch_size", 4)))
    except Exception:
        llm_batch_size = 4

    print(
        "[HadWeKnown] run start:",
        f"start_date={resolved_start_date}",
        f"start_day={resolved_start_day}",
        f"end_day={resolved_end_day}",
        f"rewind_day={resolved_rewind_day}",
        f"request_interval_seconds={resolved_interval}",
        f"rng_seed={resolved_seed}",
        f"timeline_mode={timeline_mode}",
        f"llm_provider={getattr(llm, 'provider', 'unknown')}",
        f"llm_max_concurrency={llm_max_concurrency}",
        f"llm_batch={'enabled' if llm_enable_batch else 'disabled'}",
    )

    factor_graph = FactorGraph()
    random_event_pool = RandomEventPool()

    # 创建记忆目录
    memory_dir = output_dir / "memory"
    memory_dir.mkdir(parents=True, exist_ok=True)

    agents = _build_agents(config_dir, llm=llm, rng_seed=resolved_seed, score_model=score_model, factor_graph=factor_graph, memory_dir=memory_dir)
    _print_students_info(agents)

    snapshot_path = await save_snapshot(agents, tag="day_000_origin", base_dir=output_dir / "snapshots")

    timeline_a = None
    if timeline_mode in {"both", "a"}:
        timeline_a = await _run_timeline(
            agents=agents,
            start_day=resolved_start_day,
            end_day=resolved_end_day,
            output_dir=output_dir / "timeline_a",
            timeline_name="A",
            rng_seed=resolved_seed,
            request_interval_seconds=resolved_interval,
            start_date=resolved_start_date,
            snapshot_day=resolved_rewind_day,
            snapshot_tag=f"day_{resolved_rewind_day:03d}_rewind",
            snapshot_base_dir=output_dir / "snapshots",
            verbose_daily_log=verbose_daily_log,
            max_students_in_console=max_students_in_console,
            environment_tuning=environment_tuning,
            score_model=score_model,
            llm_max_concurrency=llm_max_concurrency,
            llm_enable_batch=llm_enable_batch,
            llm_batch_size=llm_batch_size,
            random_event_pool=random_event_pool,
        )

    regrets: dict[str, dict[str, Any]] = {}
    for agent in agents:
        regrets[agent.id] = await generate_regret(agent)

    (output_dir / "regrets.json").write_text(json.dumps(regrets, ensure_ascii=False, indent=2), encoding="utf-8")

    rewind_snapshot = str(snapshot_path)
    if timeline_a is not None:
        rewind_snapshot = timeline_a.get("rewind_snapshot", str(snapshot_path))
        await load_snapshot(rewind_snapshot, agents)
    else:
        await load_snapshot(snapshot_path, agents)

    for agent in agents:
        rewind_date = None
        try:
            rewind_date = (date.fromisoformat(resolved_start_date) + timedelta(days=resolved_rewind_day)).isoformat()
        except ValueError:
            rewind_date = None
        inject_future_memory(
            agent,
            regrets[agent.id],
            reset_dynamic_state=False,
            rewind_day=resolved_rewind_day,
            rewind_date=rewind_date,
        )

    timeline_b = None
    if timeline_mode in {"both", "b"}:
        timeline_b = await _run_timeline(
            agents=agents,
            start_day=resolved_rewind_day if timeline_mode == "both" else resolved_start_day,
            end_day=resolved_end_day,
            output_dir=output_dir / "timeline_b",
            timeline_name="B",
            rng_seed=None if resolved_seed is None else resolved_seed + 1,
            request_interval_seconds=resolved_interval,
            start_date=resolved_start_date,
            verbose_daily_log=verbose_daily_log,
            max_students_in_console=max_students_in_console,
            environment_tuning=environment_tuning,
            score_model=score_model,
            llm_max_concurrency=llm_max_concurrency,
            llm_enable_batch=llm_enable_batch,
            llm_batch_size=llm_batch_size,
            random_event_pool=random_event_pool,
        )

    comparison = None
    report_path = None
    figure_paths: list[Path] = []
    if timeline_a is not None and timeline_b is not None:
        comparison = compare_timelines(
            output_dir / "timeline_a" / "results.json",
            output_dir / "timeline_b" / "results.json",
            output_dir / "comparison.json",
        )
        if enable_report:
            report_path = write_final_report(comparison, output_dir / "final_report.md")
        if enable_figures:
            figure_paths = render_figures(
                output_dir / "timeline_a" / "results.json",
                output_dir / "timeline_b" / "results.json",
                output_dir / "comparison.json",
                output_dir / "figures",
            )

    print(
        f"[HadWeKnown] llm_calls={getattr(llm, 'call_count', 'n/a')} "
        f"llm_cache_hits={getattr(llm, 'cache_hits', 'n/a')}"
    )

    return {
        "snapshot": str(snapshot_path),
        "timeline_a": timeline_a,
        "timeline_b": timeline_b,
        "run_params": run_params,
        "rewind_snapshot": rewind_snapshot,
        "comparison": comparison,
        "agents": [a.id for a in agents],
        "report": str(report_path) if report_path is not None else None,
        "figures": [str(p) for p in figure_paths],
        "llm_provider": getattr(llm, "provider", "unknown"),
        "llm_calls": getattr(llm, "call_count", 0),
        "llm_stats": llm.stats() if hasattr(llm, "stats") else {},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run HadWeKnown dual timelines")
    parser.add_argument("--config-dir", default="v1/config")
    parser.add_argument("--output-dir", default="v1/results")
    parser.add_argument("--steps", type=int, default=None)
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--start-day", type=int, default=None)
    parser.add_argument("--end-day", type=int, default=None)
    parser.add_argument("--rewind-day", type=int, default=None)
    parser.add_argument("--request-interval-seconds", type=float, default=None)
    parser.add_argument("--rng-seed", type=int, default=None)
    args = parser.parse_args()

    asyncio.run(
        run_two_timelines(
            config_dir=Path(args.config_dir),
            output_dir=Path(args.output_dir),
            steps=args.steps,
            start_date=args.start_date,
            start_day=args.start_day,
            end_day=args.end_day,
            rewind_day=args.rewind_day,
            request_interval_seconds=args.request_interval_seconds,
            rng_seed=args.rng_seed,
        )
    )


if __name__ == "__main__":
    main()
