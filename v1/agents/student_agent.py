from __future__ import annotations

import random
from pathlib import Path
from dataclasses import dataclass
from typing import Any

from v1.blocks.decision_schema import Decision
from v1.blocks.study_block import StudyBlock, StudyBlockParams
from v1.blocks.subject_manager import SubjectManager
from v1.memory.episodic_memory import EpisodicMemory
from v1.scenarios.config import ScenarioConfig
from v1.simulation.relationship import RelationshipManager


class SimpleMemory:
    def __init__(self) -> None:
        self._messages: list[dict[str, Any]] = []

    async def add_message(self, **message: Any) -> None:
        self._messages.append(message)

    async def get_all_messages(self) -> list[dict[str, Any]]:
        return list(self._messages)

    async def clear(self) -> None:
        self._messages.clear()


@dataclass
class StudentAgentParams:
    enable_mobility: bool = False
    enable_economy: bool = False


class StudentAgent:
    def __init__(
        self,
        agent_id: str,
        name: str,
        profile: dict[str, Any],
        data_pool: dict[str, Any],
        llm: Any,
        params: StudentAgentParams | None = None,
        rng_seed: int | None = None,
        score_model: dict[str, Any] | None = None,
        factor_graph: Any | None = None,
        memory_dir: Path | None = None,
        config: ScenarioConfig | None = None,
    ) -> None:
        self.id = agent_id
        self.name = name
        self.profile = {"name": name, **profile}
        self.custom_data_pool = dict(data_pool)
        self.initial_data_pool = dict(data_pool)
        self.custom_data_pool.setdefault("study_hours_base", float(data_pool.get("study_hours", 8)))
        self.memory = EpisodicMemory(window_size=30)
        self._config = config or ScenarioConfig.build_default()

        if memory_dir:
            memory_file = memory_dir / f"{agent_id}_memory.md"
            self.memory.set_memory_file(memory_file)
        subjects_data = self.custom_data_pool.get("subjects")
        if (
            isinstance(subjects_data, dict)
            and subjects_data
            and all(isinstance(v, (int, float)) for v in subjects_data.values())
        ):
            self.subject_manager = SubjectManager(
                initial_scores=subjects_data, score_model=score_model, config=self._config
            )
        else:
            self.subject_manager = SubjectManager(
                total_score=self.custom_data_pool.get("score", 500),
                score_model=score_model,
                config=self._config,
            )
        self.custom_data_pool["score"] = self.subject_manager.total_score()
        self.custom_data_pool["subjects"] = self.subject_manager.to_dict()
        self.llm = llm
        self.params = params or StudentAgentParams()
        self._rng = random.Random(rng_seed)
        soft_defaults = {
            "motivation": 0.6,
            "confidence": 0.55,
            "stress_response": "stabilizing",
            "teacher_trust": 0.5,
            "strategy_clarity": 0.5,
            "fatigue": 0.35,
            "discipline_risk": 0.3,
            "support_need": 0.4,
        }
        for key, value in soft_defaults.items():
            self.custom_data_pool.setdefault(key, value)

        self.study_block = StudyBlock(
            llm=self.llm,
            agent=self,
            # 倒计时与场景总天数对齐（此前硬编码 365，自定义场景会错位）
            params=StudyBlockParams(days_until_target=int(self._config.time.total_days)),
            rng_seed=rng_seed,
            score_model=score_model,
            factor_graph=factor_graph,
            config=self._config,
        )

        # 关系管理器（稍后初始化）
        self.relationship_manager: RelationshipManager | None = None

    async def run(self, context: str) -> Decision:
        """执行一日决策，返回结构化 Decision 对象。"""
        if self.relationship_manager:
            rel_effects = self.relationship_manager.get_relationship_effects()
            pool = self.custom_data_pool
            for key, delta in rel_effects.items():
                if key in pool:
                    pool[key] = max(0.05, min(0.95, float(pool[key]) + delta))

        decision = await self.study_block.forward(context)
        pool = self.custom_data_pool
        pool["score"] = self.subject_manager.total_score()
        pool["subjects"] = self.subject_manager.to_dict()
        subject_deltas = {
            name: s.daily_delta for name, s in self.subject_manager.subjects.items()
        }
        event_tags = self._detect_event_tags(decision, context)
        await self.memory.add_message(
            role="agent",
            content=f"Day {pool['day']}: {decision.narrative}",
            day=pool["day"],
            context=context,
            mood=pool["mood"],
            anxiety=pool.get("anxiety_level", 0.5),
            score=pool["score"],
            subject_deltas=subject_deltas,
            event_tags=event_tags,
        )
        return decision

    @staticmethod
    def _detect_event_tags(decision: Decision, context: str) -> list[str]:
        tags: list[str] = []
        text = decision.narrative + " " + decision.reflection + " " + context
        tag_map = {
            "崩溃": "breakdown",
            "突破": "breakthrough",
            "作弊": "cheating_caught",
            "作弊被抓": "cheating_caught",
            "超常发挥": "super_performance",
            "爆发": "super_performance",
            "老师谈话": "teacher_talk",
            "被叫家长": "teacher_talk",
        }
        for keyword, tag in tag_map.items():
            if keyword in text:
                tags.append(tag)
        primary = decision.primary_action
        if primary.type == "negative" and primary.method == "breakdown" and "breakdown" not in tags:
            tags.append("breakdown")
        if primary.type == "negative" and primary.method == "cheat" and "cheating_caught" not in tags:
            tags.append("cheating_caught")
        if (
            primary.type == "study"
            and primary.method == "targeted_practice"
            and primary.intensity >= 0.85
            and "super_performance" not in tags
        ):
            tags.append("super_performance")
        return tags

    async def interact_with_peer(self, peer: "StudentAgent") -> str:
        my_score = self.custom_data_pool['score']
        peer_score = peer.custom_data_pool['score']
        score_diff = my_score - peer_score

        social = float(self.profile.get("personality", {}).get("social", 0.5))

        if score_diff > 50:
            bucket = "much_better_social" if social > 0.6 else "much_better_quiet"
        elif score_diff < -50:
            bucket = "much_worse_social" if social > 0.6 else "much_worse_quiet"
        else:
            bucket = "similar"

        pool = self._config.narrative.peer_dialogue_pool.get(bucket, [])
        if not pool:
            return f"嘿，你{peer_score:.0f}分，我{my_score:.0f}分。"
        template = self._rng.choice(pool)
        try:
            msg = template.format(my_score=my_score, peer_score=peer_score)
        except (KeyError, IndexError):
            msg = template

        await self.memory.add_message(role="agent", content=f"to {peer.id}: {msg}")
        await peer.memory.add_message(role="peer", content=f"from {self.id}: {msg}")

        if "教教我" in msg or "怎么做" in msg or "分享经验" in msg:
            self.custom_data_pool["anxiety_level"] = max(0.05, float(self.custom_data_pool.get("anxiety_level", 0.5)) - 0.02)
            self.custom_data_pool["mood"] = min(0.95, float(self.custom_data_pool.get("mood", 0.5)) + 0.02)
        elif "厉害" in msg or "真好" in msg or "太强了" in msg:
            peer.custom_data_pool["mood"] = min(0.95, float(peer.custom_data_pool.get("mood", 0.5)) + 0.03)
        elif "烦" in msg or "崩溃" in msg or "压力" in msg:
            self.custom_data_pool["anxiety_level"] = min(0.95, float(self.custom_data_pool.get("anxiety_level", 0.5)) + 0.01)
            peer.custom_data_pool["anxiety_level"] = min(0.95, float(peer.custom_data_pool.get("anxiety_level", 0.5)) + 0.01)
        elif "奶茶" in msg or "小卖部" in msg:
            self.custom_data_pool["mood"] = min(0.95, float(self.custom_data_pool.get("mood", 0.5)) + 0.02)

        return msg

    def _mood_desc(self) -> str:
        mood = float(self.custom_data_pool.get("mood", 0.5))
        anxiety = float(self.custom_data_pool.get("anxiety_level", 0.5))
        if mood >= 0.8 and anxiety < 0.4:
            return "状态很好，信心满满"
        if mood >= 0.75:
            return "状态不错，感觉还行"
        if mood >= 0.6:
            return "还算稳定，继续加油"
        if mood >= 0.45:
            return "有点焦虑，需要调节"
        if mood >= 0.3:
            return "压力山大，有点崩溃"
        return "快要撑不住了，急需调整"
