from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from v1.blocks.study_block import StudyBlock, StudyBlockParams
from v1.blocks.subject_manager import SubjectManager
from v1.memory.episodic_memory import EpisodicMemory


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
    ) -> None:
        self.id = agent_id
        self.name = name
        self.profile = {"name": name, **profile}
        self.custom_data_pool = dict(data_pool)
        self.initial_data_pool = dict(data_pool)
        self.custom_data_pool.setdefault("study_hours_base", float(data_pool.get("study_hours", 8)))
        self.memory = EpisodicMemory(window_size=30)
        subjects_data = self.custom_data_pool.get("subjects")
        if isinstance(subjects_data, dict) and all(
            isinstance(v, (int, float)) for v in subjects_data.values()
        ):
            self.subject_manager = SubjectManager(initial_scores=subjects_data)
        else:
            self.subject_manager = SubjectManager(
                total_score=self.custom_data_pool.get("score", 500)
            )
        self.custom_data_pool["score"] = self.subject_manager.total_score()
        self.custom_data_pool["subjects"] = self.subject_manager.to_dict()
        self.llm = llm
        self.params = params or StudentAgentParams()
        self._rng = random.Random(rng_seed)
        self.study_block = StudyBlock(
            llm=self.llm,
            agent=self,
            params=StudyBlockParams(),
            rng_seed=rng_seed,
            score_model=score_model,
        )

    async def run(self, context: str) -> str:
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
            content=f"Day {pool['day']}: {decision}",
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
    def _detect_event_tags(decision: str, context: str) -> list[str]:
        tags = []
        text = decision + context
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
        return tags

    async def interact_with_peer(self, peer: "StudentAgent") -> str:
        my_score = self.custom_data_pool['score']
        peer_score = peer.custom_data_pool['score']
        score_diff = my_score - peer_score
        my_mood = float(self.custom_data_pool.get("mood", 0.5))
        peer_anxiety = float(peer.custom_data_pool.get("anxiety_level", 0.5))

        # Different interaction types based on score difference and personality
        social = float(self.profile.get("personality", {}).get("social", 0.5))

        if score_diff > 50:
            # I'm doing much better - could be competitive or helpful
            if social > 0.6:
                msg = f"嘿，你最近怎么样？我{my_score:.0f}分，感觉还行。要不要一起复习数学？"
            else:
                msg = f"还行吧，{my_score:.0f}分。你呢？"
        elif score_diff < -50:
            # Peer is doing much better - might feel pressured or ask for help
            if social > 0.6:
                msg = f"你最近太厉害了{peer_score:.0f}分！能不能教教我那个物理题？"
            else:
                msg = f"呃...你{peer_score:.0f}分真好，我只有{my_score:.0f}..."
        else:
            # Similar levels - normal peer interaction
            activities = [
                f"嘿，要不要一起去小卖部？我{self._mood_desc()}。",
                f"你{peer_score:.0f}分，我{my_score:.0f}分，咱们差不多啊！",
                f"今天作业太多了，你觉得最后一题怎么做？",
                f"听说下周月考，你复习得怎么样了？",
            ]
            msg = self._rng.choice(activities)

        await self.memory.add_message(role="agent", content=f"to {peer.id}: {msg}")
        await peer.memory.add_message(role="peer", content=f"from {self.id}: {msg}")

        # Peer interaction has small effects on mood/anxiety
        if "教教我" in msg or "怎么做" in msg:
            self.custom_data_pool["anxiety_level"] = max(0.05, float(self.custom_data_pool.get("anxiety_level", 0.5)) - 0.02)
        elif "厉害" in msg or "真好" in msg:
            peer.custom_data_pool["mood"] = min(0.95, float(peer.custom_data_pool.get("mood", 0.5)) + 0.03)

        return msg

    def _mood_desc(self) -> str:
        mood = float(self.custom_data_pool.get("mood", 0.5))
        if mood >= 0.75:
            return "状态很好"
        if mood >= 0.5:
            return "还算稳定"
        if mood >= 0.3:
            return "有点焦虑"
        return "压力很大"
