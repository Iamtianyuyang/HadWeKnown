# 若知如此

带记忆回溯的 AI 社会模拟实验。

> "若知如此，是否当初？"

## 项目结构

```text
HadWeKnown/
├── backend/              # FastAPI 后端（REST API + WebSocket）
│   ├── routers/          # API 路由
│   ├── services/         # 业务逻辑（薄门面 + 引擎事件 handler）
│   │   ├── simulation_service.py    # 仿真编排/查询（事件订阅广播、落盘）
│   │   ├── session_service.py       # 会话管理
│   │   ├── replay_service.py        # 回放数据
│   │   ├── simulation_controller.py # 仿真控制（暂停/单步/停止/速度）
│   │   ├── analysis_service.py      # 分析服务
│   │   └── snapshot_service.py      # 快照管理
│   └── ws/               # WebSocket（支持 ?timeline=A/B 订阅过滤）
├── frontend/             # React + Vite 前端可视化
│   ├── src/pages/        # 故事页 / 分析页
│   ├── src/components/   # 卡片/控制台/会话/教师互动等
│   │   └── ui/           # 设计基元（Surface/StatusBadge/ProgressBar/EmptyState）
│   ├── src/hooks/        # WS hook + 纯逻辑（wsUtils 可单测）
│   └── src/api/          # API client（全端点封装 + 全局错误拦截器）
├── v1/                   # 核心模拟引擎（无 FastAPI 依赖，可 CLI 独立运行）
│   ├── agents/           # Agent 定义
│   ├── blocks/           # 决策模块
│   ├── memory/           # 三层记忆系统
│   ├── simulation/
│   │   ├── engine.py          # 唯一每日循环（暂停/重试/事件驱动）
│   │   ├── event_bus.py       # 事件总线（引擎 -> 广播/落盘/日志解耦）
│   │   ├── llm.py             # 唯一 LLM 体系（限流/熔断/语义缓存）
│   │   ├── relationship.py    # 关系系统（Web 模拟默认启用）
│   │   └── run.py             # CLI 入口（内部复用 engine）
│   ├── analysis/         # 分析模块
│   │   ├── causal_chain.py    # 因果链分析
│   │   ├── group_stats.py     # 群体统计
│   │   ├── event_detector.py  # 关键事件检测
│   │   ├── export.py          # Markdown/JSON 导出
│   │   └── compare.py         # A/B 对比
│   └── scenarios/        # 场景模板
├── docs/                 # 文档
└── scripts/              # 开发脚本
```

## 快速开始（CLI）

1. 准备配置文件（不要提交真实密钥）：

```bash
cp v1/config/simulation.example.yaml v1/config/simulation.yaml
```

2. 运行模拟：

```bash
python -m v1.simulation.run
```

3. 常用命令行覆盖参数：

```bash
python -m v1.simulation.run \
  --start-day 0 \
  --end-day 364 \
  --rewind-day 180 \
  --request-interval-seconds 0.2
```

结果输出目录：`v1/results/`

## 配置说明（以 simulation.example.yaml 为准）

唯一模板：`v1/config/simulation.example.yaml`

本项目不再使用 `.env.example` 作为主配置入口，运行时读取 `v1/config/simulation.yaml`。

### 你关心的关键参数

- `run.start_date`：学年起始日期（用于日期和节奏）
- `run.start_day`：从第几天开始模拟
- `run.end_day`：模拟到第几天结束
- `run.rewind_day`：回溯发生在哪一天
- `run.timeline_mode`：`a_only` / `b_only` / `both`
- `run.request_interval_seconds`：每个 agent 决策后等待秒数（控制 API 调用频率）
- `run.rng_seed`：随机种子（复现实验）

### LLM 调用开关与提供商

- `llm_request.request_type: rule_based`
  - 完全不走 API，使用本地规则决策（开发/测试推荐）
- `llm_request.request_type: openai`
  - 走 OpenAI 兼容 API

提供商切换（示例）：
- OpenAI 官方：
  - `base_url: https://api.openai.com/v1`
  - `model: gpt-4o-mini`（或你配置的其他模型）
- 其他 OpenAI 兼容平台：
  - 改 `base_url` + `api_key` + `model` 即可

pytest 下是否允许真实 API：
- `llm_request.disable_api_under_pytest: true`（默认推荐）
- `llm_request.allow_openai_under_pytest: false`（默认推荐）

## 控制台输出说明

运行时会打印较详细的日级信息，包括：

- 每日总体统计：`avg_daily_score / avg_exam_score / avg_mood / avg_anxiety / avg_sleep / avg_study`
- 当日 Top3 / Bottom3
- 每位学生明细：`id / name / daily_score / exam_score / delta / mood / anxiety / sleep / study / future_mem`

注意：
- 平时分与考试分已分离展示，不再混在同一个累计字段里。
- 输出以“每天信息”为主，便于观察阶段变化。

## 全栈启动

后端（FastAPI）：

```bash
uvicorn backend.main:app --reload --port 8000
```

前端（React + Vite）：

```bash
cd frontend
npm install
npm run dev
```

访问：
- 前端：`http://localhost:5173`
- 后端接口文档：`http://localhost:8000/docs`
- WebSocket：`ws://localhost:8000/ws/simulation`

## 一键端到端联调脚本

新增脚本：`scripts/e2e_fullstack.sh`

功能：
- 同时启动后端和前端
- 自动触发一轮 10 天模拟（默认 `start_day=0, end_day=10, rewind_day=5`）
- 默认自动执行回溯（Timeline B）
- 轮询打印状态，结束后自动清理进程

运行：

```bash
bash scripts/e2e_fullstack.sh
```

只跑 Timeline A（不触发回溯）：

```bash
bash scripts/e2e_fullstack.sh --no-rollback
```

自定义天数：

```bash
bash scripts/e2e_fullstack.sh --start-day 0 --end-day 10 --rewind-day 5
```

联调后保持前后端不退出（用于持续观察）：

```bash
bash scripts/e2e_fullstack.sh --keep-running
```

日志文件：
- `.tmp/backend.e2e.log`
- `.tmp/frontend.e2e.log`

## WebSocket 排障

如果后端看到以下日志：

```text
Unsupported upgrade request.
No supported WebSocket library detected.
```

说明当前 Python 环境里 `uvicorn` 缺少 WebSocket 运行依赖。执行：

```bash
pip install "uvicorn[standard]"
```

或最小安装：

```bash
pip install websockets
```

然后重启后端。  
另外，`/ws/simulation` 是 WebSocket 专用路径，浏览器直接用 HTTP 访问不会建立实时连接。

## 典型流程

1. Timeline A 正常模拟。
2. 在 `rewind_day` 自动保存快照。
3. 注入未来记忆并启动 Timeline B。
4. 读取并对比 A/B 两条时间线结果。

## 分析与洞察（P2）

模拟完成后，可通过 API 或前端查看分析结果：

### 因果链分析

自动识别 Top3 关键转折点，基于 Z-score 置信度：

```bash
curl http://localhost:8000/results/causal-chains?top_n=3
```

### 导出报告

```bash
# Markdown 格式
curl http://localhost:8000/results/export/markdown -o report.md

# JSON 格式
curl http://localhost:8000/results/export/json -o data.json
```

### 群体统计

按成绩段 S/A/B/C/D/F 分组对比：

```bash
curl http://localhost:8000/results/group-stats
```

### 关键事件标注

自动检测分数骤变、情绪崩溃等事件：

```bash
curl http://localhost:8000/results/key-events?top_n=20
```

## 测试

```bash
# 后端 + 引擎（含长程稳定性）
python -m pytest v1/tests/ backend/tests/ -v

# 仅后端 API
python -m pytest backend/tests/ -v

# 前端（vitest）
cd frontend && npm test

# 构建前端
cd frontend && npm run build
```

测试覆盖：
- **后端**：API 端点、服务层、会话/回放/快照、B 线校验、引擎事件序列
- **引擎**：每日循环、快照恢复、关系系统、决策池、教师互动
- **算法校准**（`v1/tests/test_score_calibration.py`）：学习必涨、摆烂必跌、偏科受限、弱科追赶、状态耦合
- **行为等价**（`v1/tests/test_engine_parity.py`）：引擎 vs golden 数据逐行一致
- **前端**：utils 纯函数（format/extractNarrative）、WS 消息处理（wsUtils）
- **端到端**：全 API 冒烟 69 项 + 功能矩阵 16 项（真实 HTTP）

## API 端点

| 模块 | 端点 | 说明 |
|------|------|------|
| 仿真控制 | `POST /simulation/start` | 启动 Timeline A |
| | `POST /simulation/rollback` | 启动 Timeline B（记忆注入） |
| | `POST /simulation/pause /resume /stop /reset` | 仿真控制 |
| | `POST /simulation/step-once` | 暂停状态下单步推进一天 |
| | `POST /simulation/speed` | 速度档位 normal/fast/max |
| | `GET /simulation/status` | 当前状态 |
| | `GET /simulation/logs` | 日志（since 增量拉取） |
| | `GET /simulation/llm-stats` | LLM 统计（限流/熔断/缓存） |
| | `GET /simulation/heatmap-data` | 热力图数据（?timeline=A/B） |
| | `POST /simulation/config` | 保存运行/LLM 配置 |
| Agent | `GET /agents?timeline=A/B` | 学生列表（可从 replay 恢复指定线） |
| | `GET /agents/{id}?timeline=` | 学生详情 |
| | `GET /agents/{id}/history` | 学生历史 |
| | `GET /agents/relationships` | 关系网络（真实关系系统） |
| | `GET/POST /simulation/teacher-interactions` | 教师互动 |
| 分析 | `GET /results/compare` | A/B 对比 |
| | `GET /results/compare/sankey` | 流向数据（flows/tier_counts） |
| | `GET /results/causal-chains` | 因果链分析 |
| | `GET /results/group-stats` | 群体统计 |
| | `GET /results/key-events` | 关键事件 |
| | `GET /results/export/markdown|json` | 导出报告 |
| | `GET /results/replay/{A/B}/day/{n}` | 单日回放 |
| 会话 | `POST/GET /simulation/sessions` | 创建/列出会话 |
| | `POST /simulation/sessions/save-current` | 保存当前运行（只含本次时间线） |
| | `POST /simulation/sessions/{id}/load` | 加载会话（重建内存/可续 B 线） |
| | `GET /simulation/sessions/{id}/replay/...` | 会话回放 |
| 场景 | `GET /scenarios/templates` | 场景模板列表 |
| | `POST /scenarios/generate` | AI 生成自定义场景 |

完整 API 文档：`docs/api-reference.md`

## 安全与提交约定

- `v1/config/simulation.yaml` 包含你的真实密钥，已在 `.gitignore` 中，**不要提交**。
- 开发和分享配置请使用 `v1/config/simulation.example.yaml`。

## License

MIT
