# Spec: 群体统计与趋势 + 关键事件标注

## Objective

补全 P2 分析与洞察层的两个剩余功能：

1. **群体统计与趋势** — 按成绩段（S/A/B/C/D/F）分组，对比各群体的平均指标差异
2. **关键事件标注** — 自动识别分数骤变、情绪崩溃等关键转折点事件

**用户场景**：
- 教育研究者：按成绩段分析不同群体的行为模式差异
- 普通用户：看到自己所在群体的趋势，识别关键转折时刻

**成功标准**：
- 能按成绩段查看各群体的平均 mood/anxiety/sleep/study 指标
- 能自动标注分数骤变（delta > 阈值）和情绪突变事件
- 前端可交互查看群体统计图表和事件标注

## Tech Stack

- 后端: Python 3.12+, FastAPI, Pydantic v2
- 前端: React 18, Recharts, MUI
- 测试: pytest

## Project Structure

```
v1/analysis/
  group_stats.py         # 新增：群体统计分析
  event_detector.py      # 新增：关键事件自动检测

backend/
  routers/results.py     # 修改：新增 2 个端点
  services/analysis_service.py  # 修改：集成群体统计和事件检测
  models/schemas.py      # 修改：新增数据模型

frontend/src/
  components/GroupStatsCard.jsx    # 新增：群体统计图表
  components/EventAnnotationCard.jsx  # 新增：关键事件标注
  pages/AnalyticsPage.jsx          # 修改：集成新组件
```

## Code Style

```python
# 群体统计
@dataclass
class GroupStats:
    tier: str           # S/A/B/C/D/F
    count: int
    avg_score: float
    avg_mood: float
    avg_anxiety: float
    avg_sleep: float
    avg_study: float

# 关键事件
@dataclass
class KeyEvent:
    agent_id: str
    agent_name: str
    day: int
    event_type: str     # "score_surge" | "score_drop" | "mood_collapse" | "anxiety_spike"
    severity: float     # 0-1
    description: str
    metric_before: float
    metric_after: float
```

## Testing Strategy

- 单元测试: `v1/tests/test_group_stats.py` + `v1/tests/test_event_detector.py`
- 验证: 用已有 session 数据验证输出合理性

## Boundaries

- **Always**: 运行测试后提交；遵循现有代码风格
- **Ask first**: 修改 schemas.py 数据模型
- **Never**: 修改核心模拟引擎；删除现有测试

## Success Criteria

1. **群体统计**:
   - `get_group_stats()` 按成绩段分组，返回各群体的平均指标
   - 支持 A/B 两条时间线对比
   - 前端以柱状图/雷达图展示

2. **关键事件标注**:
   - `detect_key_events()` 自动识别分数骤变（score_delta 绝对值 > 阈值）和情绪突变
   - 每个事件包含：天数、类型、严重度、描述、前后数值
   - 前端以时间线 + 事件标记展示

3. **API 端点**:
   - `GET /results/group-stats` 返回各成绩段统计
   - `GET /results/key-events` 返回关键事件列表

4. **前端**:
   - AnalyticsPage 新增群体统计图表（柱状图对比各成绩段平均指标）
   - AnalyticsPage 新增关键事件时间线（标注转折点）

## Implementation Order

1. 后端分析模块 `v1/analysis/group_stats.py` + `v1/analysis/event_detector.py`
2. 后端数据模型 + 服务 + API 端点
3. 前端组件 + AnalyticsPage 集成
4. 端到端验证
