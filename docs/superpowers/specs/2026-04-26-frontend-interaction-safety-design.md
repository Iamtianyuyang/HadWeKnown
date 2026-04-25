# Frontend Interaction Safety and Control Drawer Design

## Goal

Continue optimizing the redesigned frontend with a focus on interaction flow and stability. This round prioritizes moving run controls into a right-side drawer, hardening student-detail visualizations against runtime crashes, and making all score-related displays consistent.

## Scope

This spec covers five concrete areas:

1. Move run control from the crowded top bar into a right-side control drawer.
2. Prevent radar-chart and visualization toggle interactions from crashing the entire page.
3. Enforce score formatting so all displayed score values are integers or `.5` only.
4. Fix tier calculation so total-score tiers are derived from the 750-point exam scale instead of a 100-point scale.
5. Expand student-detail and replay-detail visualization options while keeping interaction safe.

This spec does not redesign backend APIs, the global page structure, or the replay architecture beyond what is needed to support the new interaction model.

## Current Problems

### 1. Top bar overload

The current top navigation mixes page tabs, mode toggle, run status, parameter editors, speed controls, and run actions in one horizontal strip. This makes high-frequency actions harder to scan, crowds desktop space, and leaves no clean mobile adaptation path.

### 2. Whole-page crash from local chart interaction

Toggling radar-chart layers can throw a Recharts runtime error (`getTicksOfAxis(...) is null`). Because the tree lacks a local error boundary around vulnerable chart components, a single chart failure currently crashes the full page, including navigation.

### 3. Unsafe visualization toggles

Current chart toggles allow the UI to enter invalid or underspecified states. The UI should prefer safe interactions over total freedom.

### 4. Inconsistent score semantics

The product requires all score-like values to display only as integers or `.5`. At the moment, score values can still enter components as arbitrary decimals, especially in per-subject detail and trend views.

### 5. Wrong student tier mapping

Tier labels are currently computed as if total score were on a 100-point scale, which makes most students look like `S`. Tiers must instead be based on the 750-point total exam score.

## Design Principles

### Safety first

Interactive chart controls must never be allowed to push the component tree into a state that can crash rendering. If the user attempts to disable the final active option in a toggle group, the action should be blocked gracefully.

### Content-first layout

The top navigation should prioritize identity, navigation, mode, and status. Editing and operational controls should move into a dedicated surface with more vertical room and clearer grouping.

### One formatting source of truth

All score-derived values should pass through a shared formatting and normalization path before they are shown in text, charts, tooltips, or labels.

### Local failures stay local

Any one visualization may fail, but the page must remain usable. Chart-level or panel-level failures should degrade to inline fallback cards instead of crashing the full application shell.

## Proposed Interaction Model

## 1. Top Navigation

The top navigation remains the global app shell and includes only:

- Brand / product identity
- Page switcher (`概览`, `时间线`, `回放`)
- Mode toggle (`简化`, `专业`)
- Run status pill
- WebSocket status pill
- A primary action button: `打开控制台`

The current inline parameter editors and dense action row are removed from the top bar.

### Why

This restores hierarchy. Navigation stays navigational. Operational complexity moves into a dedicated control surface.

## 2. Right-side Run Control Drawer

Opening `打开控制台` reveals a persistent right-side drawer. This drawer becomes the operational control center.

### Sections

#### A. Status Overview

Shows:

- Current timeline
- Current run state (`未启动`, `运行中`, `已暂停`, `A 完成`, `A/B 完成`, `异常`)
- Current day / progress summary
- WebSocket connection status

#### B. Quick Actions

Always visible near the top of the drawer:

- Start
- Pause
- Resume
- Stop
- Rollback
- Snapshot
- Speed selector

These stay grouped together because they are the highest-frequency controls.

#### C. Runtime Parameters

Editable form fields:

- `start_day`
- `end_day`
- `rewind_day`
- `request_interval_seconds`
- `rng_seed`

The drawer provides two clear actions:

- `保存参数`
- `保存并启动`

### Safety rules

- Actions enable/disable strictly based on run state.
- Invalid parameter combinations should be blocked in UI before submission when possible.
- Saving parameters must not implicitly start a run unless the user explicitly chooses `保存并启动`.

## 3. Student Detail Visualization Panel

Student detail keeps the existing identity and summary metrics, but the visualization area becomes a structured panel with safe toggles.

### Visualization families

The student-detail view supports these chart types:

- Score trend
- Mood trend
- Anxiety trend
- Subject radar

These are presented as explicit toggle chips or pill buttons.

### Safety constraint

At least one chart type must remain active.

If the user tries to turn off the final active chart, the UI blocks the action and shows a light inline hint rather than allowing the invalid state.

## 4. Radar Chart Layer Model

The radar chart supports up to three layers:

- `原始成绩`
- `当前成绩`
- `高考成绩` (only when memory-derived or future-exam subject data exists)

### Rules

- `原始成绩` is the baseline reference.
- `高考成绩` appears only when corresponding data exists.
- The user may compare any valid combination of layers.
- At least one radar layer must remain active.

### Data behavior

- If no future-exam/future-memory subject score data exists, the `高考成绩` layer toggle is hidden entirely.
- If a chart family exists but its data source is unavailable, render an inline placeholder card such as `暂无高考成绩数据`.

### Crash prevention

The chart component must never receive an empty effective layer set. Toggle state is filtered through a validation step before props are passed to Recharts.

## 5. Local Error Containment

An error boundary is required around vulnerable chart surfaces.

### Placement

- Around radar-chart panels in student detail
- Around other high-risk Recharts panels where one bad dataset could throw

### Fallback

If a chart crashes, replace only that chart area with a fallback panel:

- `图表加载失败`
- Optional retry affordance if practical

The rest of the page, including top navigation and surrounding cards, must remain interactive.

## 6. Score Normalization Rules

All score-like values must normalize through shared helpers before display or charting.

### Hard rule

Displayed score values may only be:

- integers
- values ending in `.5`

### Applies to

- Total score
- Subject scores
- Score deltas
- Radar-chart values
- Trend chart values
- Tooltips
- Replay detail score values
- Student cards / drawer / comparison surfaces

### Implementation policy

There must be one shared formatting/rounding path for score semantics. Components should not each invent their own rounding rules.

## 7. Tier Calculation

Tier labels are recalculated from the 750-point total-score scale.

### Mapping

- `S`: >= 85%
- `A`: >= 70%
- `B`: >= 60%
- `C`: >= 50%
- `D`: >= 35%
- `F`: below 35%

Assuming a max total score of 750, this corresponds to:

- `S`: >= 638
- `A`: >= 525
- `B`: >= 450
- `C`: >= 375
- `D`: >= 263
- `F`: < 263

This logic must be used consistently across:

- Student cards
- Student drawer
- Comparison surfaces
- Any future tier badge consumer

## 8. Replay Detail Consistency

The replay page should reuse the same visualization interaction model as the live student-detail drawer where practical.

This means replay detail should also support:

- Score trend
- Mood trend
- Anxiety trend
- Safe score formatting

The replay page does not need to mirror every layout detail exactly, but its available metrics and toggles should follow the same mental model.

## Bug Fixes Included in This Design

This design explicitly includes the following bug fixes:

1. Toggling radar layers causes whole-page white screen.
2. Recharts receives invalid state and crashes due to unsafe layer toggles.
3. Score displays include arbitrary decimal precision instead of integer/`.5` only.
4. Tier labels are wrong because total scores are interpreted as 100-point percentages.
5. Top-level control UX is too crowded and hard to operate.

## Non-goals

- No backend model redesign for this iteration
- No major visual-theme rewrite
- No expansion of runtime parameters beyond the current supported set
- No new page added to the navigation

## Acceptance Criteria

### Stability

- Toggling `原始成绩 / 当前成绩 / 高考成绩` never causes a full-page crash.
- A single chart failure cannot blank the entire page.

### Interaction

- Top bar no longer contains inline parameter editing controls.
- Right-side control drawer supports status viewing, parameter editing, saving, and run actions.
- Users can access all primary run actions without hunting through dense UI.

### Data presentation

- All score values display as integers or `.5` only.
- Tier badges are no longer all `S` and reflect the 750-point scale.

### Student detail

- Student detail supports score, mood, anxiety, and radar visualizations.
- Users may toggle visualizations, but never into an invalid all-off state.
- If future-exam/future-memory subject data exists, `高考成绩` can be shown as an optional radar layer.

### Replay detail

- Replay detail offers the same core score/mood/anxiety visualization options and score formatting rules.
