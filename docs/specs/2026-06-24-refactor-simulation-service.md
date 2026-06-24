# Spec: 重构 simulation_service.py

## Objective

将 2011 行的 `backend/services/simulation_service.py` 渐进式拆分为多个职责单一的模块，提升代码可维护性。

**拆分策略**：渐进式提取，每步保持系统可用，现有 78 个测试全部通过。

**自然拆分点**（按依赖从低到高排序）：

1. **SessionService** (~200行) — 会话 CRUD，几乎无外部依赖
2. **ReplayService** (~150行) — 回放数据管理，依赖 output_dir
3. **AgentQueryService** (~100行) — Agent 状态查询/历史/关系
4. **SimulationController** (~300行) — 仿真控制 (start/pause/resume/stop)
5. **DaySimulator** (~400行) — 每日仿真逻辑 (agent 决策/状态更新/LLM 调用)
6. **SimulationService** (~剩余) — 保留为门面，委托给上述模块

## Project Structure

```
backend/services/
  simulation_service.py      # 瘦身后的门面，委托调用
  session_service.py         # 新增：会话 CRUD
  replay_service.py          # 新增：回放数据管理
  agent_query_service.py     # 新增：Agent 查询
  simulation_controller.py   # 新增：仿真控制
  day_simulator.py           # 新增：每日仿真逻辑
  snapshot_service.py        # 已有：快照管理
  analysis_service.py        # 已有：分析服务
```

## Code Style

```python
# 新模块：独立类，依赖通过构造函数注入
class SessionService:
    def __init__(self, sessions_dir: Path, output_dir: Path, config_dir: Path):
        self.sessions_dir = sessions_dir
        self.output_dir = output_dir
        self.config_dir = config_dir

    def create(self, name: str | None = None, ...) -> dict: ...
    def list_all(self) -> list[dict]: ...
    def get(self, session_id: str) -> dict | None: ...
    def delete(self, session_id: str) -> bool: ...
    def save_current(self, ...) -> dict: ...
    def load(self, session_id: str) -> bool: ...

# 门面：保持现有 API 不变
class SimulationService:
    def __init__(self, ...):
        self._session_svc = SessionService(...)
        self._replay_svc = ReplayService(...)

    def create_session(self, name=None, description=""):
        return self._session_svc.create(name, description)
```

## Testing Strategy

- 每提取一个模块，运行全部 78 个测试验证
- 新模块写独立单元测试
- 集成测试确保门面委托正确

## Boundaries

- **Always**: 每步提取后运行全部测试；保持 API 签名不变
- **Ask first**: 修改类名或方法签名
- **Never**: 修改核心模拟引擎逻辑；删除现有测试；引入新依赖

## Implementation Order

1. 提取 SessionService（最独立，依赖最少）
2. 提取 ReplayService（回放数据管理）
3. 提取 AgentQueryService（Agent 查询）
4. 提取 SimulationController（仿真控制）
5. 提取 DaySimulator（每日仿真逻辑）
6. 瘦身 SimulationService 为门面
7. 清理 imports 和死代码

## Success Criteria

- SimulationService < 300 行（当前 2011 行）
- 每个新模块 < 300 行
- 78 个测试全部通过
- API 端点行为不变
