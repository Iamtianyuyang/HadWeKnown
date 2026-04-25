# Integrated Frontend and Teacher System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add safe frontend control/visualization flows while introducing richer student soft state, teacher interaction events, and prompt-driven indirect teacher influence.

**Architecture:** Extend the existing student simulation instead of introducing a separate autonomous teacher agent. Backend work adds teacher-event persistence and richer student state into the existing `StudentAgent -> StudyBlock -> SimulationService -> API` pipeline; frontend work layers a right-side control drawer, local chart safety boundaries, and teacher/state views onto the current app shell.

**Tech Stack:** Python, FastAPI, Pydantic, React, MUI, Recharts, pytest, Vite

---

## File Structure

### Backend files to modify

| File | Responsibility |
|---|---|
| `v1/agents/student_agent.py` | initialize new student soft-state defaults and teacher interaction helpers |
| `v1/blocks/study_block.py` | expand prompt, parse teacher influence output, apply bounded soft-state updates |
| `v1/simulation/run.py` | trigger LLM teacher events at key checkpoints and include teacher context in day rows |
| `backend/models/schemas.py` | expose new student-state fields and teacher interaction models to API clients |
| `backend/services/simulation_service.py` | persist teacher events, expose richer agent state, add teacher-event API methods |
| `backend/routers/simulation.py` | add endpoints for teacher interaction submission and teacher event listing |
| `backend/routers/agents.py` | optionally expose teacher/state-related fields in filtered responses |

### Backend files to create

| File | Responsibility |
|---|---|
| `v1/teacher/interaction.py` | normalize teacher events, classify scope/tone/intent, bound soft-state deltas |
| `v1/tests/test_teacher_interactions.py` | backend tests for teacher events, soft-state updates, and prompt behavior |

### Frontend files to modify

| File | Responsibility |
|---|---|
| `frontend/src/api/client.js` | add teacher interaction endpoints |
| `frontend/src/pages/App.jsx` | replace inline controls with right-side drawer shell |
| `frontend/src/components/TopNavBar.jsx` | reduce top bar to navigation/status/open-drawer action |
| `frontend/src/components/StudentDrawer.jsx` | render richer student state, teacher history, safe chart toggles |
| `frontend/src/components/SubjectRadarChart.jsx` | enforce safe layer toggles and never pass invalid data to Recharts |
| `frontend/src/pages/ReplayPage.jsx` | reuse safe student-detail visualization and teacher event context |
| `frontend/src/components/StudentCard.jsx` | show compact student-state strip |
| `frontend/src/pages/OverviewPage.jsx` | surface recent teacher interactions |

### Frontend files to create

| File | Responsibility |
|---|---|
| `frontend/src/components/RunControlDrawer.jsx` | right-side run-control drawer with status, actions, parameter form |
| `frontend/src/components/TeacherPanel.jsx` | user/LLM teacher interaction controls and event list |
| `frontend/src/components/ChartErrorBoundary.jsx` | local error boundary for chart surfaces |
| `frontend/src/components/TeacherEventFeed.jsx` | teacher intervention timeline card |
| `frontend/src/utils/studentState.js` | display helpers for soft-state bands and labels |

---

### Task 1: Add backend models for teacher interactions and student soft state

**Files:**
- Modify: `backend/models/schemas.py`
- Test: `v1/tests/test_teacher_interactions.py`

- [ ] **Step 1: Write the failing backend schema test**

```python
from backend.models.schemas import AgentState, TeacherInteraction


def test_agent_state_exposes_soft_state_fields():
    state = AgentState(
        id="agent_001",
        name="陈明",
        archetype="沉默的学霸",
        score=620.0,
        mood=0.62,
        study_hours=8.0,
        day=1,
        motivation=0.7,
        confidence=0.8,
        stress_response="stabilizing",
        teacher_trust=0.6,
        strategy_clarity=0.75,
        fatigue=0.3,
        discipline_risk=0.2,
        support_need=0.4,
    )
    assert state.motivation == 0.7
    assert state.stress_response == "stabilizing"


def test_teacher_interaction_schema_round_trip():
    event = TeacherInteraction(
        id="ti_001",
        day=3,
        timeline="A",
        source="user_teacher",
        scope="group",
        teacher_role="班主任",
        target_agent_ids=["agent_001", "agent_002"],
        message="这次先别慌，先把错题整理完。",
        intent="安抚",
        tone="坚定",
    )
    assert event.scope == "group"
    assert event.teacher_role == "班主任"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest v1/tests/test_teacher_interactions.py -k "schema" -v`
Expected: FAIL with import or missing-field errors for `TeacherInteraction` / soft-state fields.

- [ ] **Step 3: Add schema fields and model definitions**

```python
class TeacherInteraction(BaseModel):
    id: str
    day: int
    timeline: str
    source: str
    scope: str
    teacher_role: str
    target_agent_ids: list[str] = []
    message: str
    intent: Optional[str] = None
    tone: Optional[str] = None
    student_interpretation: Optional[str] = None
    state_effect_summary: Optional[str] = None
    visibility: list[str] = []


class AgentState(BaseModel):
    # existing fields ...
    motivation: Optional[float] = None
    confidence: Optional[float] = None
    stress_response: Optional[str] = None
    teacher_trust: Optional[float] = None
    strategy_clarity: Optional[float] = None
    fatigue: Optional[float] = None
    discipline_risk: Optional[float] = None
    support_need: Optional[float] = None
    recent_teacher_interactions: Optional[list[TeacherInteraction]] = None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest v1/tests/test_teacher_interactions.py -k "schema" -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/models/schemas.py v1/tests/test_teacher_interactions.py
git commit -m "feat: add teacher interaction and student soft state schemas"
```

### Task 2: Create teacher interaction domain helpers

**Files:**
- Create: `v1/teacher/interaction.py`
- Test: `v1/tests/test_teacher_interactions.py`

- [ ] **Step 1: Write the failing helper tests**

```python
from v1.teacher.interaction import build_teacher_interaction, clamp_soft_state_delta


def test_build_teacher_interaction_defaults_visibility():
    event = build_teacher_interaction(
        day=2,
        timeline="A",
        source="user_teacher",
        scope="individual",
        teacher_role="数学老师",
        target_agent_ids=["agent_001"],
        message="先把压轴题拆开。",
    )
    assert event["visibility"] == ["overview", "student_detail", "replay"]


def test_clamp_soft_state_delta_limits_extreme_values():
    assert clamp_soft_state_delta(0.9) == 0.12
    assert clamp_soft_state_delta(-0.9) == -0.12
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest v1/tests/test_teacher_interactions.py -k "interaction" -v`
Expected: FAIL because `v1.teacher.interaction` does not exist.

- [ ] **Step 3: Write the helper module**

```python
import uuid


def clamp_soft_state_delta(value: float, limit: float = 0.12) -> float:
    return max(-limit, min(limit, float(value)))


def build_teacher_interaction(*, day, timeline, source, scope, teacher_role, target_agent_ids, message, intent=None, tone=None):
    return {
        "id": f"ti_{uuid.uuid4().hex[:8]}",
        "day": day,
        "timeline": timeline,
        "source": source,
        "scope": scope,
        "teacher_role": teacher_role,
        "target_agent_ids": list(target_agent_ids),
        "message": message,
        "intent": intent,
        "tone": tone,
        "student_interpretation": None,
        "state_effect_summary": None,
        "visibility": ["overview", "student_detail", "replay"],
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest v1/tests/test_teacher_interactions.py -k "interaction" -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add v1/teacher/interaction.py v1/tests/test_teacher_interactions.py
git commit -m "feat: add teacher interaction helpers"
```

### Task 3: Initialize and persist richer student soft state

**Files:**
- Modify: `v1/agents/student_agent.py`
- Modify: `backend/services/simulation_service.py`
- Test: `v1/tests/test_teacher_interactions.py`

- [ ] **Step 1: Write the failing student-state test**

```python
from v1.agents.student_agent import StudentAgent


def test_student_agent_sets_default_soft_state(fake_llm):
    agent = StudentAgent(
        agent_id="agent_001",
        name="陈明",
        profile={"personality": {"anxiety": 0.4}, "archetype": "沉默的学霸"},
        data_pool={"score": 620, "mood": 0.6, "study_hours": 8},
        llm=fake_llm,
    )
    assert agent.custom_data_pool["motivation"] == 0.6
    assert agent.custom_data_pool["stress_response"] == "stabilizing"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest v1/tests/test_teacher_interactions.py -k "default_soft_state" -v`
Expected: FAIL due to missing keys.

- [ ] **Step 3: Add defaults and API serialization**

```python
soft_defaults = {
    "motivation": 0.6,
    "confidence": 0.55,
    "stress_response": "stabilizing",
    "teacher_trust": 0.5,
    "strategy_clarity": 0.5,
    "fatigue": 0.35,
    "discipline_risk": 0.3,
    "support_need": 0.4,
}
for key, value in soft_defaults.items():
    self.custom_data_pool.setdefault(key, value)
```

```python
state = AgentState(
    # existing fields ...
    motivation=float(agent.custom_data_pool.get("motivation", 0.6)),
    confidence=float(agent.custom_data_pool.get("confidence", 0.55)),
    stress_response=str(agent.custom_data_pool.get("stress_response", "stabilizing")),
    teacher_trust=float(agent.custom_data_pool.get("teacher_trust", 0.5)),
    strategy_clarity=float(agent.custom_data_pool.get("strategy_clarity", 0.5)),
    fatigue=float(agent.custom_data_pool.get("fatigue", 0.35)),
    discipline_risk=float(agent.custom_data_pool.get("discipline_risk", 0.3)),
    support_need=float(agent.custom_data_pool.get("support_need", 0.4)),
)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest v1/tests/test_teacher_interactions.py -k "default_soft_state" -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add v1/agents/student_agent.py backend/services/simulation_service.py v1/tests/test_teacher_interactions.py
git commit -m "feat: expose richer student soft state"
```

### Task 4: Expand student prompt and bounded teacher-effect updates

**Files:**
- Modify: `v1/blocks/study_block.py`
- Test: `v1/tests/test_teacher_interactions.py`

- [ ] **Step 1: Write the failing prompt/update tests**

```python
from v1.blocks.study_block import StudyBlock


def test_build_prompt_includes_teacher_context(fake_agent, fake_llm):
    block = StudyBlock(llm=fake_llm, agent=fake_agent)
    fake_agent.custom_data_pool["recent_teacher_interactions"] = [
        {"teacher_role": "班主任", "message": "先别慌，先整理错题。", "scope": "individual"}
    ]
    prompt = block.build_prompt("今天月考成绩出来了")
    assert "最近老师互动" in prompt
    assert "先别慌，先整理错题" in prompt


def test_update_from_decision_applies_bounded_teacher_effect(fake_agent, fake_llm):
    block = StudyBlock(llm=fake_llm, agent=fake_agent)
    fake_agent.custom_data_pool["motivation"] = 0.5
    fake_agent.custom_data_pool["pending_teacher_effect"] = {"motivation": 0.5, "confidence": -0.5}
    block.update_from_decision("今天先复盘数学错题。", "老师刚找我谈话")
    assert fake_agent.custom_data_pool["motivation"] <= 0.62
    assert fake_agent.custom_data_pool["confidence"] >= 0.43
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest v1/tests/test_teacher_interactions.py -k "teacher_context or bounded_teacher_effect" -v`
Expected: FAIL due to missing prompt section / effect application.

- [ ] **Step 3: Implement minimal prompt expansion and bounded update logic**

```python
teacher_section = ""
recent_teacher = pool.get("recent_teacher_interactions") or []
if recent_teacher:
    lines = []
    for event in recent_teacher[-3:]:
        lines.append(f"- {event.get('teacher_role', '老师')}（{event.get('scope', 'individual')}）: {event.get('message', '')}")
    teacher_section = "\n最近老师互动：\n" + "\n".join(lines) + "\n"
```

```python
pending_effect = pool.pop("pending_teacher_effect", None) or {}
for field in ["motivation", "confidence", "teacher_trust", "strategy_clarity", "fatigue", "discipline_risk", "support_need"]:
    if field in pending_effect:
        current = float(pool.get(field, 0.5))
        delta = max(-0.12, min(0.12, float(pending_effect[field])))
        pool[field] = max(0.0, min(1.0, current + delta))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest v1/tests/test_teacher_interactions.py -k "teacher_context or bounded_teacher_effect" -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add v1/blocks/study_block.py v1/tests/test_teacher_interactions.py
git commit -m "feat: include teacher context in prompts and bounded soft-state updates"
```

### Task 5: Add teacher interaction APIs and simulation service storage

**Files:**
- Modify: `backend/services/simulation_service.py`
- Modify: `backend/routers/simulation.py`
- Modify: `frontend/src/api/client.js`
- Test: `v1/tests/test_teacher_interactions.py`

- [ ] **Step 1: Write the failing service/router tests**

```python
from fastapi.testclient import TestClient
from backend.main import app


def test_post_teacher_interaction_returns_event():
    client = TestClient(app)
    response = client.post("/simulation/teacher-interactions", json={
        "scope": "individual",
        "teacher_role": "班主任",
        "target_agent_ids": ["agent_001"],
        "message": "先别慌，按计划来。",
    })
    assert response.status_code == 200
    assert response.json()["event"]["source"] == "user_teacher"


def test_get_teacher_interactions_returns_latest_events():
    client = TestClient(app)
    response = client.get("/simulation/teacher-interactions")
    assert response.status_code == 200
    assert "events" in response.json()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest v1/tests/test_teacher_interactions.py -k "teacher_interaction_returns or latest_events" -v`
Expected: FAIL with 404 or missing methods.

- [ ] **Step 3: Add service state, methods, and router endpoints**

```python
self.teacher_interactions: dict[str, list[dict[str, Any]]] = {"A": [], "B": []}

def list_teacher_interactions(self, timeline: str | None = None) -> list[dict[str, Any]]:
    key = str(timeline or self.sim_state.get("timeline", "A")).upper()
    return list(self.teacher_interactions.get(key, []))

def create_teacher_interaction(self, payload: dict[str, Any]) -> dict[str, Any]:
    key = str(self.sim_state.get("timeline", "A")).upper()
    event = build_teacher_interaction(
        day=int(self.sim_state.get("current_day", 0)),
        timeline=key,
        source="user_teacher",
        scope=payload["scope"],
        teacher_role=payload["teacher_role"],
        target_agent_ids=payload.get("target_agent_ids", []),
        message=payload["message"],
    )
    self.teacher_interactions[key].append(event)
    return event
```

```python
@router.get("/teacher-interactions")
async def get_teacher_interactions(timeline: Optional[str] = None):
    return {"events": simulation_service.list_teacher_interactions(timeline)}


@router.post("/teacher-interactions")
async def create_teacher_interaction(payload: dict):
    return {"event": simulation_service.create_teacher_interaction(payload)}
```

```javascript
  getTeacherInteractions: (params) => api.get('/simulation/teacher-interactions', { params }),
  createTeacherInteraction: (payload) => api.post('/simulation/teacher-interactions', payload),
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest v1/tests/test_teacher_interactions.py -k "teacher_interaction_returns or latest_events" -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/services/simulation_service.py backend/routers/simulation.py frontend/src/api/client.js v1/tests/test_teacher_interactions.py
git commit -m "feat: add teacher interaction submission and listing APIs"
```

### Task 6: Attach teacher events to students and support automatic LLM teacher events

**Files:**
- Modify: `v1/simulation/run.py`
- Modify: `backend/services/simulation_service.py`
- Test: `v1/tests/test_teacher_interactions.py`

- [ ] **Step 1: Write the failing automatic-teacher test**

```python
def test_teacher_event_attaches_to_targeted_student(service, fake_teacher_event):
    service.teacher_interactions["A"] = [fake_teacher_event]
    rows = service.list_agent_states()
    targeted = next(row for row in rows if row["id"] == "agent_001")
    assert targeted["recent_teacher_interactions"][0]["message"] == fake_teacher_event["message"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest v1/tests/test_teacher_interactions.py -k "attaches_to_targeted_student" -v`
Expected: FAIL because agent state does not expose recent teacher interactions.

- [ ] **Step 3: Add minimal attachment and auto-generation hooks**

```python
def _recent_teacher_events_for_agent(self, agent_id: str, timeline: str, limit: int = 5) -> list[dict[str, Any]]:
    events = []
    for event in reversed(self.teacher_interactions.get(timeline, [])):
        if event.get("scope") == "class" or agent_id in event.get("target_agent_ids", []):
            events.append(event)
        if len(events) >= limit:
            break
    return list(reversed(events))
```

```python
row["recent_teacher_interactions"] = self._recent_teacher_events_for_agent(agent.id, timeline)
for event in row["recent_teacher_interactions"]:
    if agent.id in event.get("target_agent_ids", []) or event.get("scope") == "class":
        agent.custom_data_pool.setdefault("recent_teacher_interactions", []).append(event)
```

```python
if day > 0 and avg_mood < 0.42:
    teacher_events.append(build_teacher_interaction(
        day=day,
        timeline=timeline,
        source="llm_teacher",
        scope="class",
        teacher_role="班主任",
        target_agent_ids=[a.id for a in agents],
        message="别急着自乱阵脚，先把今天的错题整理出来。",
        intent="安抚",
        tone="坚定",
    ))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest v1/tests/test_teacher_interactions.py -k "attaches_to_targeted_student" -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add v1/simulation/run.py backend/services/simulation_service.py v1/tests/test_teacher_interactions.py
git commit -m "feat: attach teacher events to students and add auto teacher hooks"
```

### Task 7: Build chart-safe frontend primitives and right-side run control drawer

**Files:**
- Create: `frontend/src/components/ChartErrorBoundary.jsx`
- Create: `frontend/src/components/RunControlDrawer.jsx`
- Modify: `frontend/src/components/TopNavBar.jsx`
- Modify: `frontend/src/pages/App.jsx`
- Test: manual build verification

- [ ] **Step 1: Write the minimal chart error boundary component**

```jsx
import { Component } from 'react'

export class ChartErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) {
      return <div className="panel">图表加载失败</div>
    }
    return this.props.children
  }
}
```

- [ ] **Step 2: Add the run-control drawer shell**

```jsx
export function RunControlDrawer({ open, onClose, status, settings, onSettingsChange, onSaveSettings, onStart, onPause, onResume, onStop, onRollback, onSnapshot, speed, onSpeedChange }) {
  return (
    <Drawer anchor="right" open={open} onClose={onClose}>
      <Box sx={{ width: 360, p: 2, display: 'flex', flexDirection: 'column', gap: 2 }}>
        <Typography variant="h6">运行控制台</Typography>
        <Paper sx={{ p: 2 }}>Timeline {status?.timeline || 'A'} · Day {status?.current_day || 0}</Paper>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
          <Button onClick={onStart}>启动</Button>
          <Button onClick={onPause}>暂停</Button>
          <Button onClick={onResume}>恢复</Button>
          <Button onClick={onStop}>停止</Button>
        </Box>
      </Box>
    </Drawer>
  )
}
```

- [ ] **Step 3: Replace inline controls with open-drawer flow**

```jsx
// TopNavBar
<Button variant="contained" size="small" onClick={onOpenDrawer}>打开控制台</Button>
```

```jsx
// App.jsx
const [controlDrawerOpen, setControlDrawerOpen] = useState(false)

<TopNavBar onOpenDrawer={() => setControlDrawerOpen(true)} ... />
<RunControlDrawer open={controlDrawerOpen} onClose={() => setControlDrawerOpen(false)} ... />
```

- [ ] **Step 4: Run build verification**

Run: `npm run build`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/ChartErrorBoundary.jsx frontend/src/components/RunControlDrawer.jsx frontend/src/components/TopNavBar.jsx frontend/src/pages/App.jsx
git commit -m "feat: move run controls into right-side drawer"
```

### Task 8: Add safe student-state and teacher-event frontend surfaces

**Files:**
- Create: `frontend/src/components/TeacherPanel.jsx`
- Create: `frontend/src/components/TeacherEventFeed.jsx`
- Create: `frontend/src/utils/studentState.js`
- Modify: `frontend/src/components/StudentCard.jsx`
- Modify: `frontend/src/components/StudentDrawer.jsx`
- Modify: `frontend/src/components/SubjectRadarChart.jsx`
- Modify: `frontend/src/pages/OverviewPage.jsx`
- Modify: `frontend/src/pages/ReplayPage.jsx`
- Test: `frontend npm run build`

- [ ] **Step 1: Add student-state display helpers**

```javascript
export function band(value) {
  if (value >= 0.75) return '高'
  if (value >= 0.45) return '中'
  return '低'
}

export function stressLabel(value) {
  return value || 'stabilizing'
}
```

- [ ] **Step 2: Make radar toggles safe and wrapped by error boundary**

```jsx
const safeLayers = [
  showBaseline && 'baseline',
  showCurrent && 'current',
  hasExam && showExam && 'exam',
].filter(Boolean)

const toggleLayer = (key) => {
  const nextCount = safeLayers.length - (safeLayers.includes(key) ? 1 : 0)
  if (nextCount <= 0) return
  // flip corresponding state
}
```

```jsx
<ChartErrorBoundary>
  <ResponsiveContainer>{/* RadarChart */}</ResponsiveContainer>
</ChartErrorBoundary>
```

- [ ] **Step 3: Add teacher panel and event feed**

```jsx
export function TeacherPanel({ events, onSubmit }) {
  const [scope, setScope] = useState('class')
  const [teacherRole, setTeacherRole] = useState('班主任')
  const [message, setMessage] = useState('')
  return (
    <Paper sx={{ p: 2 }}>
      <Typography variant="subtitle1">老师互动</Typography>
      <TextField value={message} onChange={(e) => setMessage(e.target.value)} multiline minRows={3} />
      <Button onClick={() => onSubmit({ scope, teacher_role: teacherRole, message })}>发送干预</Button>
    </Paper>
  )
}
```

- [ ] **Step 4: Add richer state sections to student card/drawer/replay**

```jsx
<Chip label={`动机 ${band(agent?.motivation || 0)}`} size="small" />
<Chip label={`信心 ${band(agent?.confidence || 0)}`} size="small" />
<Chip label={`策略 ${band(agent?.strategy_clarity || 0)}`} size="small" />
```

```jsx
{(agent?.recent_teacher_interactions || []).map((event) => (
  <Paper key={event.id} sx={{ p: 1.5, mb: 1 }}>
    <Typography variant="caption">{event.teacher_role} · {event.scope}</Typography>
    <Typography variant="body2">{event.message}</Typography>
    <Typography variant="caption">{event.state_effect_summary || '等待学生解释'}</Typography>
  </Paper>
))}
```

- [ ] **Step 5: Run build verification**

Run: `npm run build`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/TeacherPanel.jsx frontend/src/components/TeacherEventFeed.jsx frontend/src/utils/studentState.js frontend/src/components/StudentCard.jsx frontend/src/components/StudentDrawer.jsx frontend/src/components/SubjectRadarChart.jsx frontend/src/pages/OverviewPage.jsx frontend/src/pages/ReplayPage.jsx
git commit -m "feat: show student soft state and teacher interactions in frontend"
```

### Task 9: Full verification

**Files:**
- Verify only

- [ ] **Step 1: Run backend teacher tests**

Run: `pytest v1/tests/test_teacher_interactions.py -v`
Expected: PASS

- [ ] **Step 2: Run existing web UI state regression test**

Run: `pytest v1/tests/test_webui_simulation_state.py -v`
Expected: PASS

- [ ] **Step 3: Run frontend build**

Run: `npm run build`
Expected: PASS

- [ ] **Step 4: Manual smoke checklist**

Run the app and verify:

- open `打开控制台` and confirm run controls are in the right drawer
- submit a user teacher message for class / group / individual scopes
- inspect one student and confirm soft-state fields are visible
- toggle radar layers repeatedly and confirm the page never whitescreens
- confirm score values render as integers or `.5`
- confirm teacher interaction appears in overview and student detail

- [ ] **Step 5: Commit**

```bash
git add .
git commit -m "feat: integrate safe frontend controls with teacher interaction system"
```

---

## Self-Review

### Spec coverage

- Frontend safety and right-side drawer: covered by Tasks 7-9
- Score normalization and tiering: covered by Tasks 3, 7, and 8 (plus existing shared helpers already in tree)
- Student soft-state expansion: covered by Tasks 1, 3, 4
- Teacher event flow and mixed teacher mode: covered by Tasks 2, 5, 6, 8
- Prompt redesign and indirect influence boundaries: covered by Task 4 and Task 6

### Placeholder scan

No `TODO` / `TBD` placeholders remain. Each task includes concrete file paths, code snippets, commands, and expected verification results.

### Type consistency

Plan uses a consistent naming set:

- `TeacherInteraction`
- `recent_teacher_interactions`
- `motivation`, `confidence`, `teacher_trust`, `strategy_clarity`, `fatigue`, `discipline_risk`, `support_need`
- `create_teacher_interaction`, `list_teacher_interactions`

---

Plan complete and saved to `docs/superpowers/plans/2026-04-26-integrated-frontend-teacher-design.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
