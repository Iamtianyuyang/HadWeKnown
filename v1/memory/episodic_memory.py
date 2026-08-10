from __future__ import annotations

import json
from pathlib import Path
from dataclasses import dataclass, field
from collections import Counter


@dataclass
class MemoryEntry:
    day: int
    decision: str
    context: str
    mood: float
    anxiety: float
    score: float
    subject_deltas: dict[str, float]
    event_tags: list[str]
    emotional_valence: float


@dataclass
class MemorySummary:
    period_start: int
    period_end: int
    summary_text: str
    avg_mood: float
    avg_anxiety: float
    score_start: float
    score_end: float
    key_events: list[str]
    emotional_valence: float
    dominant_subject: str
    cheating_count: int = 0
    super_performance_count: int = 0


@dataclass
class KeyEvent:
    day: int
    event_type: str
    intensity: float


@dataclass
class TrajectoryPoint:
    day: int
    value: float


@dataclass
class AnxietyPeak:
    day: int
    value: float
    trigger: str


@dataclass
class EmotionalIndex:
    key_events: list[KeyEvent]
    mood_trajectory: list[TrajectoryPoint]
    anxiety_peaks: list[AnxietyPeak]


class EpisodicMemory:
    def __init__(self, window_size: int = 30, compression_interval: int = 30):
        self.window_size = window_size
        self.compression_interval = compression_interval
        self.window: list[MemoryEntry] = []
        self.archive: list[MemorySummary] = []
        self.emotional_index = EmotionalIndex(
            key_events=[], mood_trajectory=[], anxiety_peaks=[]
        )
        self._buffer_for_compression: list[MemoryEntry] = []
        self._last_trajectory_day: int = -999
        self._memory_file: Path | None = None
        self._decay_factor: float = 0.95  # 每天记忆权重衰减 5%

    def set_memory_file(self, path: Path) -> None:
        """设置 memory.md 文件路径"""
        self._memory_file = path
        if path.exists():
            self._load_from_file()

    def _load_from_file(self) -> None:
        """从 memory.md 加载记忆"""
        if not self._memory_file or not self._memory_file.exists():
            return
        try:
            content = self._memory_file.read_text(encoding="utf-8")
            # 解析 markdown 格式的记忆
            lines = content.strip().split("\n")
            current_day = None
            for line in lines:
                if line.startswith("## Day "):
                    try:
                        current_day = int(line.replace("## Day ", "").strip())
                    except ValueError:
                        pass
                elif line.startswith("- ") and current_day is not None:
                    # 解析记忆条目
                    entry_text = line[2:].strip()
                    if entry_text:
                        # 创建简化的记忆条目
                        entry = MemoryEntry(
                            day=current_day,
                            decision=entry_text,
                            context="",
                            mood=0.5,
                            anxiety=0.5,
                            score=0.0,
                            subject_deltas={},
                            event_tags=[],
                            emotional_valence=0.0,
                        )
                        self.window.append(entry)
        except Exception:
            pass

    def _save_to_file(self) -> None:
        """保存记忆到 memory.md"""
        if not self._memory_file:
            return
        try:
            self._memory_file.parent.mkdir(parents=True, exist_ok=True)
            lines = ["# 学生记忆\n"]

            # 保存最近的记忆（带衰减权重：按距最新条目的天数，而非绝对 day）
            recent = self.get_recent(20)
            if not recent:
                return
            latest_day = recent[-1].day
            for entry in recent:
                days_ago = max(0, latest_day - entry.day)
                weight = self._decay_factor ** days_ago
                if weight < 0.1:  # 权重太低的记忆不保存
                    continue
                lines.append(f"## Day {entry.day}")
                lines.append(f"- {entry.decision}")

            # 保存摘要
            if self.archive:
                lines.append("\n## 历史摘要")
                for summary in self.archive[-3:]:  # 只保存最近3个摘要
                    lines.append(f"- {summary.summary_text}")

            self._memory_file.write_text("\n".join(lines), encoding="utf-8")
        except Exception:
            pass

    def add_entry(self, entry: MemoryEntry) -> None:
        self.window.append(entry)
        key_event_types = [
            "breakdown",
            "breakthrough",
            "cheating_caught",
            "super_performance",
            "teacher_talk",
        ]
        for tag in entry.event_tags:
            if tag in key_event_types:
                self.emotional_index.key_events.append(
                    KeyEvent(day=entry.day, event_type=tag, intensity=abs(entry.emotional_valence))
                )
        if entry.anxiety > 0.8:
            self.emotional_index.anxiety_peaks.append(
                AnxietyPeak(day=entry.day, value=entry.anxiety, trigger=entry.decision)
            )
        if entry.day % 7 == 0 and entry.day > self._last_trajectory_day:
            self.emotional_index.mood_trajectory.append(
                TrajectoryPoint(day=entry.day, value=entry.mood)
            )
            self._last_trajectory_day = entry.day
        self.compress_if_needed()

    def compress_if_needed(self) -> None:
        if len(self.window) >= self.window_size + self.compression_interval:
            to_compress = self.window[: self.compression_interval]
            summary = self._compress(to_compress)
            self.archive.append(summary)
            self.window = self.window[self.compression_interval :]

    def _compress(self, entries: list[MemoryEntry]) -> MemorySummary:
        avg_mood = sum(e.mood for e in entries) / len(entries)
        avg_anxiety = sum(e.anxiety for e in entries) / len(entries)
        score_start = entries[0].score
        score_end = entries[-1].score
        all_tags: list[str] = []
        for e in entries:
            all_tags.extend(e.event_tags)
        tag_counts = Counter(all_tags)
        key_events = [t for t, _ in tag_counts.most_common(3)]
        subject_totals: dict[str, float] = {}
        for e in entries:
            for subj, delta in e.subject_deltas.items():
                subject_totals[subj] = subject_totals.get(subj, 0.0) + delta
        dominant_subject = max(subject_totals, key=subject_totals.get) if subject_totals else ""
        cheating_count = sum(1 for e in entries if "cheating_caught" in e.event_tags)
        super_count = sum(1 for e in entries if "super_performance" in e.event_tags)
        emotional_valence = sum(e.emotional_valence for e in entries) / len(entries)
        summary_text = (
            f"第{entries[0].day}-{entries[-1].day}天："
            f"主要{dominant_subject}学习，"
            f"{key_events}，"
            f"焦虑从{entries[0].anxiety:.2f}到{entries[-1].anxiety:.2f}，"
            f"分数从{score_start:.0f}变到{score_end:.0f}。"
        )
        return MemorySummary(
            period_start=entries[0].day,
            period_end=entries[-1].day,
            summary_text=summary_text,
            avg_mood=avg_mood,
            avg_anxiety=avg_anxiety,
            score_start=score_start,
            score_end=score_end,
            key_events=key_events,
            emotional_valence=emotional_valence,
            dominant_subject=dominant_subject,
            cheating_count=cheating_count,
            super_performance_count=super_count,
        )

    def get_recent(self, n: int = 5) -> list[MemoryEntry]:
        return self.window[-n:]

    def search_archive(self, keywords: list[str]) -> list[MemorySummary]:
        results = []
        for s in self.archive:
            for kw in keywords:
                if kw in s.summary_text or any(kw in ke for ke in s.key_events):
                    results.append(s)
                    break
        return results

    def get_mood_trend(self, last_n_weeks: int = 4) -> list[TrajectoryPoint]:
        return self.emotional_index.mood_trajectory[-last_n_weeks:]

    def get_key_events(self, event_type: str | None = None) -> list[KeyEvent]:
        if event_type is None:
            return self.emotional_index.key_events
        return [ke for ke in self.emotional_index.key_events if ke.event_type == event_type]

    def get_anxiety_peaks(self) -> list[AnxietyPeak]:
        return self.emotional_index.anxiety_peaks

    def build_context_for_prompt(self, current_context: str = "", current_day: int = 0) -> str:
        """构建用于 LLM prompt 的记忆上下文（带衰减权重）"""
        parts: list[str] = []

        # 最近的记忆（带衰减权重标注）
        recent = self.get_recent(10)
        if recent:
            lines = []
            for e in recent:
                days_ago = current_day - e.day if current_day > e.day else 0
                weight = self._decay_factor ** days_ago
                if weight < 0.3:  # 权重太低的记忆不加入 prompt
                    continue
                # 用自然语言描述记忆，不暴露数值
                mood_desc = "心情好" if e.mood > 0.7 else ("心情一般" if e.mood > 0.4 else "心情差")
                anxiety_desc = "很焦虑" if e.anxiety > 0.7 else ("有点焦虑" if e.anxiety > 0.4 else "比较平静")
                lines.append(f"Day{e.day}: {e.decision}（{mood_desc}，{anxiety_desc}）")
            if lines:
                parts.append("近期记忆：" + "; ".join(lines))

        # 历史摘要
        if self.archive:
            relevant = self.search_archive(current_context.split() if current_context else [])
            for s in relevant:
                parts.append(f"历史摘要：{s.summary_text}")

        # 情绪趋势
        trend = self.get_mood_trend()
        if trend:
            vals = [f"第{t.day}天:{t.value:.1f}" for t in trend]
            parts.append("情绪趋势：" + "→".join(vals))

        return "\n".join(parts)

    async def add_message(self, **kwargs) -> None:
        content = kwargs.get("content", "")
        positive_words = ["开心", "高兴", "进步", "成功", "突破", "满意", "自信", "希望"]
        negative_words = ["焦虑", "崩溃", "失败", "沮丧", "害怕", "压力", "失眠", "绝望"]
        valence = 0.0
        for w in positive_words:
            if w in content:
                valence += 0.3
                break
        for w in negative_words:
            if w in content:
                valence -= 0.3
                break
        entry = MemoryEntry(
            day=kwargs.get("day", 0),
            decision=content,
            context=kwargs.get("context", ""),
            mood=kwargs.get("mood", 0.5),
            anxiety=kwargs.get("anxiety", 0.3),
            score=kwargs.get("score", 0.0),
            subject_deltas=kwargs.get("subject_deltas", {}),
            event_tags=kwargs.get("event_tags", []),
            emotional_valence=valence,
        )
        self.add_entry(entry)

    async def get_all_messages(self) -> list[dict]:
        return [{"role": "agent", "content": f"Day {e.day}: {e.decision}"} for e in self.window]

    async def clear(self) -> None:
        self.window.clear()
        self.archive.clear()
        self.emotional_index.key_events.clear()
        self.emotional_index.mood_trajectory.clear()
        self.emotional_index.anxiety_peaks.clear()
        self._buffer_for_compression.clear()
        self._last_trajectory_day = -999
