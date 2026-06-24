# Implementation Plan: 因果链分析器 + 导出报告

## Overview

为「若知如此」构建 P2 分析层：因果链分析引擎（自动识别 Top3 关键转折点 + Z-score 置信度）+ Markdown/JSON 双格式导出 + 前端交互式因果链可视化。

## Architecture Decisions

- **复用现有 `v1/analysis/` 模块**，不重构核心引擎
- **因果链算法**：基于 A/B daily 数据对比，找 score_delta 变化最大的决策转折点，用 Z-score 量化置信度
- **导出模块独立**：`export.py` 与 `causal_chain.py` 解耦，可独立使用
- **前端增量**：在 AnalyticsPage 新增 Tab，不改动现有图表

## Task List

### Phase 1: 后端分析引擎

- [ ] Task 1: 因果链分析核心算法 `v1/analysis/causal_chain.py`
  - Acceptance: `extract_causal_chains()` 能从 A/B daily 数据中提取 Top3 因果链；每条链包含天数、触发事件、决策变化、前后状态、Z-score 置信度、叙述文本；悖论案例被正确标记
  - Verify: `python -m pytest v1/tests/test_causal_chain.py -v`
  - Files: `v1/analysis/causal_chain.py`, `v1/tests/test_causal_chain.py`
  - Scope: M (3-5 files)

- [ ] Task 2: Markdown + JSON 导出模块 `v1/analysis/export.py`
  - Acceptance: `export_markdown()` 生成包含核心结论 + 因果链摘要 + 学科分析 + 方法说明的完整报告；`export_json()` 输出结构化 JSON 含对比数据 + 因果链 + 元数据
  - Verify: `python -m pytest v1/tests/test_export.py -v`
  - Files: `v1/analysis/export.py`, `v1/tests/test_export.py`
  - Scope: S (1-2 files)

- [ ] Task 3: 更新 `v1/analysis/report.py` 集成因果链
  - Acceptance: `write_final_report()` 接受因果链数据并写入报告；向后兼容（不传因果链时不报错）
  - Verify: `python -m pytest v1/tests/test_causal_chain.py v1/tests/test_export.py -v`
  - Files: `v1/analysis/report.py`
  - Scope: XS (1 file)

### Checkpoint: Phase 1
- [ ] 所有 v1 分析测试通过
- [ ] 用已有 session 数据验证因果链输出合理

### Phase 2: 后端 API

- [ ] Task 4: 更新 `backend/models/schemas.py` 新增因果链数据模型
  - Acceptance: `CausalChainResult` 和 `CausalChainResponse` Pydantic 模型定义完整
  - Verify: `python -m pytest backend/tests/ -v`
  - Files: `backend/models/schemas.py`
  - Scope: XS (1 file)

- [ ] Task 5: 更新 `backend/services/analysis_service.py` 集成因果链
  - Acceptance: `get_causal_chains()` 调用 `extract_causal_chains()` 并返回 `CausalChainResponse`；`export_report()` 支持 markdown/json 格式参数
  - Verify: `python -m pytest backend/tests/test_analysis.py -v`
  - Files: `backend/services/analysis_service.py`, `backend/tests/test_analysis.py`
  - Scope: S (1-2 files)

- [ ] Task 6: 更新 `backend/routers/results.py` 新增端点
  - Acceptance: `GET /results/causal-chains` 返回 Top3 因果链；`GET /results/export/markdown` 返回 Markdown 文件流；`GET /results/export/json` 返回 JSON 数据
  - Verify: `python -m pytest backend/tests/test_analysis.py -v`
  - Files: `backend/routers/results.py`
  - Scope: S (1-2 files)

### Checkpoint: Phase 2
- [ ] 所有后端测试通过
- [ ] API 端点可用（curl 验证）

### Phase 3: 前端可视化

- [ ] Task 7: 前端 API client 新增因果链方法
  - Acceptance: `resultsApi.getCausalChains()` 和 `resultsApi.exportReport(format)` 方法可用
  - Verify: `cd frontend && npm run build`
  - Files: `frontend/src/api/client.js`
  - Scope: XS (1 file)

- [ ] Task 8: 因果链可视化组件 `CausalChainCard.jsx`
  - Acceptance: 展示单条因果链的时间线 + 触发事件 + 决策变化 + 状态对比；点击展开查看详细数值变化；支持悖论标记
  - Verify: `cd frontend && npm run build`
  - Files: `frontend/src/components/CausalChainCard.jsx`
  - Scope: S (1-2 files)

- [ ] Task 9: AnalyticsPage 集成因果链 Tab
  - Acceptance: 新增"因果链"Tab；调用 API 获取数据；展示 Top3 因果链卡片列表；包含导出按钮（Markdown + JSON）
  - Verify: `cd frontend && npm run build`
  - Files: `frontend/src/pages/AnalyticsPage.jsx`
  - Scope: S (1-2 files)

### Checkpoint: Phase 3
- [ ] 前端构建成功
- [ ] AnalyticsPage 因果链 Tab 可交互

### Phase 4: 端到端验证

- [ ] Task 10: 用已有 session 数据端到端验证
  - Acceptance: 启动后端 → 调用 API → 前端展示因果链 → 导出报告内容完整
  - Verify: 手动操作验证
  - Files: 无新增
  - Scope: S

### Checkpoint: Complete
- [ ] 所有测试通过
- [ ] 前端构建成功
- [ ] 端到端流程可用
- [ ] 人类审查通过

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| 因果链算法识别不出有意义的转折点 | 高 | 用 71 个已有 session 数据验证；备选方案：基于 decision_change 文本相似度 |
| 前端 Recharts 不支持因果链可视化 | 中 | 用 Recharts 的自定义形状 + CSS 实现时间线卡片；不依赖复杂图表库 |
| 导出报告内容过于简略 | 低 | 用已有的 `report.py` 作为基线，扩展因果链部分 |

## Open Questions

- 无（已全部解决）
