# 前端模块索引

## 页面 (Pages)

| 文件名 | 模块名 | 职责 | 用到的主要组件 |
|--------|--------|------|---------------|
| App.jsx | App | 根组件，初始化 WebSocket、游戏循环、页面路由 | TopNavBar, OverviewPage, TimelinePage, ReplayPage, RunControlDrawer, FloatingReplayBar |
| OverviewPage.jsx | OverviewPage | 实况模拟总览面板（Tab 分组） | HeroCard, StudentGallery, ChartsGroup, TeacherInteractionPanel, AnomalyEvents, ParadoxQuickView, LogViewerDialog |
| TimelinePage.jsx | TimelinePage | A/B 时间线对比页 | CompareOverview, CompareIndividual, CompareRanking, SankeyFlow, ParadoxQuickView |
| ReplayPage.jsx | ReplayPage | 历史回放页 | StudentDrawer, ScoreTimeline, HeatmapChart |

## 组件 (Components)

| 文件名 | 模块名 | 职责 | 数据来源 |
|--------|--------|------|---------|
| TopNavBar.jsx | TopNavBar | 顶部导航栏：页面切换、模式切换、WS 状态指示 | useMode, useSimulationWS |
| HeroCard.jsx | HeroCard | 顶部摘要卡片：天数、平均分、事件 | daySummary |
| StudentGallery.jsx | StudentGallery | 学生卡片网格，含筛选器（全部/进步/退步/异常） | dayData.agents |
| StudentCard.jsx | StudentCard | 单个学生卡片：姓名、分数、情绪条、动机/信心/策略标签 | agent |
| StudentDrawer.jsx | StudentDrawer | 学生详情抽屉：基础信息+指标+图表+决策显示 | agent, agentsApi.history() |
| ChartsGroup.jsx | ChartsGroup | 图表组：平均分趋势、分数分布、档位分布、雷达图（2列网格） | dayData, daySummary |
| ScoreDistribution.jsx | ScoreDistribution | 分数分布散点图（按情绪着色） | agents |
| ComparisonDialog.jsx | ComparisonDialog | 全量 A/B 对比弹窗：含 Tab 切换 | agentsApi, resultsApi |
| FinalStateComparison.jsx | FinalStateComparison | 最终状态并列对比面板：分数/情绪/各科/档位 | agentTimeline |
| DecisionComparisonView.jsx | DecisionComparisonView | 逐日决策对比：同一天 A/B 决策并列 | agentTimeline |
| DecisionEffectChart.jsx | DecisionEffectChart | 决策效果追踪：选定决策日后 N 天的趋势 | agentTimeline |
| DecisionTimeline.jsx | DecisionTimeline | 决策时间线：关键决策在日期间的分布 | agentTimeline |
| ScoreTimeline.jsx | ScoreTimeline | A/B 分数折线图 | 外部传入数据 |
| HeatmapChart.jsx | HeatmapChart | SVG 情绪/焦虑热力图 | heatmapData |
| SubjectRadarChart.jsx | SubjectRadarChart | 学科雷达图（baseline/current/exam） | subjectScores |
| SankeyFlow.jsx | SankeyFlow | A→B 档位流动桑基图 | sankeyData |
| CompareOverview.jsx | CompareOverview | 对比总览：改善/恶化/不变摘要 | compareData |
| CompareIndividual.jsx | CompareIndividual | 单个学生 A/B 详细对比 | compareData, agentTimeline |
| CompareRanking.jsx | CompareRanking | 按分数/情绪/焦虑变化排序的学生列表 | compareData |
| ParadoxQuickView.jsx | ParadoxQuickView | 悖论案例快速卡片（有记忆反变差） | compareData |
| ParadoxPanel.jsx | ParadoxPanel | 悖论面板（旧版） | compareData |
| AnomalyEvents.jsx | AnomalyEvents | 异常事件卡片（作弊/低情绪） | events, dayData |
| TeacherInteractionPanel.jsx | TeacherInteractionPanel | 教师互动面板（发送+历史合并，Tab切换，效果反馈，LLM标记） | simulationApi, agentsApi |
| RunControlDrawer.jsx | RunControlDrawer | 右侧控制抽屉：开始/暂停/停止/配置/保存/LLM状态/日志 | simulationApi |
| LogViewerDialog.jsx | LogViewerDialog | 日志查看弹窗（搜索/级别筛选/时间线筛选/自动刷新） | simulationApi |
| FloatingReplayBar.jsx | FloatingReplayBar | 底部回放控制条：滑块+播放/暂停 | useReplayCache |
| AnimatedNumber.jsx | AnimatedNumber | 数字动画组件（framer-motion spring） | value |
| ChartErrorBoundary.jsx | ChartErrorBoundary | 图表错误边界 | children |
| Sparkline.jsx | Sparkline | 迷你趋势线 | data |
| DayLog.jsx | DayLog | 简单日志（旧版） | dayData |

## Hooks

| 文件名 | 模块名 | 职责 |
|--------|--------|------|
| useSimulationWS.js | useSimulationWS | WebSocket 连接管理，维护 dayData/status/events/缓存 |
| useReplay.js | useReplay | 回放会话管理：session 列表、逐日加载、缓存、键盘快捷键 |
| useReplayCache.js | useReplayCache | 实况回放条状态：当前日 vs 回放日 |
| useMode.jsx | useMode | 视图模式切换（simple/professional） |
| useSnackbar.jsx | useSnackbar | 消息通知 |

## Contexts

| 文件名 | 模块名 | 提供状态 |
|--------|--------|---------|
| ModeContext.jsx | ModeContext | 视图模式 + localStorage 持久化 |
| useSnackbar.jsx | SnackbarContext | 消息通知队列 |

## API

| 文件名 | 模块名 | 职责 |
|--------|--------|------|
| client.js | apiClient | Axios 实例 + 所有 API 方法定义 |

## Utils

| 文件名 | 模块名 | 职责 |
|--------|--------|------|
| format.js | format | 分数/情绪/档位格式化 + 颜色映射 |
| studentState.js | studentState | 状态分档(label) + 压力等级标签 |

## 后端关键数据端点

| 端点 | 数据 | 用于前端模块 |
|------|------|-------------|
| GET /agents/{id}/history | 单 timeline 逐日指标 | StudentDrawer |
| GET /results/agents/{id}/timeline | A/B 双 timeline 逐日数据（含 decision/future_memory） | ComparisonDialog 系列组件 |
| GET /results/compare | A/B 最终对比（分数变化/档位/paradox） | CompareOverview, CompareRanking |
| GET /results/replay/{timeline}/days | 回放眼记录 | ReplayPage |
| WS /ws/simulation | 每日实时推送 AgentState | useSimulationWS -> 所有组件 |
