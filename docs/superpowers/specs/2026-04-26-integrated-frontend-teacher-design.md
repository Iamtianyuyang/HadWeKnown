# Integrated Frontend, Teacher Interaction, and Student State Design

## Goal

Unify the current frontend-stability redesign and the new teacher-interaction / student-state system into one coherent product direction.

This design has three simultaneous goals:

1. Make the redesigned frontend safer and easier to operate.
2. Enrich the simulation with more interpretable student state.
3. Add a teacher interaction system that can influence students indirectly without directly commanding numeric outcomes.

## Product Direction

The product should feel like an interpretable learning simulation rather than a raw numeric sandbox.

The interface should make it easy to:

- run and configure simulations safely
- inspect students in depth without crashing the page
- understand why a student changed
- see how teacher interventions affected students
- trace the chain from interaction -> state -> decision -> behavior -> later academic effect

## Scope

This spec combines two previously separate directions into one implementation target:

### Frontend interaction and safety

- move run controls into a right-side drawer
- harden student-detail and replay-detail charts against runtime crashes
- enforce score formatting consistency
- fix total-score tier calculation
- expand student-detail and replay-detail visualization controls safely

### Simulation and teacher system

- add richer student soft-state fields
- redesign the student prompt to include those states and teacher context
- add mixed teacher mode (user teacher + LLM teacher)
- record teacher interactions as structured events
- display teacher effects in the frontend

This spec does not attempt a full autonomous teacher life simulation, a new page architecture, or backend refactoring unrelated to these goals.

## Current Problems

### 1. Top bar overload

The current top navigation mixes navigation, run state, parameter entry, speed controls, and action buttons into one horizontal strip. This hurts readability, hierarchy, and future mobile behavior.

### 2. Whole-page white screen from local chart interaction

Toggling radar layers can crash Recharts (`getTicksOfAxis(...) is null`). Because chart failures are not locally contained, the entire page can blank.

### 3. Unsafe visualization toggles

Current toggles can drive charts into invalid or underspecified states. The UI should prefer safe interactions over unrestricted but fragile behavior.

### 4. Inconsistent score semantics

Scores currently leak arbitrary decimal precision into some parts of the UI. The product requirement is stricter: score-like values must render as integers or `.5` only.

### 5. Wrong total-score tier mapping

Total scores are being interpreted like 100-point percentages, making many students appear as `S`. Tiering must be based on the 750-point exam scale.

### 6. Student modeling is too thin

Students currently expose only a narrow slice of internal state. This makes teacher effects hard to simulate and hard to explain in the UI.

### 7. Teacher influence is missing as a first-class mechanic

There is no unified system for a teacher, whether user-played or LLM-played, to influence students through realistic soft pathways.

## Core Rules

### Rule 1: Safety first

Interactive chart controls must never push the component tree into a state that can crash rendering.

### Rule 2: Scores use one semantic pipeline

All score-like values shown in text, charts, labels, and tooltips must pass through the same normalization path.

### Rule 3: Teacher interaction is soft influence only

Teacher utterances may influence cognition, mood, confidence, trust, strategy, and later behavior, but must never directly command score or direct numeric state mutation.

### Rule 4: Local failures stay local

One chart or panel may fail, but the page shell must remain usable.

## 1. Frontend Interaction Model

## Top Navigation

The top navigation remains the global shell and includes only:

- Brand / product identity
- Page switcher (`概览`, `时间线`, `回放`)
- Mode toggle (`简化`, `专业`)
- Run status pill
- WebSocket status pill
- Primary action button: `打开控制台`

The top bar must not contain inline runtime parameter editing controls.

## Right-side Run Control Drawer

Clicking `打开控制台` opens a persistent right-side drawer.

### Drawer sections

#### A. Status Overview

- current timeline
- current run state
- current day / progress
- WebSocket connection state

#### B. Quick Actions

- Start
- Pause
- Resume
- Stop
- Rollback
- Snapshot
- Speed selector

#### C. Runtime Parameters

- `start_day`
- `end_day`
- `rewind_day`
- `request_interval_seconds`
- `rng_seed`

### Drawer actions

- `保存参数`
- `保存并启动`

### Safety rules

- action enable/disable follows run state strictly
- invalid parameter combinations should be blocked before submission when possible
- saving parameters must not start a run unless `保存并启动` is explicitly chosen

## 2. Student Detail and Replay Visualization Model

Student detail and replay detail should follow the same interaction model where practical.

### Visualization families

- score trend
- mood trend
- anxiety trend
- subject radar

### Safe toggle rule

At least one chart family must remain active.

If the user tries to disable the final active chart family, the UI blocks the action gracefully and shows a light inline hint.

## Radar Chart Layer Model

The radar chart supports up to three layers:

- `原始成绩`
- `当前成绩`
- `高考成绩`

### Radar rules

- `原始成绩` is the baseline reference
- `高考成绩` appears only when future-memory/future-exam subject data exists
- any valid combination may be compared
- at least one radar layer must remain active

### Crash prevention

The radar component must never receive an empty effective layer set. Toggle state is validated before chart props are created.

## Error containment

High-risk chart surfaces require local error boundaries.

### Placement

- around radar-chart panels in student detail
- around other vulnerable Recharts panels in student detail and replay detail

### Fallback

If a chart fails, only that chart area becomes a fallback card such as `图表加载失败`. The rest of the page remains functional.

## 3. Score Normalization and Tiering

## Score normalization

All score-like values must normalize through shared helpers before display or charting.

### Hard rule

Displayed score values may only be:

- integers
- values ending in `.5`

### Applies to

- total score
- subject scores
- score deltas
- radar-chart values
- trend-chart values
- tooltips
- replay-detail score values
- student cards / drawers / comparison surfaces

## Tier calculation

Tier labels are derived from the 750-point total-score scale.

### Mapping

- `S`: >= 85% (>= 638)
- `A`: >= 70% (>= 525)
- `B`: >= 60% (>= 450)
- `C`: >= 50% (>= 375)
- `D`: >= 35% (>= 263)
- `F`: < 35%

This mapping must be used consistently everywhere tier badges appear.

## 4. Student State Model Expansion

In addition to current hard/runtime fields, students gain richer soft-state fields.

### New soft states

- `motivation`
- `confidence`
- `stress_response`
- `teacher_trust`
- `strategy_clarity`
- `fatigue`
- `discipline_risk`
- `support_need`

### Representation guidance

- internal representation: normalized numeric values where simulation logic needs them
- frontend representation: human-friendly labels and bands where appropriate

These fields should be visible in the frontend and meaningful to later student decisions.

## 5. Teacher Interaction System

Teacher interaction is modeled as a structured event flow, not as direct data editing.

## Core chain

`teacher utterance -> teacher interaction event -> student interpretation -> soft-state change -> later decision change -> later behavior change -> indirect academic effect`

## Mixed teacher mode

The system supports both:

- `user_teacher`
- `llm_teacher`

Both modes feed the same downstream pipeline.

## Supported scopes

- `class`
- `group`
- `individual`

## Teacher interaction event fields

- `id`
- `day`
- `timeline`
- `source`
- `scope`
- `target_agent_ids`
- `teacher_role`
- `message`
- `intent`
- `tone`
- `student_interpretation`
- `state_effect_summary`
- `visibility`

## Influence boundaries

Teacher interaction may affect:

- mood-related interpretation
- confidence
- motivation
- strategy clarity
- support seeking
- discipline / focus tendency
- next-day decision framing

Teacher interaction may indirectly influence later score trajectory through changed behavior.

Teacher interaction may not directly set:

- total score
- subject score
- mood value by command
- anxiety value by command

Any numeric shift must come through bounded update logic, not direct imperative teacher control.

## 6. Student Prompt Redesign

The student decision prompt should be expanded to include:

### A. Identity and baseline

- name
- archetype
- academic standing
- strengths / weak points

### B. Current hard state

- total score
- subject scores
- mood
- anxiety
- sleep
- study hours

### C. Current soft state

- motivation
- confidence
- stress response
- teacher trust
- strategy clarity
- fatigue
- discipline risk
- support need

### D. Recent context

- important recent events
- recent failures / successes
- future memory if present

### E. Teacher interaction context

- recent relevant teacher interaction(s)
- what was said
- who said it
- public vs private context
- likely student interpretation

### F. Constraints

The prompt must make clear:

- teacher words do not directly determine outcomes
- the student may accept, resist, misread, overreact to, or selectively absorb the message
- decisions must remain consistent with personality and current state

## Desired output shape

At minimum, the generation step should produce:

- `decision`
- `teacher_effect_interpretation`
- optional `state_shift_reasoning`

## 7. State Update Logic

Teacher interactions should actively participate in student state evolution.

When a relevant teacher interaction exists, the update step should:

1. interpret the message through the student archetype and current state
2. derive bounded directional effects on soft-state variables
3. apply those bounded soft-state changes
4. let later decision and behavior logic consume the updated state

The same teacher message may help one student and destabilize another. That variability is intentional.

## 8. Frontend Display

## Student card

Student cards should add a compact state strip.

Recommended default states:

- motivation
- confidence
- strategy clarity

Simplified mode should show only the most critical 1-2 cues.

## Student detail drawer

The drawer should add a dedicated `学生状态` section containing:

- motivation
- confidence
- stress response
- teacher trust
- strategy clarity
- fatigue
- discipline risk
- support need

The drawer should also show:

- recent teacher interactions
- how the student interpreted them
- what state shifts followed

## Teacher panel

The frontend should add a teacher interaction panel, integrated with the same right-side control philosophy.

This panel supports:

- mode switch: `LLM 老师` / `用户老师`
- scope selection: `全班` / `小组` / `单个学生`
- teacher role selection
- target student selection
- text input for teacher message
- submit action to create a teacher interaction event

After submission, the UI should display:

- the message
- targets
- inferred intent/tone
- resulting interpretation summary when available

## Overview event card

The overview page should include a teacher-interaction event surface showing:

- who spoke
- to whom
- what kind of intervention happened
- which students were most affected

## Replay detail

Replay should surface historical teacher interactions alongside student state and later decision changes.

## 9. Acceptance Criteria

### Stability

- toggling `原始成绩 / 当前成绩 / 高考成绩` never causes a full-page crash
- a single chart failure cannot blank the whole page

### Interaction

- the top bar no longer contains inline parameter editing controls
- the right-side control drawer supports state viewing, parameter editing, saving, and run actions
- primary run actions are easy to access without hunting through dense controls

### Score semantics

- all score values display as integers or `.5` only
- tier badges no longer default to all `S` and correctly reflect the 750-point scale

### Student detail and replay

- student detail and replay detail support score, mood, anxiety, and radar visualizations
- visualization toggles cannot enter invalid all-off states
- `高考成绩` can be displayed when future-score data exists

### Teacher system

- student prompts include richer soft state and recent teacher interactions
- teacher messages influence later behavior through interpretation, not direct numeric command
- different students can respond differently to the same teacher message
- user teacher supports class, group, and individual scope
- teacher interactions are stored as structured events

### Frontend explainability

- student cards and drawers display richer student state
- frontend shows recent teacher interactions and effect summaries
- replay can surface historical teacher interaction context

## Non-goals

- no full long-horizon teacher autonomy model in this iteration
- no multi-teacher politics or scheduling simulation
- no direct manual editing of student numeric state from the UI
- no large visual-theme rewrite unrelated to these interaction and modeling goals
