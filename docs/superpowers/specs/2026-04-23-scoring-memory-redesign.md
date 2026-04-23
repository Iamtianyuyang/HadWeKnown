# 评分机制与记忆系统重构设计

> 日期：2026-04-23
> 状态：待实现

## 1. 概述

对 HadWeKnown 模拟系统的评分机制和记忆系统进行重构，引入学科独立建模、考试作弊/超常发挥模型、以及滑动窗口+情感摘要记忆系统，使模拟更贴近中国高三真实场景。

### 1.1 动机

当前系统存在三个核心问题：

1. **评分过于简单**：单一总分池，无法体现偏科、弱科补强等中国高中核心现象
2. **缺乏真实考试行为**：无作弊、超常发挥、考试失常等常见高中事件
3. **记忆系统过于简陋**：SimpleMemory 仅是消息列表，无压缩、无检索、无情感维度

### 1.2 设计决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 架构方案 | 拆模块重构 | 三块关注点独立，拆后职责单一可独立测试 |
| 学科粒度 | 6科全独立 | 支持偏科、弱科标记等真实场景 |
| 作弊触发 | 画像驱动+概率 | 由agent性格计算概率 |
| 记忆系统 | 滑动窗口+情感摘要 | 平衡信息保留与prompt长度 |

---

## 2. 学科独立建模 - SubjectManager

### 2.1 新增文件

v1/blocks/subject_manager.py

### 2.2 学科结构（理科生基准）

| 科目 | 键名 | 满分 | 增长特性 |
|------|------|------|---------|
| 语文 | chinese | 150 | 提升最慢，靠积累，马太效应弱 |
| 数学 | math | 150 | 高ability增长快低ability增长慢，马太效应强 |
| 英语 | english | 150 | 词汇/语法靠重复，阅读靠理解，增长较均匀 |
| 物理 | physics | 100 | 理解型，刷题效果中等 |
| 化学 | chemistry | 100 | 记忆+理解混合型 |
| 生物 | biology | 100 | 记忆型，背诵效果显著，短期可快速提升 |

### 2.3 数据结构

```
SubjectState:
  score: float       # 当前分数（0~满分）
  max_score: float   # 满分值
  ability: float     # 能力值(0-1)，决定分数天花板和学习效率
  is_weak: bool      # 是否被标记为弱科
  daily_delta: float # 当日变化量（用于诊断）

SubjectManager:
  SUBJECTS = [chinese, math, english, physics, chemistry, biology]
  MAX_SCORES = {chinese: 150, math: 150, english: 150, physics: 100, chemistry: 100, biology: 100}
  GROWTH_RATES = {chinese: 0.6, math: 1.0, english: 0.7, physics: 0.85, chemistry: 0.8, biology: 0.9}
  MATTHEW_EFFECT = {chinese: 0.3, math: 0.8, english: 0.4, physics: 0.6, chemistry: 0.5, biology: 0.4}
```

### 2.4 核心逻辑

**能力值(ability)**：每科0-1，决定该科的分数天花板和学习效率。
- 分数天花板公式：score_ceiling = ability * max_score * 0.9
- ability 由初始分数反推：ability = initial_score / (max_score * 0.9)
- ability 缓慢增长，每日增量 = 0.001 * effective_study * subject_growth_rate

**每日delta计算（每科独立）**：

subject_delta = (
    method_factor(subject, decision)
    * mood_factor
    * sleep_factor
    * ability_ceiling_factor(subject)
    * subject_growth_rate
    * study_hours / 6
    * matthew_effect_factor(subject)
    - anxiety_penalty(subject)
    - imbalance_penalty
)

**偏科效应**：
- 弱科的 anxiety_penalty 放大1.5倍
- 强科的 mood_bonus 放大1.2倍
- 偏科惩罚：std(各科得分率) * 30
- 得分率 = subject_score / max_score

**弱科自动标记**：得分率低于该生平均得分率0.15以上的科目自动标记为弱科。

**总分**：SubjectManager.total_score() = 各科分数之和，写入 pool["score"]，保持向后兼容。

### 2.5 method_factor 科目特异性

每科有独立的高效词列表：
- 数学专属：推导, 证明, 归纳, 变式, 举一反三, 错题, 复盘
- 英语专属：听力, 阅读理解, 完形, 作文模板, 词汇, 语法
- 物理专属：受力分析, 模型, 推导, 实验, 公式
- 化学专属：方程式, 实验, 推断, 有机, 离子
- 生物专属：背诵, 记忆, 知识点, 遗传, 实验
- 语文专属：阅读, 作文, 古诗文, 文言文, 素材

通用低效词对所有科目生效：发呆, 走神, 睡觉, 小说, 漫画, 游戏, 视频
通用负面词：盲刷, 摆烂, 拖延, 随机, 放弃, 崩溃

### 2.6 向后兼容

- pool["score"] 仍然存在，由 SubjectManager.total_score() 写入
- pool["subjects"] 为新增字段，存储6科 SubjectState 的序列化形式
- 旧代码只读 pool["score"] 的逻辑不受影响

---

## 3. 考试作弊与超常发挥模型 - ExamEvents

### 3.1 新增文件

v1/blocks/exam_events.py

### 3.2 作弊模型

**四种作弊类型**：

| 类型 | 键名 | 单科增益 | 被发现概率 | 被发现后果 |
|------|------|---------|----------|----------|
| 偷看邻座 | peek | +3~8分 | 0.05~0.15 | 该科扣20分或警告 |
| 传纸条 | note_pass | +5~12分 | 0.10~0.25 | 该科扣30分+通报 |
| 手机搜题 | phone_search | +10~20分 | 0.15~0.35 | 该科零分+没收手机+mood暴跌 |
| 提前获取试卷 | leaked_paper | 全科+15~30分 | 0.02~0.05 | 全科作废 |

**触发概率公式**：

cheating_probability(profile, pool, exam_importance):
- base_tendency = max(0,(1-drive)*0.3) + max(0,(anxiety-0.5)*0.25) - resilience*0.15 + cheating_tendency
- importance_factor: 月考=1.0, 期中=1.2, 期末=1.3, 一模=1.1, 二模=1.1, 高考=0.3
- score_factor = max(0, (500-score)/500) * 0.2
- peek概率 = base_tendency * importance_factor * 0.6 + score_factor
- note_pass概率 = base_tendency * importance_factor * 0.3 + score_factor * 0.5
- phone_search概率 = base_tendency * importance_factor * 0.15 + score_factor * 0.3
- leaked_paper概率 = 0.01
- 高考时所有概率 *= 0.1

**作弊结果结构**：

CheatingResult(cheat_type, subject, score_bonus, was_caught, consequences)

**被发现后的连锁反应**：
- 该科扣分/零分
- mood -= 0.15~0.3
- anxiety += 0.1~0.2
- 手机被没收: study_hours -= 1
- 大考: 家长被通知 -> anxiety += 0.1
- 低resilience学生不悔改：resilience < 0.3时 anxiety增加但cheating_tendency不降反升+0.01

### 3.3 超常发挥模型

| 类型 | 键名 | 效果 | 触发概率 |
|------|------|------|---------|
| 灵光一现 | insight | 单科+5~15分 | resilience * 0.05 * mood * (1 - anxiety) |
| 全面超常 | full_super | 全科+10~25分 | 0.02 * mood * (1 - anxiety) * sleep_factor |

**回撤机制**：超常发挥后下一次考试回落超常增益的50-70%，通过 pool["_super_bonus_pending_retraction"] 标记实现。

### 3.4 考试失常增强

在现有 anxiety_penalty 基础上增加焦虑变化率维度：

anxiety_volatility = abs(current_anxiety - avg_anxiety_7d)
total_penalty = base_anxiety_penalty + anxiety_volatility * 15

焦虑突然飙升比长期高焦虑更致命。

### 3.5 考试流程集成

考试日每科独立生成考试分，按科目循环计算：base score + mood/anxiety/sleep调整 + 作弊检查 + 超常发挥检查 + 回撤机制。

---

## 4. 滑动窗口+情感摘要记忆系统 - EpisodicMemory

### 4.1 新增文件

v1/memory/episodic_memory.py

### 4.2 三层架构

1. **Recent Window**：保留最近30条完整记忆
2. **Compressed Archive**：每30天压缩为摘要+情感标签
3. **Emotional Index**：结构化索引（key_events, mood_trajectory, anxiety_peaks）

### 4.3 Recent Window

MemoryEntry(day, decision, context, mood, anxiety, score, subject_deltas, event_tags, emotional_valence)

窗口大小默认30条，溢出时最旧的触发压缩。

### 4.4 Compressed Archive

MemorySummary(period_start, period_end, summary_text, avg_mood, avg_anxiety, score_start, score_end, key_events, emotional_valence, dominant_subject, cheating_count, super_performance_count)

压缩方式（纯规则，不依赖LLM）：统计event_tags频率、subject_deltas累计值、mood/anxiety均值，拼接模板化摘要文本。

摘要文本模板：第{start}-{end}天：主要{行为}，{关键事件}，焦虑从{a1}到{a2}，分数从{s1}变到{s2}。

### 4.5 Emotional Index

KeyEvent(day, event_type, intensity) — 事件类型: cheating_caught, super_performance, breakdown, breakthrough, teacher_talk
TrajectoryPoint(day, value) — mood值，每周采样
AnxietyPeak(day, value, trigger) — anxiety超0.8的时刻

### 4.6 接口

兼容SimpleMemory接口（add_message, get_all_messages, clear），新增：
- get_recent(n) — 最近N条
- search_archive(keywords) — 关键词检索摘要
- get_mood_trend(last_n_weeks) — mood趋势
- get_key_events(event_type) — 关键事件
- get_anxiety_peaks() — 焦虑峰值
- compress_if_needed() — 触发压缩
- build_context_for_prompt(current_context) — 为prompt生成记忆上下文

### 4.7 Prompt注入策略

build_prompt中的记忆注入变为：
1. 近期记忆（最近5天完整文本）
2. 相关摘要（根据当天context关键词检索）
3. 情感概览（mood趋势）
4. 未来记忆（原有逻辑不变）

### 4.8 与未来记忆注入的联动

inject.py增强：
- 从情感索引提取关键转折点
- regret包含更具体的"如果当时在X事件上做Y就好了"
- 未来记忆模板增加情感维度

---

## 5. 数据流与集成方案

### 5.1 新增文件

- v1/blocks/subject_manager.py
- v1/blocks/exam_events.py
- v1/memory/episodic_memory.py

### 5.2 修改文件

| 文件 | 改动 |
|------|------|
| v1/agents/student_agent.py | SimpleMemory -> EpisodicMemory，pool增加subjects字段 |
| v1/blocks/study_block.py | _score_delta委托给SubjectManager，build_prompt注入学科状态+记忆摘要 |
| v1/simulation/environment.py | simulate_exam_score集成ExamEvents，按科生成考试分 |
| v1/memory/inject.py | regret利用情感索引，未来记忆模板增加情感转折点 |
| v1/memory/snapshot.py | 序列化/反序列化EpisodicMemory内部状态 |
| v1/config/simulation.yaml | 增加subjects/cheating_model/memory配置段 |
| v1/config/agents/*.yaml | data_pool增加subjects字段和cheating_tendency |
| v1/analysis/compare.py | 比较结果增加各科分数对比 |
| v1/analysis/visualize.py | 增加各科分数雷达图 |
| v1/analysis/report.py | 报告增加学科维度分析 |
| v1/tests/ | 新增test_subject_manager.py, test_exam_events.py, test_episodic_memory.py |

### 5.3 agent YAML 配置示例（改造后）

data_pool:
  score: 620
  subjects:
    chinese: 115
    math: 135
    english: 125
    physics: 82
    chemistry: 85
    biology: 78
profile:
  personality:
    cheating_tendency: 0.05

### 5.4 每日循环数据流

context -> LLM decision
        -> SubjectManager.daily_update(decision) -> per-subject deltas -> pool[score] = total
        -> ExamEvents.check_cheating(pool, profile, exam_importance) -> if exam day: cheating result
        -> EpisodicMemory.add(day, decision, subject_deltas, emotional_tags)
        -> EpisodicMemory.compress_if_needed()
        -> daily_row (includes per-subject scores + cheating flags + emotional valence)

### 5.5 向后兼容

- pool["score"] 仍然存在，由 SubjectManager.total_score() 写入
- daily_row 增加 subjects 字段(dict)，但原有字段不变
- EpisodicMemory 实现与 SimpleMemory 相同的接口，新增方法不影响旧调用
- compare.py 和 report.py 的原有逻辑不受影响，只是可选增加学科维度分析

### 5.6 配置参数

subjects:
  type: science
  names: [chinese, math, english, physics, chemistry, biology]
  max_scores: {chinese: 150, math: 150, english: 150, physics: 100, chemistry: 100, biology: 100}

cheating_model:
  enable: true
  types: [peek, note_pass, phone_search, leaked_paper]

super_performance_model:
  enable: true
  retraction_ratio: 0.6

memory:
  window_size: 30
  compression_interval: 30
  recent_inject_count: 5
  enable_emotional_index: true
  trajectory_sample_weekly: true

---

## 6. 测试计划

| 测试文件 | 覆盖范围 |
|---------|---------|
| test_subject_manager.py | 各科独立delta、偏科惩罚、弱科标记、总分计算、向后兼容 |
| test_exam_events.py | 作弊触发概率、被发现逻辑、连锁反应、超常发挥+回撤、考试失常增强 |
| test_episodic_memory.py | 窗口滑动、压缩触发、摘要生成、情感索引更新、检索、向后兼容 |
| test_study_block.py | 新score_delta集成、学科状态注入prompt、记忆注入prompt |
| test_environment.py | 考试分按科生成、作弊事件集成、超常发挥事件集成 |
| test_snapshot.py | EpisodicMemory序列化/反序列化 |
| test_inject.py | 增强regret生成、情感转折点提取 |
| test_score_split.py | 新学科维度下的A/B对比 |
