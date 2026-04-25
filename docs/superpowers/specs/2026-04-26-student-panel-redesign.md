# 学生详情面板重设计

**日期**: 2026-04-26
**状态**: 已批准待实现

## 1. 目标

学生详情面板聚焦 LLM 返回的决策和未来记忆展示，以 A/B 对比视图为核心，让用户直观看到"有/无未来记忆"如何影响学生决策和最终表现。

## 2. 架构

```
StudentGallery (学生卡片网格)
  └─ StudentCard → onClick → StudentDrawer v2 (右侧抽屉, 宽 500px)
       ├─ 顶部: 头像/姓名/档位 (不变)
       ├─ 指标网格: 分数/情绪/焦虑/睡眠/学习/考试 (不变)
       ├─ A/B 最终状态对比摘要卡片
       │    ├─ 左栏 Timeline A: 总分、情绪、焦虑、各科分数
       │    └─ 右栏 Timeline B: 总分(+delta)、情绪、焦虑、各科分数
       ├─ A/B 趋势图切换 (双线叠加: A 蓝 / B 橙)
       │    ├─ 成绩变化
       │    ├─ 情绪变化
       │    └─ 焦虑变化
       ├─ 学科雷达图 (保留)
       └─ [查看完整对比] 按钮
            └─ onClick → ComparisonDialog (Modal, 宽 800-900px)
                 ├─ Tab 1: 最终状态对比 (FinalStateComparison)
                 ├─ Tab 2: 逐日决策对比 (DecisionComparisonView)
                 ├─ Tab 3: 决策效果追踪 (DecisionEffectChart)
                 └─ Tab 4: 决策时间线 (DecisionTimeline)
```

## 3. 数据流

### StudentDrawer (抽屉概览)
- 打开时并行请求:
  - `agentsApi.history(id, timeline='A', metrics='score,mood,anxiety_level,subject_scores,day', limit=30)`
  - `agentsApi.history(id, timeline='B', metrics='score,mood,anxiety_level,subject_scores,day', limit=30)`
- 实况模式: 监听 `dayData`，当前活跃 timeline 更新时刷新对应侧数据
- 展示: 仅最后一天数据做最终对比 + 全部历史做双线趋势图

### ComparisonDialog (完整对比弹窗)
- 打开时调用 `resultsApi.getAgentTimeline(id)` → 返回:
  ```json
  {
    "timeline_a": [{ "day": 1, "score": ..., "decision": ..., ... }, ...],
    "timeline_b": [{ "day": 1, "score": ..., "decision": ..., "future_memory": ..., ... }, ...]
  }
  ```
- 各 Tab 从同一数据源切片展示，避免重复请求

## 4. 组件设计

### 4.1 FinalStateComparison (Tab 1)
- 双栏布局，左 A 右 B
- 每栏展示: 总分（B 侧带 delta 颜色）、情绪值、焦虑值、睡眠时间、学习时长、档位
- 各科分数 3×2 网格，B 侧有提升的科目绿色标注
- 底部: 该学生的 regret 文本（如果有）

### 4.2 DecisionComparisonView (Tab 2)
- 三列表格: 天 | A 决策 | B 决策
- B 决策列背景浅橙色 (#fff8f0)，与 A 列视觉区分
- 决策文本过长时截断 + 可点击展开全文
- 如果某天 B 有 future_memory，在 B 决策下方以斜体小字显示"未来记忆提示: ..."
- 懒加载分页，每次 10 天，滚动加载更多

### 4.3 DecisionEffectChart (Tab 3)
- 顶部两个下拉选择器:
  - 选择决策日: 下拉列出所有有决策记录的日期 + 决策摘要
  - 选择追踪窗口: 后续 3/5/7/10 天
- 主体: Recharts LineChart，X 轴为天数，两条线:
  - 蓝线 A: 选定日之后该学生的分数变化
  - 橙线 B: 选定日之后该学生的分数变化
- 图例下方: 统计摘要（A/B 决策后均分变化）

### 4.4 DecisionTimeline (Tab 4)
- 两条独立水平时间线上下排列:
  - 上: Timeline A (蓝色), 下: Timeline B (橙色)
  - X 轴对齐天数
- 每个决策日一个圆点标记
- 与另一条时间线存在显著决策差异的日期高亮（外发光）
- 悬停/hover 显示该日决策文本

## 5. 前后端一致 & 同步

### 信息一致性
- **字段映射**: 前端展示的中文标签与后端 `AgentState` / `analysis_service.get_agent_timeline()` 字段一一对应，维护在 `MODULES.md`
- **对比数据源**: 概览用 `agentsApi.history()`（轻量），弹窗用 `resultsApi.getAgentTimeline()`（完整），避免数据口径不一致

### 实况同步
- StudentDrawer 打开时注册 `dayData` 监听:
  - 如果 `timeline === 'A'` 且新数据到达 → 刷新 A 侧
  - 如果 `timeline === 'B'` 且新数据到达 → 刷新 B 侧
- ComparisonDialog 打开后不自动刷新（用户关闭重新打开时重新获取）

## 6. 新增/修改文件清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `frontend/src/components/StudentDrawer.jsx` | 修改 | 增加 A/B 对比摘要 + 双线趋势图 + 查看完整对比按钮 |
| `frontend/src/components/ComparisonDialog.jsx` | 新建 | 完整对比弹窗，含 4 个 Tab |
| `frontend/src/components/FinalStateComparison.jsx` | 新建 | Tab 1: 最终状态对比 |
| `frontend/src/components/DecisionComparisonView.jsx` | 新建 | Tab 2: 逐日决策对比 |
| `frontend/src/components/DecisionEffectChart.jsx` | 新建 | Tab 3: 决策效果追踪图 |
| `frontend/src/components/DecisionTimeline.jsx` | 新建 | Tab 4: 决策时间线 |
| `frontend/src/api/client.js` | 修改 | 若有新的 API 调用方法 |
| `frontend/MODULES.md` | 已创建 | 模块索引参考 |

## 7. 非目标（明确不做）

- 不改动 OverviewPage、TimelinePage、ReplayPage 等其他页面
- 不引入 Redux 等新状态管理库
- 不改动后端 API 结构（仅使用已有端点）
- 不做 LLM 推理过程的原始文本展示（用户未选）
- 不改动移动端适配（已有 SwipeableDrawer 行为保留）
