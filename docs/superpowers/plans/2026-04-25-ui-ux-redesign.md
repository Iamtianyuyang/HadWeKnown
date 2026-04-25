# UI/UX Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign the entire HadWeKnown frontend with Claude web aesthetics, restructure pages, add chart types, optimize backend APIs, and support simplified/professional mode toggle.

**Architecture:** Card canvas layout with Claude-inspired warm minimalism. 3 pages (Overview, Timeline, Replay) + global floating replay bar. Top navigation replaces sidebar. Backend adds 4 new endpoints and optimizes 3 existing ones.

**Tech Stack:** React 18, MUI 9, Recharts 2, Vite 5, FastAPI, Pydantic, WebSocket

**Spec:** `docs/superpowers/specs/2026-04-25-ui-ux-redesign-design.md`

---

## File Structure

### Frontend New Files

| File | Responsibility |
|---|---|
| `src/utils/format.js` | Number formatting (score rounding to 0.5, tier labels, mood colors) |
| `src/hooks/useMode.js` | React context for simplified/professional mode toggle |
| `src/hooks/useReplayCache.js` | Frontend day data cache for floating replay bar |
| `src/components/TopNavBar.jsx` | Brand, tab pills, mode toggle, run control dropdown |
| `src/components/HeroCard.jsx` | Today snapshot: date, metrics grid, event tags |
| `src/components/StudentGallery.jsx` | Student card grid with filter pills |
| `src/components/StudentCard.jsx` | Avatar circle, score, mood bar, tier badge |
| `src/components/ChartsGroup.jsx` | Trend + tier bar + radar charts layout |
| `src/components/AnomalyEvents.jsx` | Horizontal scrolling anomaly cards |
| `src/components/ParadoxQuickView.jsx` | Mini paradox case cards |
| `src/components/HeatmapChart.jsx` | SVG-based heatmap grid |
| `src/components/SankeyFlow.jsx` | Custom SVG tier flow visualization |
| `src/components/FloatingReplayBar.jsx` | Global bottom replay bar with slider |
| `src/components/StudentDrawer.jsx` | Right/bottom drawer for student detail |
| `src/components/CompareOverview.jsx` | A/B stat cards + Sankey flow |
| `src/components/CompareRanking.jsx` | Ranking table with mood heatmap |
| `src/components/CompareIndividual.jsx` | Individual A/B comparison |
| `src/pages/OverviewPage.jsx` | Overview: hero, gallery, charts, anomalies, paradox |
| `src/pages/TimelinePage.jsx` | Timeline: overview, ranking, individual |
| `src/pages/ReplayPage.jsx` | Replay: session list, day viewer |

### Frontend Rewrite

| File | New version of |
|---|---|
| `src/theme.js` | Complete rewrite - Claude palette, warm minimalism |
| `src/pages/App.jsx` | Top nav, tab routing, mode toggle, replay bar |

### Frontend Files to Remove (after migration)

| File | Replaced by |
|---|---|
| `src/pages/SimulationDashboard.jsx` | OverviewPage |
| `src/pages/CompareView.jsx` | TimelinePage |
| `src/pages/ParadoxView.jsx` | OverviewPage + TimelinePage |
| `src/components/ReplayPanel.jsx` | ReplayPage + FloatingReplayBar |
| `src/components/AgentCard.jsx` | StudentCard |
| `src/components/DashboardCharts.jsx` | ChartsGroup |
| `src/components/MoodBar.jsx` | Inline in StudentCard |
| `src/components/StudentDetailPanel.jsx` | StudentDrawer |
| `src/components/CompareChart.jsx` | CompareIndividual |

### Frontend Files to Modify

| File | Changes |
|---|---|
| `src/main.jsx` | Add ModeProvider wrapper |
| `src/api/client.js` | Add API helpers for new endpoints |
| `src/hooks/useSimulationWS.js` | Add day cache, extract day_summary/events |
| `src/hooks/useReplay.js` | Refactor for ReplayPage (not dialog) |
| `src/components/SubjectRadarChart.jsx` | Update colors to new palette |
| `src/components/ScoreTimeline.jsx` | Update colors, add rewind day marker |

### Backend Files to Modify

| File | Changes |
|---|---|
| `backend/models/schemas.py` | Add DaySummary model |
| `backend/services/simulation_service.py` | Day summary calc, events index, field filtering |
| `backend/routers/simulation.py` | 3 new endpoints: day-summary, heatmap-data, events |
| `backend/routers/results.py` | 1 new endpoint: compare/sankey |
| `backend/routers/agents.py` | fields, metrics, limit query params |
| `backend/services/analysis_service.py` | get_sankey_data method |

---

## Phases Overview

| Phase | Tasks | Description |
|---|---|---|
| **Phase 1: Backend** | Tasks 1-5 | New endpoints + optimize existing |
| **Phase 2: Foundation** | Tasks 6-9 | Theme, utilities, mode context, WS cache |
| **Phase 3: App Shell** | Tasks 10-11 | Top nav, App.jsx rewrite, routing |
| **Phase 4: Overview Page** | Tasks 12-17 | Hero, gallery, student card, charts, anomalies, paradox |
| **Phase 5: Timeline Page** | Tasks 18-22 | Compare overview, ranking, heatmap, individual, sankey |
| **Phase 6: Replay** | Tasks 23-25 | Replay page, floating replay bar, replay cache |
| **Phase 7: Student Detail** | Task 26 | Student drawer (desktop right / mobile bottom) |
| **Phase 8: Migration** | Task 27 | Remove old files, final wiring, cleanup |

---

## Phase 1: Backend API Optimizations

### Task 1: Add DaySummary model and /simulation/day-summary endpoint

**Files:**
- Modify: `backend/models/schemas.py`
- Modify: `backend/services/simulation_service.py`
- Modify: `backend/routers/simulation.py`

- [ ] Add `DaySummary` Pydantic model to schemas.py with fields: day, timeline, avg_score, avg_mood, avg_anxiety, avg_sleep_hours, avg_study_hours, score_spread, min_score, max_score, anomaly_count, events
- [ ] Add `compute_day_summary(self, agents_data: list[dict]) -> dict` to SimulationService - aggregates agent data, rounds scores to nearest 0.5, rounds mood to 2dp, hours to 1dp
- [ ] In `_run_timeline`, after building DayUpdate dict, attach `day_summary` via `compute_day_summary`
- [ ] Add `GET /simulation/day-summary` endpoint that calls compute_day_summary on latest agents
- [ ] Test: `curl http://localhost:8000/simulation/day-summary`
- [ ] Commit: `feat: add DaySummary model and /simulation/day-summary endpoint`

### Task 2: Add events index and /simulation/events endpoint

**Files:**
- Modify: `backend/services/simulation_service.py`
- Modify: `backend/routers/simulation.py`

- [ ] Add `self.day_events_index: dict[str, list[dict]] = {"A": [], "B": []}` to SimulationService.__init__
- [ ] In `_run_timeline`, after day completes, append event to day_events_index[timeline] if event exists
- [ ] Reset day_events_index in reset() method
- [ ] Add `GET /simulation/events` endpoint returning `{"events": simulation_service.day_events_index}`
- [ ] Test: `curl http://localhost:8000/simulation/events`
- [ ] Commit: `feat: add day events index and /simulation/events endpoint`

### Task 3: Add /simulation/heatmap-data endpoint

**Files:**
- Modify: `backend/routers/simulation.py`

- [ ] Add `GET /simulation/heatmap-data` with query params: metric, timeline, start_day, end_day
- [ ] Query simulation_service.results_store[timeline], extract metric values per agent per day
- [ ] Return `{"metric", "timeline", "agents": [{"id", "name", "values": [...]}]}`
- [ ] Test: `curl "http://localhost:8000/simulation/heatmap-data?metric=mood&timeline=A"`
- [ ] Commit: `feat: add /simulation/heatmap-data endpoint`

### Task 4: Add /results/compare/sankey endpoint

**Files:**
- Modify: `backend/services/analysis_service.py`
- Modify: `backend/routers/results.py`

- [ ] Add `get_sankey_data(self) -> dict` to AnalysisService - calls generate_comparison(), formats into flows + tier_counts
- [ ] Add `GET /results/compare/sankey` endpoint
- [ ] Test: `curl http://localhost:8000/results/compare/sankey`
- [ ] Commit: `feat: add /results/compare/sankey endpoint`

### Task 5: Optimize agents endpoints with field selection

**Files:**
- Modify: `backend/routers/agents.py`

- [ ] Add `fields: Optional[str] = None` query param to GET /agents/ - filter returned dict keys
- [ ] Add `metrics: Optional[str] = None` and `limit: Optional[int] = None` to GET /agents/{id}/history
- [ ] Test: `curl "http://localhost:8000/agents/?fields=id,name,score"`
- [ ] Commit: `feat: add fields/metrics/limit query params to agents endpoints`

---

## Phase 2: Frontend Foundation

### Task 6: Create utility functions

**Files:**
- Create: `frontend/src/utils/format.js`

- [ ] Create `roundToHalf(n)` - Math.round(n * 2) / 2
- [ ] Create `formatScore(n)` - round to 0.5, display as integer or X.5
- [ ] Create `formatMood(n)` - 2 decimal places
- [ ] Create `formatHours(n)` - 1 decimal place
- [ ] Create `formatDelta(n)` - with +/- sign, score format
- [ ] Create `getTierLabel(score)` - S/A/B/C/D/F mapping
- [ ] Create `getTierColor(tier)` - Claude palette tier colors
- [ ] Create `getMoodColor(mood)` - red/amber/green thresholds
- [ ] Commit: `feat: add format utility functions`

### Task 7: Rewrite theme.js with Claude palette

**Files:**
- Modify: `frontend/src/theme.js`

- [ ] Replace palette: primary text #1A1A1A, background #FAFAF8, card #FFFFFF, border #E8E5E0, accent #D97757, positive #5B8A72, warning #C9554D, neutral #D4D0C8, info #6B7FD3, muted #F0EFEC
- [ ] Update shadows to warm tones (rgba(26,26,26,...))
- [ ] Update component overrides: MuiCard, MuiPaper, MuiChip, MuiAppBar, MuiButton
- [ ] Remove: glassmorphism blur, teal gradients, radial-gradient body background
- [ ] Add: subtle warm body background, card hover micro-animation
- [ ] Keep: same fontFamily, shape.borderRadius 16
- [ ] Commit: `feat: rewrite theme.js with Claude-inspired warm palette`

### Task 8: Create mode context (useMode.js)

**Files:**
- Create: `frontend/src/hooks/useMode.js`
- Modify: `frontend/src/main.jsx`

- [ ] Create ModeContext with mode state ("simplified" | "professional")
- [ ] Create ModeProvider component wrapping children
- [ ] Create useMode() hook returning { mode, toggleMode, isProfessional }
- [ ] Update main.jsx to wrap with ModeProvider
- [ ] Commit: `feat: add ModeProvider context for simplified/professional toggle`

### Task 9: Enhance useSimulationWS with day cache

**Files:**
- Modify: `frontend/src/hooks/useSimulationWS.js`
- Create: `frontend/src/hooks/useReplayCache.js`

- [ ] Add dayCache ref (Map) to useSimulationWS - stores each completed day data
- [ ] Expose dayCache and currentDay from the hook
- [ ] Create useReplayCache hook: manages reviewDay state, provides currentData/isLive/availableDays
- [ ] For uncached days, fallback to API replay endpoint
- [ ] Commit: `feat: add day cache to useSimulationWS and create useReplayCache hook`

---

## Phase 3: App Shell

### Task 10: Create TopNavBar component

**Files:**
- Create: `frontend/src/components/TopNavBar.jsx`

- [ ] MUI AppBar: brand (left), tab pills (center), mode toggle + run dropdown (right)
- [ ] Tab pills: active has #1A1A1A bg + white text
- [ ] Mode toggle: simplified/professional Switch
- [ ] Run control: Button opens Popover with action buttons (enabled/disabled by status)
- [ ] Speed selector inside run dropdown
- [ ] Mobile: brand + hamburger, tabs scroll horizontally
- [ ] Commit: `feat: add TopNavBar component`

### Task 11: Rewrite App.jsx with top nav + new routing

**Files:**
- Modify: `frontend/src/pages/App.jsx`

- [ ] Remove: Drawer, BottomNavigation, sidebar logic, showReplay state
- [ ] Replace with: TopNavBar + main content area
- [ ] Tab state: overview | timeline | replay
- [ ] Lazy load: OverviewPage, TimelinePage, ReplayPage
- [ ] Keep: all simulation action handlers, status polling, compare data polling
- [ ] Add: FloatingReplayBar (visibility by simulation status)
- [ ] Add: mode from useMode(), dayCache and useReplayCache integration
- [ ] Commit: `feat: rewrite App.jsx with top navigation and new page routing`

---

## Phase 4: Overview Page

### Task 12: Create HeroCard component

**Files:**
- Create: `frontend/src/components/HeroCard.jsx`

- [ ] Timeline label + date (large) + weekday + event context
- [ ] Event tag pills (exam=amber, running=green)
- [ ] 4-column metrics grid (students, avg score+delta, avg mood, anomalies)
- [ ] Score delta: green/red coloring
- [ ] Professional mode: + progress bar, + full event list
- [ ] Data from dayData.day_summary or computed from agents
- [ ] Commit: `feat: add HeroCard component`

### Task 13: Create StudentCard and StudentGallery

**Files:**
- Create: `frontend/src/components/StudentCard.jsx`
- Create: `frontend/src/components/StudentGallery.jsx`

- [ ] StudentCard: avatar circle + name + archetype + tier badge + score + delta + mood bar
- [ ] Anomaly: red left border, red mood bar, note text
- [ ] Hover: translateY(-2px), Selected: accent border
- [ ] Professional: + sparkline + weak subject tags; Simplified: avatar + score + mood only
- [ ] StudentGallery: header + filter pills (all/improved/declined/anomaly) + responsive grid
- [ ] Commit: `feat: add StudentCard and StudentGallery components`

### Task 14: Create ChartsGroup component

**Files:**
- Modify: `frontend/src/components/SubjectRadarChart.jsx`
- Create: `frontend/src/components/ChartsGroup.jsx`

- [ ] Update SubjectRadarChart colors to Claude palette
- [ ] ChartsGroup: 2/3 left (trend AreaChart + tier BarChart) + 1/3 right (radar)
- [ ] Trend: Recharts AreaChart, avg score, green fill, current day marker
- [ ] Tier: Recharts BarChart, 6 bars with tier colors
- [ ] Professional: + radar; Simplified: hide radar
- [ ] Commit: `feat: add ChartsGroup component and update radar colors`

### Task 15: Create AnomalyEvents component

**Files:**
- Create: `frontend/src/components/AnomalyEvents.jsx`

- [ ] Horizontal scrolling event cards (MUI Box overflow-x auto)
- [ ] Each card: name + event type + day + description, left border by severity
- [ ] Click to expand details
- [ ] Professional: + event stats mini-chart
- [ ] Data from agents with cheating_result or low mood
- [ ] Commit: `feat: add AnomalyEvents component`

### Task 16: Create ParadoxQuickView component

**Files:**
- Create: `frontend/src/components/ParadoxQuickView.jsx`

- [ ] Header with link to timeline tab
- [ ] 2-column mini cards: avatar + name + description + tier transition badges
- [ ] Data from compareData.agents filtered by is_paradox
- [ ] Professional: + analysis text
- [ ] Commit: `feat: add ParadoxQuickView component`

### Task 17: Assemble OverviewPage

**Files:**
- Create: `frontend/src/pages/OverviewPage.jsx`

- [ ] Vertical stack of 5 cards: HeroCard, StudentGallery, ChartsGroup, AnomalyEvents, ParadoxQuickView
- [ ] Each card wrapped in Paper with border #E8E5E0, borderR 16px, padding 20px
- [ ] Stagger fade-in animation (50ms delay per card)
- [ ] Props: { dayData, status, agents, compareData, mode, selectedAgentId, onSelectAgent }
- [ ] Fetch agent roster + live agents on mount
- [ ] Poll agents when WS disconnected
- [ ] Commit: `feat: add OverviewPage assembling all overview cards`

---

## Phase 5: Timeline Page

### Task 18: Create HeatmapChart component

**Files:**
- Create: `frontend/src/components/HeatmapChart.jsx`

- [ ] SVG grid: rows=agents, cols=days, each cell a colored rectangle
- [ ] Color scale: red (low) -> gray (mid) -> green (high) based on metric value
- [ ] Hover: tooltip with agent name + day + value
- [ ] Responsive width, fixed row height
- [ ] Legend: gradient bar from low to high
- [ ] Commit: `feat: add HeatmapChart component`

### Task 19: Create SankeyFlow component

**Files:**
- Create: `frontend/src/components/SankeyFlow.jsx`

- [ ] Custom SVG: left column (A tier badges), right column (B tier badges), connecting lines
- [ ] Line colors: green=improvement, red=decline, gray=same
- [ ] Each line labeled with agent name on hover
- [ ] Data from /results/compare/sankey API
- [ ] Commit: `feat: add SankeyFlow component`

### Task 20: Create CompareOverview component

**Files:**
- Create: `frontend/src/components/CompareOverview.jsx`

- [ ] 3 stat cards: improved (green), worsened (red), unchanged (gray) with counts
- [ ] SankeyFlow visualization below stat cards
- [ ] Data from compareData.summary + sankey API
- [ ] Professional: full Sankey; Simplified: stat cards only
- [ ] Commit: `feat: add CompareOverview component`

### Task 21: Create CompareRanking component

**Files:**
- Create: `frontend/src/components/CompareRanking.jsx`

- [ ] Header: sort pills (score change / mood change / anxiety change)
- [ ] Student rows: name + 30-day HeatmapChart strip + delta score
- [ ] Fetch heatmap data from /simulation/heatmap-data on mount
- [ ] Click row to select agent for individual comparison
- [ ] Professional: + full heatmap; Simplified: ranking list with delta only
- [ ] Commit: `feat: add CompareRanking component`

### Task 22: Create CompareIndividual component and assemble TimelinePage

**Files:**
- Create: `frontend/src/components/CompareIndividual.jsx`
- Modify: `frontend/src/components/ScoreTimeline.jsx`
- Create: `frontend/src/pages/TimelinePage.jsx`

- [ ] CompareIndividual: selected student A/B comparison
  - Left: dual-line ScoreTimeline (enhanced with rewind marker) + behavior heatmap comparison
  - Right: SubjectRadarChart comparison + key metrics comparison (anxiety/sleep A vs B)
- [ ] Update ScoreTimeline colors: A=#6B7FD3, B=#5B8A72
- [ ] TimelinePage: vertical stack of 3 cards: CompareOverview, CompareRanking, CompareIndividual
- [ ] Props: { compareData, mode, selectedAgentId, onSelectAgent }
- [ ] Fetch compare data + sankey data + heatmap data on mount
- [ ] Commit: `feat: add TimelinePage with CompareOverview, CompareRanking, CompareIndividual`

---

## Phase 6: Replay

### Task 23: Create ReplayPage

**Files:**
- Create: `frontend/src/pages/ReplayPage.jsx`
- Modify: `frontend/src/hooks/useReplay.js`

- [ ] Refactor useReplay.js for page-based use (not dialog)
- [ ] Left sidebar (280px): session list cards with name, date, A/B chips, load/delete buttons
- [ ] Right main: session info + timeline toggle + day slider + playback controls + speed selector
- [ ] Two-column sub-layout: student list (left 200px) + selected student detail (right)
- [ ] Student detail: 6 metric cards + tabbed views (overview/fields/state/history)
- [ ] Props: { mode }
- [ ] Commit: `feat: add ReplayPage component`

### Task 24: Create FloatingReplayBar component

**Files:**
- Create: `frontend/src/components/FloatingReplayBar.jsx`

- [ ] Fixed bottom bar, dark bg (#1A1A1A), full-width
- [ ] Day counter + timeline label + event markers on slider + progress slider + playback controls + speed selector + live indicator
- [ ] Drag slider to review past days; drag to rightmost = return to live
- [ ] Data from useReplayCache (frontend cache or API fallback)
- [ ] Visual: "reviewing" badge + dimmed bg when reviewing past
- [ ] Visible only when simulation is running or just completed
- [ ] Props: { status, replayCache, events }
- [ ] Commit: `feat: add FloatingReplayBar component`

### Task 25: Wire FloatingReplayBar into App.jsx

**Files:**
- Modify: `frontend/src/pages/App.jsx`

- [ ] Render FloatingReplayBar at bottom of main content
- [ ] Pass status, replayCache, events as props
- [ ] Visibility: show when status is running/paused/done_a/done, hide when idle/stopped
- [ ] When reviewing past day, main content shows that day data (via replayCache.currentData)
- [ ] Commit: `feat: wire FloatingReplayBar into App with visibility logic`

---

## Phase 7: Student Detail

### Task 26: Create StudentDrawer component

**Files:**
- Create: `frontend/src/components/StudentDrawer.jsx`

- [ ] Desktop: MUI Drawer sliding from right, width 400/440px
- [ ] Mobile: MUI SwipeableDrawer from bottom, 70% screen height
- [ ] Content: avatar + name + archetype + close button -> 4 metric cards (2x2) -> subject scores grid (3x2, weak subjects highlighted) -> SubjectRadarChart -> decision text -> future memory text
- [ ] Arrow keys or prev/next buttons to switch students without closing
- [ ] Props: { open, agent, baseAgent, timelineRows, simConfig, onClose, onPrev, onNext, mode }
- [ ] Commit: `feat: add StudentDrawer component`

---

## Phase 8: Migration and Cleanup

### Task 27: Remove old files and final wiring

**Files:**
- Delete: `frontend/src/pages/SimulationDashboard.jsx`
- Delete: `frontend/src/pages/CompareView.jsx`
- Delete: `frontend/src/pages/ParadoxView.jsx`
- Delete: `frontend/src/components/ReplayPanel.jsx`
- Delete: `frontend/src/components/AgentCard.jsx`
- Delete: `frontend/src/components/DashboardCharts.jsx`
- Delete: `frontend/src/components/MoodBar.jsx`
- Delete: `frontend/src/components/StudentDetailPanel.jsx`
- Delete: `frontend/src/components/CompareChart.jsx`

- [ ] Remove all 9 old component/page files
- [ ] Verify no remaining imports reference deleted files
- [ ] Run `npm run build` to confirm no build errors
- [ ] Run dev server and manually verify all 3 pages render correctly
- [ ] Verify mode toggle works (simplified vs professional)
- [ ] Verify floating replay bar appears during simulation
- [ ] Verify student drawer opens on card click (desktop right, mobile bottom)
- [ ] Commit: `feat: complete UI/UX redesign - remove old components and finalize`
