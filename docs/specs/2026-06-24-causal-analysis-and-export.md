# Spec: 因果链分析器 + 导出报告

## Objective

为「若知如此」构建 P2 分析与洞察层的两个核心功能：

1. **因果链分析器** — 自动识别导致 A/B 时间线差异的关键因果路径，输出 Top3 关键转折点 + 文本描述 + 可视化数据
2. **导出报告** — 将分析结果导出为 Markdown（人类可读）+ JSON（结构化数据源）

**用户场景**：
- 教育研究者：获取"哪些事件/决策导致了结果差异"的因果证据，用于论文
- 内容创作者：获取可直接用于叙事的因果链素材
- 普通用户：理解"知道未来"如何改变了结局

**成功标准**：
- 能从 A/B 对比数据中自动提取 Top3 关键因果路径
- 每条因果路径包含：触发事件 → Agent 决策 → 状态变化 → 最终结果
- Markdown 报告包含完整分析结论
- JSON 输出包含前端可视化所需的结构化数据
- 前端 Sankey 图可扩展展示因果流

## Tech Stack

- **后端**: Python 3.12+, FastAPI, Pydantic v2
- **分析引擎**: 纯 Python（无额外依赖），复用 `v1/analysis/` 模块
- **前端**: React 18, Recharts（已有），Axios
- **测试**: pytest + pytest-asyncio

## Commands

```
# 运行后端测试
cd /home/tianyy/code/HadWeKnown && python -m pytest v1/tests/ backend/tests/ -v

# 运行前端开发服务器
cd /home/tianyy/code/HadWeKnown/frontend && npm run dev

# 运行后端开发服务器
cd /home/tianyy/code/HadWeKnown && bash scripts/dev.sh
```

## Project Structure

```
v1/analysis/
  compare.py              # 已有：A/B 对比逻辑
  report.py               # 已有：基础报告生成
  causal_chain.py         # 新增：因果链分析引擎
  export.py               # 新增：Markdown + JSON 导出

backend/
  routers/results.py      # 已有：修改，新增因果链和导出端点
  services/analysis_service.py  # 已有：修改，集成因果链分析

frontend/src/
  pages/AnalyticsPage.jsx # 已有：修改，新增因果链可视化 Tab
  components/CausalChainCard.jsx  # 新增：因果链可视化组件
```

## Code Style

遵循项目现有风格：

```python
# 后端：Pydantic BaseModel + 类型标注
class CausalChainResult(BaseModel):
    agent_id: str
    agent_name: str
    turning_point_day: int
    trigger_event: str
    decision_change: str
    state_before: dict[str, float]
    state_after: dict[str, float]
    outcome_delta: float
    confidence: float
    narrative: str

# 分析函数：纯函数，接受数据返回结果
def extract_causal_chains(
    timeline_a: list[dict],
    timeline_b: list[dict],
    regrets: dict[str, dict],
    top_n: int = 3,
) -> list[CausalChainResult]:
    ...
```

## Testing Strategy

- **单元测试**: `v1/tests/test_causal_chain.py` — 测试因果链提取算法
- **单元测试**: `v1/tests/test_export.py` — 测试 Markdown/JSON 导出格式
- **集成测试**: `backend/tests/test_analysis.py` — 测试 API 端点
- **验证方式**: 用已有的 71 个 session 数据验证分析结果合理性

## Boundaries

- **Always**: 运行测试后提交；遵循现有代码风格；保持向后兼容（现有 API 不变）
- **Ask first**: 修改 `schemas.py` 数据模型；新增前端组件
- **Never**: 修改核心模拟引擎；删除现有测试；引入新的 Python 依赖

## Success Criteria

1. **因果链分析器**:
   - `extract_causal_chains()` 能从 A/B daily 数据中识别出 score_delta 最大的转折点
   - 每条因果链包含：天数、触发事件、决策变化、前后状态对比、置信度、叙述文本
   - Top3 按影响力排序（score_delta 绝对值）
   - 悖论案例（knowing future 反而更差）被正确标记

2. **导出报告**:
   - Markdown 报告包含：核心结论、因果链摘要、学科分析、方法说明
   - JSON 输出包含：完整对比数据 + 因果链数据 + 元数据
   - 导出端点支持流式下载

3. **API 端点**:
   - `GET /results/causal-chains` 返回 Top3 因果链
   - `GET /results/export/markdown` 返回 Markdown 报告
   - `GET /results/export/json` 返回完整 JSON 数据

4. **前端可视化**:
   - AnalyticsPage 新增"因果链"Tab
   - 因果链以时间线 + 决策变化卡片形式展示
   - 可点击展开查看详细状态变化

## Data Model

### CausalChainResult

```json
{
  "agent_id": "agent_001",
  "agent_name": "陈明",
  "turning_point_day": 45,
  "trigger_event": "期中考试数学不及格",
  "decision_change": "从每天2小时数学增加到4小时",
  "state_before": {
    "score": 520.0,
    "mood": 0.45,
    "anxiety_level": 0.72,
    "study_hours": 6.0
  },
  "state_after": {
    "score": 558.0,
    "mood": 0.62,
    "anxiety_level": 0.55,
    "study_hours": 8.5
  },
  "outcome_delta": 38.0,
  "confidence": 0.85,
  "narrative": "陈明在期中考试数学失利后，将更多时间投入数学复习，最终总分提升38分。未来记忆让他提前意识到数学的重要性。",
  "is_paradox": false
}
```

### CausalChainResponse

```json
{
  "summary": {
    "total_agents": 20,
    "agents_with_chains": 15,
    "avg_impact": 25.3,
    "paradox_count": 3
  },
  "chains": [CausalChainResult, ...],
  "methodology": "基于 A/B 时间线 daily 数据对比，识别 score_delta 变化最大的决策转折点"
}
```

## Open Questions

1. ~~置信度如何计算？~~ → **Z-score**：基于 state_before → state_after 的变化幅度与整体分布的 Z-score
2. ~~前端因果链可视化是否需要交互？~~ → **交互展开**：点击卡片展开查看详细状态变化
3. ~~Markdown 报告是否需要模板自定义？~~ → **不需要**：固定模板即可

## Implementation Order

1. 后端分析引擎 `v1/analysis/causal_chain.py`
2. 后端导出模块 `v1/analysis/export.py`
3. 后端 API 端点 `backend/routers/results.py`
4. 单元测试 `v1/tests/test_causal_chain.py` + `v1/tests/test_export.py`
5. 集成测试 `backend/tests/test_analysis.py`
6. 前端因果链组件 `CausalChainCard.jsx`
7. 前端 AnalyticsPage 集成
