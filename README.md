# 若知如此

带记忆回溯的 AI 社会模拟实验。

> "若知如此，是否当初？"

## 项目结构

```text
HadWeKnown/
├── AgentSociety/     # AgentSociety2 框架（上游代码）
├── backend/          # FastAPI 后端（全栈接口 + WebSocket）
├── frontend/         # React + Vite 前端可视化
├── v1/               # 核心模拟实现（CLI + 分析）
├──china_highschool_reference.md
└── README.md
```

## AgentSociety 项目链接

- GitHub（上游项目）：https://github.com/tsinghua-fib-lab/AgentSociety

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

## 安全与提交约定

- `v1/config/simulation.yaml` 包含你的真实密钥，已在 `.gitignore` 中，**不要提交**。
- 开发和分享配置请使用 `v1/config/simulation.example.yaml`。

## License

MIT
