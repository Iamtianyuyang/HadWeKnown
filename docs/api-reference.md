# 若知如此 - 后端 API 接口文档

> Base URL: `http://localhost:8000`
> WebSocket: `ws://localhost:8000/ws/simulation`

---

## 目录

1. [通用](#1-通用)
2. [仿真控制 /simulation](#2-仿真控制)
3. [学生管理 /agents](#3-学生管理)
4. [结果对比 /results](#4-结果对比)
5. [场景模板 /scenarios](#5-场景模板)
6. [数据模型](#6-数据模型)

---

## 1. 通用

### `GET /`

健康检查。

**响应**
```json
{ "ok": true, "service": "had-we-known-backend" }
```

---

## 2. 仿真控制

### `GET /simulation/status`

获取当前仿真状态。

**响应** `SimulationStatus`
```json
{
  "status": "idle|running|done_a|done",
  "timeline": "A|B",
  "current_day": 4,
  "total_days": 5,
  "total_agents": 20
}
```

---

### `POST /simulation/start`

启动 Timeline A 仿真。

**请求体** `StartRequest`
```json
{
  "start_day": 0,
  "end_day": 10,
  "rewind_day": 5,
  "start_date": "2024-08-01",
  "request_interval_seconds": 0.5,
  "rng_seed": 42
}
```

**响应**
```json
{ "message": "Timeline A 已启动，共 20 个 Agent" }
```

---

### `POST /simulation/rollback`

启动 Timeline B（从 rewind_day 开始，注入未来记忆）。

**响应**
```json
{ "message": "Timeline B 已启动" }
```

---

### `POST /simulation/pause`

暂停仿真。

### `POST /simulation/resume`

恢复仿真。

### `POST /simulation/stop`

停止仿真。

### `POST /simulation/reset`

重置仿真状态。

---

### `POST /simulation/speed`

设置仿真速度。

**请求体** `SpeedRequest`
```json
{ "speed": "normal|fast|max" }
```

---

### `GET /simulation/config`

获取完整配置（含 LLM 密钥）。

**响应**
```json
{
  "run": {
    "start_date": "2024-08-01",
    "start_day": 0,
    "end_day": 10,
    "rewind_day": 5,
    "timeline_mode": "both",
    "request_interval_seconds": 0.5,
    "rng_seed": 42
  },
  "llm_request": {
    "request_type": "openai",
    "api_key": "sk-...",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    "temperature": 0.7,
    "max_tokens": 512
  }
}
```

---

### `POST /simulation/config`

保存配置。

**请求体** `SaveRunConfigRequest`
```json
{
  "start_day": 0,
  "end_day": 365,
  "llm_request": {
    "api_key": "sk-xxx",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    "temperature": 0.7
  }
}
```

---

### `GET /simulation/day-summary`

获取当日汇总。

**响应** `DaySummary`
```json
{
  "day": 4,
  "timeline": "A",
  "avg_score": 545.2,
  "avg_mood": 0.62,
  "avg_anxiety": 0.55,
  "avg_sleep_hours": 6.3,
  "avg_study_hours": 7.8,
  "score_spread": 180.5,
  "min_score": 420.0,
  "max_score": 600.5,
  "anomaly_count": 2,
  "events": ["月考", "同学互动"]
}
```

---

### `GET /simulation/events`

获取事件列表。

**响应**
```json
{ "events": [{ "day": 1, "name": "月考", "timeline": "A" }] }
```

---

### `GET /simulation/heatmap-data`

获取热力图数据。

**参数**
| 名称 | 类型 | 默认 | 说明 |
|------|------|------|------|
| metric | string | mood | 指标：mood / anxiety / score |
| timeline | string | A | 时间线：A / B |
| start_day | int | 0 | 起始天 |
| end_day | int | null | 结束天 |

**响应**
```json
{
  "metric": "mood",
  "timeline": "A",
  "start_day": 0,
  "end_day": 10,
  "agents": [
    {
      "id": "agent_001",
      "name": "陈明",
      "values": [0.65, 0.62, 0.58, ...]
    }
  ]
}
```

---

### `GET /simulation/logs`

获取仿真日志。

**参数**
| 名称 | 类型 | 默认 | 说明 |
|------|------|------|------|
| since | int | 0 | 起始序号 |
| limit | int | 200 | 返回条数 |
| include_debug | bool | false | 含 debug 日志 |

---

### `POST /simulation/snapshot`

手动保存快照。

**参数**: `tag` (string) - 快照标签

---

### `GET /simulation/llm-stats`

获取 LLM 详细统计信息（调用次数、延迟、缓存命中、熔断器状态等）。

**响应**
```json
{
  "calls_total": 420,
  "errors_total": 3,
  "cache_hits_total": 85,
  "avg_latency": 1.23,
  "provider": "deepseek",
  "call_count": 420,
  "cache_hits": 85,
  "batch_count": 12,
  "avg_latency_seconds": 1.23,
  "circuit_breaker": {
    "state": "closed",
    "failure_count": 0
  },
  "rate_limiter": {
    "max_tokens": 100,
    "refill_rate": 10.0,
    "current_tokens": 95.0
  }
}
```

---

### 会话管理

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/simulation/sessions` | 列出所有会话 |
| GET | `/simulation/sessions/{id}` | 会话详情 |
| POST | `/simulation/sessions` | 创建会话 |
| POST | `/simulation/sessions/save-current` | 保存当前运行到会话 |
| POST | `/simulation/sessions/{id}/load` | 加载会话 |
| DELETE | `/simulation/sessions/{id}` | 删除会话 |
| GET | `/simulation/sessions/{id}/replay/{tl}/days` | 会话回放天数 |
| GET | `/simulation/sessions/{id}/replay/{tl}/day/{day}` | 会话单天回放 |

---

### 教师互动

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/simulation/teacher-interactions` | 列出教师互动 |
| POST | `/simulation/teacher-interactions` | 创建教师互动 |

---

## 3. 学生管理

### `GET /agents/`

列出所有学生当前状态。

**参数**: `fields` (string, 可选) - 逗号分隔的字段名，过滤返回字段

**响应** `AgentState[]`
```json
[
  {
    "id": "agent_001",
    "name": "陈明",
    "archetype": "努力型学霸",
    "score": 583.46,
    "mood": 0.65,
    "anxiety_level": 0.55,
    "sleep_hours": 6.5,
    "study_hours": 8.0,
    "last_decision": "今天心情像坐过山车...",
    "subject_scores": { "chinese": 120.5, "math": 135.2 },
    "motivation": 0.7,
    "confidence": 0.6,
    "fatigue": 0.4
  }
]
```

---

### `GET /agents/roster`

学生花名册（静态信息）。

**参数**: `fields` (string, 可选) - 逗号分隔的字段名，过滤返回字段。例如 `fields=id,name,archetype`

---

### `GET /agents/{agent_id}`

单个学生详情。

---

### `GET /agents/{agent_id}/history`

学生历史记录。

**参数**
| 名称 | 类型 | 默认 | 说明 |
|------|------|------|------|
| timeline | string | current | A / B / current |
| metrics | string | null | 逗号分隔的指标名 |
| limit | int | null | 返回条数 |

**响应**
```json
[
  { "day": 1, "agent_id": "agent_001", "name": "陈明", "score": 580.5, "mood": 0.62 },
  { "day": 2, "agent_id": "agent_001", "name": "陈明", "score": 583.0, "mood": 0.65 }
]
```

---

### `GET /agents/relationships`

所有学生的关系数据。

**响应**
```json
{
  "agent_001": {
    "agent_id": "agent_001",
    "relationships": {
      "agent_002": {
        "agent_id": "agent_002",
        "agent_name": "林小雨",
        "value": 0.65,
        "relation_type": "friend",
        "shared_experiences": ["一起学习"]
      }
    }
  }
}
```

---

## 4. 结果对比

### `GET /results/compare`

A/B 对比数据。

**响应**
```json
{
  "summary": {
    "better": 5,
    "worse": 15,
    "equal": 0,
    "paradox_cases": 15,
    "total": 20
  },
  "agents": [
    {
      "agent_id": "agent_001",
      "name": "陈明",
      "score_a": 583.46,
      "score_b": 588.05,
      "score_delta": 4.59,
      "university_a": "B",
      "university_b": "B",
      "tier_changed": false,
      "is_paradox": false,
      "regret": "后悔没有更早开始复习数学",
      "key_change": "数学成绩提升显著"
    }
  ]
}
```

---

### `GET /results/compare/sankey`

Sankey 图数据（A/B 考试等级流向）。

---

### `GET /results/causal-chains`

因果链分析（自动识别 Top3 关键转折点）。

**参数**
| 名称 | 类型 | 默认 | 说明 |
|------|------|------|------|
| top_n | int | 3 | 返回前 N 条因果链 |

**响应** `CausalChainResponse`
```json
{
  "summary": {
    "total_agents": 20,
    "agents_with_chains": 3,
    "avg_impact": 13.53,
    "paradox_count": 2
  },
  "chains": [
    {
      "agent_id": "agent_001",
      "agent_name": "陈明",
      "turning_point_day": 4,
      "trigger_event": "A轮娱乐: 学习复盘; B轮娱乐: 自习复习",
      "decision_change": "决策未发生变化",
      "state_before": { "score": 564.0, "mood": 0.65 },
      "state_after": { "score": 582.0, "mood": 0.72 },
      "outcome_delta": 18.0,
      "confidence": 1.0,
      "narrative": "陈明在第4天出现关键转折...",
      "is_paradox": false
    }
  ],
  "methodology": "基于 A/B daily 数据对比，识别 score_delta 变化最大的决策转折点，Z-score 置信度"
}
```

---

### `GET /results/export/markdown`

导出 Markdown 格式的分析报告。

**响应**: `text/markdown` 文件流，含核心结论 + 因果链分析 + 学科分析 + 方法说明。

---

### `GET /results/export/json`

导出 JSON 格式的完整分析数据。

**响应**
```json
{
  "metadata": { "generated_at": "...", "total_agents": 20 },
  "summary": { "better": 5, "worse": 12, "equal": 3, "paradox_cases": 8, "total": 20 },
  "agents": [...],
  "causal_chains": [...],
  "methodology": { "comparison_metrics": [...], "causal_chain_method": "..." }
}
```

---

### `GET /results/group-stats`

按成绩段分组的群体统计对比。

**响应**
```json
{
  "groups": [
    {
      "tier": "A",
      "count_a": 6, "count_b": 6,
      "avg_score_a": 620.5, "avg_score_b": 625.3,
      "score_delta": 4.8,
      "avg_mood_a": 0.55, "avg_mood_b": 0.62,
      "avg_anxiety_a": 0.45, "avg_anxiety_b": 0.40
    }
  ],
  "tier_a": [{ "tier": "A", "count": 6, "avg_score": 620.5, "avg_mood": 0.55, "avg_anxiety": 0.45, "avg_sleep": 7.0, "avg_study": 6.5 }],
  "tier_b": [...]
}
```

---

### `GET /results/key-events`

自动检测的关键事件列表。

**参数**
| 名称 | 类型 | 默认 | 说明 |
|------|------|------|------|
| top_n | int | 20 | 返回前 N 个事件 |

**响应**
```json
{
  "events": [
    {
      "agent_id": "agent_001",
      "agent_name": "陈明",
      "day": 45,
      "event_type": "score_surge",
      "severity": 0.85,
      "description": "分数上升30.0分",
      "metric_before": 550.0,
      "metric_after": 580.0
    }
  ],
  "total_count": 15,
  "event_type_counts": { "score_surge": 5, "score_drop": 3, "mood_collapse": 6, "anxiety_spike": 1 }
}
```

---

### `GET /results/agents/{agent_id}/timeline`

单个学生的完整时间线。

---

### `GET /results/replay/{timeline}/days`

回放可用天数。

### `GET /results/replay/{timeline}/day/{day}`

单天回放数据。

---

## 5. 场景模板

### `GET /scenarios/templates`

列出所有预设场景。

**响应**
```json
[
  {
    "id": "gaokao",
    "name": "高考冲刺",
    "description": "高三学生的365天冲刺之路",
    "icon": "🎓",
    "category": "education",
    "tags": ["高考", "高中", "学业"],
    "agent_count": 20,
    "total_days": 365
  }
]
```

---

### `GET /scenarios/templates/{template_id}`

场景模板详情（含角色配置）。

**响应** 包含 `agent_profiles`、`environment`、`prompt_template` 等完整配置。

---

### `POST /scenarios/generate`

AI 生成自定义场景（需要 LLM 配置）。

**请求体**
```json
{
  "description": "高三学生的高考冲刺",
  "agent_count": 10,
  "total_days": 365
}
```

---

### `POST /scenarios/generate/agents`

为现有场景生成更多角色。

**请求体**
```json
{
  "template_id": "gaokao",
  "count": 5
}
```

---

### `POST /scenarios/generate/events`

为现有场景生成更多事件。

**请求体**
```json
{
  "template_id": "gaokao",
  "count": 20
}
```

---

## 6. 数据模型

### AgentState

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 学生 ID |
| name | string | 姓名 |
| archetype | string | 角色类型 |
| score | float | 当前总分 |
| mood | float | 心情 (0-1) |
| study_hours | float | 学习时长 |
| exam_score | float? | 考试成绩（考试日才有） |
| score_delta | float? | 分数变化量 |
| anxiety_level | float? | 焦虑水平 (0-1) |
| sleep_hours | float? | 睡眠时长 |
| entertainment_activity | string? | 娱乐活动描述 |
| subject_scores | dict? | 各科成绩 {chinese, math, english, physics, chemistry, biology} |
| weak_subjects | string[]? | 薄弱科目列表 |
| cheating_result | dict? | 作弊检测结果 |
| emotional_valence | float? | 情感效价 (-1~1) |
| exam_difficulty | string? | 考试难度 (easy/normal/hard) |
| day | int | 当前天数 |
| last_decision | string? | 最近决策描述 |
| future_memory | string? | 未来记忆内容（回溯注入后才有） |
| motivation | float? | 学习动机 (0-1) |
| confidence | float? | 自信心 (0-1) |
| stress_response | string? | 压力反应描述 |
| teacher_trust | float? | 教师信任度 (0-1) |
| strategy_clarity | float? | 策略清晰度 (0-1) |
| fatigue | float? | 疲劳度 (0-1) |
| discipline_risk | float? | 纪律风险 (0-1) |
| support_need | float? | 支持需求度 (0-1) |
| recent_teacher_interactions | TeacherInteraction[]? | 近期教师互动记录 |

### SimulationStatus

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | idle / running / done_a / done |
| timeline | string | 当前时间线 A/B |
| current_day | int | 当前天数 |
| total_days | int | 总天数 |
| total_agents | int | 学生数量 |

### DaySummary

| 字段 | 类型 | 说明 |
|------|------|------|
| day | int | 天数 |
| timeline | string | 时间线 |
| avg_score | float | 平均分 |
| avg_mood | float | 平均心情 |
| avg_anxiety | float | 平均焦虑 |
| avg_sleep_hours | float | 平均睡眠时长 |
| avg_study_hours | float | 平均学习时长 |
| score_spread | float | 分数离散度 |
| min_score | float | 最低分 |
| max_score | float | 最高分 |
| anomaly_count | int | 异常数量 |
| events | string[] | 当天事件列表 |

### CompareResult

| 字段 | 类型 | 说明 |
|------|------|------|
| agent_id | string | 学生 ID |
| name | string | 姓名 |
| score_a | float | 时间线 A 最终分数 |
| score_b | float | 时间线 B 最终分数 |
| score_delta | float | 分数差 (B - A) |
| university_a | string | 时间线 A 大学等级 |
| university_b | string | 时间线 B 大学等级 |
| tier_changed | bool | 等级是否发生变化 |
| is_paradox | bool | 是否为悖论案例（未来记忆反而更差） |
| regret | string | 后悔描述 |
| key_change | string | 关键变化描述 |

### CausalChainResult

| 字段 | 类型 | 说明 |
|------|------|------|
| agent_id | string | 学生 ID |
| agent_name | string | 姓名 |
| turning_point_day | int | 关键转折天数 |
| trigger_event | string | 触发事件描述 |
| decision_change | string | 决策变化描述 |
| state_before | dict | 转折前状态 {score, mood, anxiety_level, sleep_hours, study_hours} |
| state_after | dict | 转折后状态 |
| outcome_delta | float | 最终分数变化 (B - A) |
| confidence | float | 置信度 (0-1)，基于 Z-score |
| narrative | string | 因果链叙述文本 |
| is_paradox | bool | 是否为悖论案例 |

### CausalChainResponse

| 字段 | 类型 | 说明 |
|------|------|------|
| summary | dict | {total_agents, agents_with_chains, avg_impact, paradox_count} |
| chains | CausalChainResult[] | Top N 因果链列表 |
| methodology | string | 分析方法说明 |

### GroupStatsResult

| 字段 | 类型 | 说明 |
|------|------|------|
| tier | string | 成绩段 S/A/B/C/D/F |
| count | int | 该段学生数量 |
| avg_score | float | 平均分 |
| avg_mood | float | 平均心情 (0-1) |
| avg_anxiety | float | 平均焦虑 (0-1) |
| avg_sleep | float | 平均睡眠时长 |
| avg_study | float | 平均学习时长 |

### KeyEventResult

| 字段 | 类型 | 说明 |
|------|------|------|
| agent_id | string | 学生 ID |
| agent_name | string | 姓名 |
| day | int | 事件发生天数 |
| event_type | string | 事件类型: score_surge / score_drop / mood_collapse / anxiety_spike |
| severity | float | 严重度 (0-1)，基于 Z-score |
| description | string | 事件描述 |
| metric_before | float | 事件前数值 |
| metric_after | float | 事件后数值 |

### TeacherInteraction

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 互动 ID |
| day | int | 发生天数 |
| timeline | string | 时间线 A/B |
| source | string | 来源 |
| scope | string | 作用范围 |
| teacher_role | string | 教师角色 |
| target_agent_ids | string[] | 目标学生 ID 列表 |
| message | string | 互动内容 |
| intent | string? | 教师意图 |
| tone | string? | 语气 |
| student_interpretation | string? | 学生解读 |
| state_effect_summary | string? | 状态影响摘要 |
| visibility | string[] | 可见范围 |

---

## WebSocket

`ws://localhost:8000/ws/simulation`

实时推送仿真状态更新。前端通过 WebSocket 接收每日仿真结果。
