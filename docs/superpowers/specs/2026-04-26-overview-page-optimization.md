# OverviewPage 优化设计

**日期**: 2026-04-26
**状态**: 已批准待实现

## 1. 目标

优化概览页，增加数据图、改进控制台、整合老师互动、调整图表布局、添加保存功能和日志查看器。

## 2. 整体布局

顶部 Tab 分组切换（减少页面垂直长度）：
- **📊 图表**（默认 Tab）：2 列网格，主要图表
- **👨‍🏫 老师互动**：合并后的互动面板
- **⚠️ 异常**：AnomalyEvents 区域
- **🔄 A/B 对比**：ParadoxQuickView 区域

固定区域（始终显示）：
- 仿真状态条 + 进度条
- HeroCard（摘要指标）
- StudentGallery（学生卡片网格）
- StudentDrawer（点击学生弹出，已有）

## 3. 图表区域 (ChartsGroup)

### 3.1 现有图表改进
- **平均分趋势**：改为真实数据（从 `daySummary` 和 API 获取历史），不再用 mock 数据
- **档位分布**：保留不变（柱状图）
- **学科雷达**：保留，所有模式下可见（不再仅 professional）

### 3.2 新增图表
- **分数分布散点图**：X 轴=学生索引，Y 轴=分数，每个点代表一名学生，颜色区分情绪值。可观察整体分数集中程度和异常值

### 3.3 布局
- 2 列网格：平均分趋势 + 分数分布 / 档位分布 + 学科雷达
- 响应式：窄屏时回退到 1 列

## 4. 控制台 (RunControlDrawer)

保持右侧 Drawer（380px），改进内容：

### 4.1 新增功能
- **💾 保存按钮**：调用 `saveCurrentToSession()`，保存后显示 session 名称
- **LLM 状态面板**：显示连接状态、错误数、缓存使用率、请求总数、平均延迟
- **折叠日志预览**：可展开/折叠的日志摘要，底部显示最近 5 条，点击"查看更多"触发日志弹窗

### 4.2 自动保存
- 模拟完成时（status === 'done'）自动调用 `saveCurrentToSession(name)`，用时间戳命名

## 5. 老师互动 (合并面板)

### 5.1 架构
- **TeacherPanel** 和 **TeacherEventFeed** 合并为一个组件 `TeacherInteractionPanel`
- Tab 切换：发送互动 | 历史记录

### 5.2 发送 Tab
- 范围、老师身份选择（保留原有字段）
- 目标学生选择（范围非全班时）
- 消息输入框
- **上次效果反馈**（新增）：
  - 显示上一条已发送消息的 `state_effect_summary`（来自发送接口返回）
  - 绿色左侧边框 + 背景底色区分效果正面的
  - 发送前为空，发送后自动展示
- 发送按钮

### 5.3 历史记录 Tab
- 按天倒序排列
- 每条显示：老师角色、来源（用户 / LLM，颜色标签区分）、天、消息内容
- 影响摘要（带加分/扣分颜色）

## 6. 保存模拟

### 6.1 手动保存
- 控制台新增「💾 保存」按钮
- 调用 `simulationApi.saveCurrentSession(name)`（已有后端接口）
- 保存成功后 Snackbar 提示 session 名称

### 6.2 自动保存
- 在 `App.jsx` 的 `useEffect`（每 3 秒轮询）中检测 `status.status === 'done'`，自动触发保存

## 7. 日志查看器 (LogViewerDialog)

### 7.1 触发入口
- 控制台折叠日志预览点击「查看更多」
- 概览页底部独立按钮

### 7.2 功能
- Modal 弹窗，宽 700px，高 500px
- 搜索框（按关键字过滤消息）
- 级别筛选（ALL / ERROR / WARN / INFO）
- 时间线筛选（ALL / A / B）
- 日志列表：Day | Level | Message 三列布局
- 错误行红色背景高亮
- 自动刷新（2 秒轮询）
- 底部统计：总数

## 8. 数据流

### 新增 API 调用
- `agentsApi.list()` 获取分数分布数据（已有）
- `simulationApi.getLogs({since, limit, level})` 获取日志（已有，增强筛选参数）
- `simulationApi.saveCurrentSession(name)` 保存模拟（已有）
- `simulationApi.getStatus()` 用于自动保存检测（已有）

### 现有的无需改动
- `daySummary`（WebSocket 推送）
- `dayData.agents`（WebSocket 推送）
- `compareData`（3 秒轮询）

## 9. 新增/修改文件清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `frontend/src/pages/OverviewPage.jsx` | 修改 | Tab 分组布局、整合新组件 |
| `frontend/src/components/ChartsGroup.jsx` | 修改 | 2 列网格、真实数据、新增散点图 |
| `frontend/src/components/ScoreDistribution.jsx` | 新建 | 分数分布散点图 |
| `frontend/src/components/RunControlDrawer.jsx` | 修改 | 新增保存按钮、LLM 状态、折叠日志 |
| `frontend/src/components/TeacherInteractionPanel.jsx` | 新建 | 合并 TeacherPanel + TeacherEventFeed |
| `frontend/src/components/TeacherPanel.jsx` | 删除 | 被合并面板替代 |
| `frontend/src/components/TeacherEventFeed.jsx` | 删除 | 被合并面板替代 |
| `frontend/src/components/LogViewerDialog.jsx` | 新建 | 日志弹出窗口 |
| `frontend/src/api/client.js` | 修改 | 若需添加新 API 方法 |
| `frontend/src/pages/App.jsx` | 修改 | 自动保存逻辑 |

## 10. 非目标

- 不改动 TimelinePage、ReplayPage
- 不改动 StudentDrawer（上次已完成）
- 不改动后端 API 结构（使用已有端点）
- 不做拖拽自由布局（用户选了混合）
