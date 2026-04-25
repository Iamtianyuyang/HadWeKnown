# HadWeKnown UI/UX Redesign Spec

Date: 2026-04-25

## Overview

Redesign the entire HadWeKnown frontend with Claude web interface aesthetics, restructure pages, add more chart types, optimize backend APIs, and support simplified/professional mode toggle.

## Design Decisions

### Layout Approach: Card Canvas (方案B)

Claude's visual language (whitespace, soft palette, rounded cards, refined details) applied to a stacked card canvas layout. Each page is a vertical flow of full-width cards, each carrying a data module.

### Page Structure: 4 → 3 pages + global replay bar

1. **概览 (Overview)** — Merged dashboard + paradox cases
2. **时间线 (Timeline)** — A/B comparison with enhanced charts
3. **回放 (Replay)** — Independent page for historical session replay
4. **浮动回放条 (Global)** — Bottom bar for real-time replay during simulation

### Navigation: Sidebar → Top bar

Minimal top bar: brand (left) · tab pills (center) · mode toggle + run control dropdown (right)

### Target Users: Dual mode

- **简化模式**: Hide advanced params/logs/charts, simpler student cards, fewer metrics
- **专业模式**: Show everything, full charts, detailed logs, all parameters

## Color System (Claude-inspired)

| Role | Color | Usage |
|------|-------|-------|
| Primary text | `#1A1A1A` | Headings, body text |
| Background | `#FAFAF8` | Page background |
| Card | `#FFFFFF` | Card surfaces |
| Border | `#E8E5E0` | Card borders, dividers |
| Accent | `#D97757` | CTA, highlights, current day marker |
| Positive | `#5B8A72` | Improvement, good mood, high scores |
| Warning | `#C9554D` | Degradation, bad mood, anomalies |
| Neutral | `#D4D0C8` | No change, inactive |
| Info | `#6B7FD3` | Timeline A color |
| Muted | `#F0EFEC` | Subtle backgrounds, hover states |

Typography: `"Space Grotesk", "Noto Sans SC", "PingFang SC", sans-serif` — weights 400/500/600/700.

Number formatting rules:
- Exam scores: only display `.0` or `.5` decimals (e.g. 85, 92.5). Never show 92.3 — round to nearest 0.5.
- Daily scores: same rule, display as integer or `.5`.
- Mood/anxiety (0-1): display to 2 decimal places.
- Hours (sleep/study): display to 1 decimal place.

Border radius: 16px cards, 12px inner elements, 8px small elements, 6px chips.

## Page Designs

### 1. Overview Page (概览)

5 cards stacked vertically:

#### Card 1: Today Snapshot (Hero Card)
- Top: Timeline label + day number + date + weekday + event tags (pill badges)
- Bottom: 4-column stat grid — students count, avg score (with delta), avg mood, anomaly count
- Simplified mode: 4 core numbers only
- Professional mode: + progress bar + full event list

#### Card 2: Student Gallery
- Header: title + filter pills (全部/进步/退步/异常)
- Grid of student cards (4/6 cols depending on breakpoint)
- Each card: avatar circle (surname initial, archetype color) + name + archetype label + tier badge + score (large) + delta + mood progress bar + mood label
- Anomaly students: red border + red mood bar + anomaly note
- Simplified mode: avatar + score + mood bar only
- Professional mode: + sparkline + delta + subject tags

#### Card 3: Charts Group
- Layout: 2/3 left (trend chart + tier bar chart) + 1/3 right (subject radar chart)
- Trend chart: AreaChart showing avg daily score over time
- Tier distribution: BarChart for S/A/B/C/D/F tiers
- Subject radar: RadarChart with baseline vs current overlay
- Simplified mode: trend + tier only (hide radar)
- Professional mode: + heatmap overlay on trend chart

#### Card 4: Anomaly Events
- Horizontal scrolling event cards
- Each card: name + event type + day + brief description
- Border color by severity: red (caught) / amber (risk)
- Click to expand details
- Simplified mode: show as-is
- Professional mode: + event statistics mini-chart

#### Card 5: Paradox Quick View
- 2-column mini cards for paradox cases
- Each: avatar + name + brief description + tier transition (A→B badges)
- "查看全部" link to Timeline page
- Simplified mode: show as-is
- Professional mode: + analysis text + paradox mechanism explanation

### 2. Timeline Page (时间线)

3 cards:

#### Card 1: A/B Overview Comparison
- Top: 3-color stat cards (improved / worsened / unchanged counts)
- Bottom: Sankey-style university tier flow visualization
  - Left column: Timeline A tier badges
  - Right column: Timeline B tier badges
  - Connecting lines colored by direction (green=up, red=down, gray=same)
- Simplified mode: stat cards only
- Professional mode: + full Sankey diagram

#### Card 2: Student Comparison Ranking + Heatmap
- Header: title + sort pills (分数变化/情绪变化/焦虑变化)
- Body: student rows with mood heatmap (color blocks per day)
  - Each row: name + 30-day heatmap strip + delta score
  - Heatmap colors: red(low) → gray(mid) → green(high)
- Simplified mode: ranking list with delta only
- Professional mode: + full heatmap

#### Card 3: Individual Timeline Comparison (expandable on student click)
- Left: dual-line area chart (A vs B score trajectory) + behavior heatmap comparison (study hours A vs B)
- Right: subject radar comparison + key metrics comparison (anxiety/sleep A vs B)
- Rewind day marker on the chart
- Simplified mode: score trajectories only
- Professional mode: + radar + heatmap + all metrics

### 3. Replay Page (回放)

Independent page with:
- Left sidebar (280px): session list cards with name, date, A/B chips, load/delete buttons
- Right main area:
  - Session info card: name, description, timeline toggle (A/B), day display, progress bar, day slider, playback controls (prev/play-pause/next), speed selector
  - Two-column sub-layout: student list (left 200px) + selected student detail (right)
  - Student detail: metric cards + tabbed views (overview/fields/state/history)

### 4. Floating Replay Bar (Global Component)

- Position: fixed bottom, full-width, dark background (#1A1A1A)
- Appears: when simulation is running or just completed
- Contents: day counter, timeline label, event marker, progress slider, playback controls (prev/play-pause/next), speed selector, live indicator
- Event markers: colored dots on the slider (exam days, rewind day, etc.)
- Interaction: drag slider to any completed day for instant replay; drag to rightmost to return to live view
- Data source: frontend local cache (WebSocket data) — no API calls needed
- Visual state: "回看" badge + slightly dimmed background when reviewing past days

#### Replay Bar vs Replay Page Division

| | Floating Bar | Replay Page |
|---|---|---|
| When | Simulation running/just completed | Always available |
| Data source | Frontend local cache (WS data) | Backend API (historical sessions) |
| Scope | Current run only | All historical sessions |
| Auto-play | Yes (from review position to current) | Yes (any range) |

## Student Detail View

### Desktop: Right drawer (400px)
- Slides in from right, main page still visible underneath
- Content: avatar + name + archetype + close button → 4 metric cards (2x2) → subject scores grid (3x2, weak subjects highlighted) → subject radar → today's decision → future memory
- Arrow keys to switch between students without closing

### Mobile: Bottom drawer (70% screen height)
- Drag handle at top, default 70% height
- Tabbed view: 概览 / 学科 / 历史
- Content adapts to single column

### Changes from old design
- Old: full-screen Dialog → New: side/bottom drawer (preserves context)
- Old: dense two-column layout → New: single-column flow by priority
- Old: close and re-click to switch → New: arrow keys or swipe to switch

## Mobile Adaptation

### Breakpoints

| Breakpoint | Gallery cols | Detail view | Chart layout |
|---|---|---|---|
| <600px | 2 | Bottom drawer 70% | Stacked |
| 600-900px | 3 | Bottom drawer 70% | 2-column |
| 900-1200px | 4 | Right drawer 400px | 2:1 grid |
| >1200px | 6 | Right drawer 440px | 2:1 grid |

### Mobile navigation
- Top bar with brand + tab pills (horizontal scroll if needed)
- No sidebar
- Bottom: floating replay bar (during simulation)
- Settings/config: accessible via top-right gear icon → slide-in panel

## Micro-interactions & Animation

### Card interactions
- Hover: translateY(-2px) + shadow elevation increase, 150ms ease-out
- Selected: left 3px accent border + light background
- Anomaly card: red border pulse animation
- Transition: 150ms ease-out

### Number animations
- Score change: AnimatedNumber spring physics (mass=0.8, stiffness=75, damping=15)
- Delta arrow: fade-in + color change
- Progress bar: 400ms width transition
- Mood bar: 300ms width + color transition

### Page transitions
- Tab switch: 200ms crossfade
- Drawer slide: 250ms cubic-bezier(0.4, 0, 0.2, 1)
- Card load: stagger fade-in (50ms delay per card)
- Chart render: expand from center outward

### Replay bar interactions
- Drag: instant data switch, no loading spinner
- Event points: hover tooltip with event name
- Review mode: slider area darker background + "回看" badge
- Return to live: double-click rightmost position

## New Chart Types

| Chart | Location | Replaces |
|---|---|---|
| Mood heatmap | Timeline ranking card | Plain number list |
| Sankey flow diagram | Timeline overview card | Text-only tier changes |
| Behavior heatmap | Timeline individual card | Nothing (new) |
| Dual-line area chart | Timeline individual card | Enhanced ScoreTimeline |

## Backend API Changes

### New endpoints

#### GET /simulation/day-summary
Returns daily aggregate statistics.
```json
{
  "day": 42,
  "timeline": "A",
  "avg_score": 72.5,
  "avg_mood": 0.65,
  "avg_anxiety": 0.45,
  "avg_sleep_hours": 6.8,
  "avg_study_hours": 7.5,
  "score_spread": 34.0,
  "min_score": 55.0,
  "max_score": 89.0,
  "anomaly_count": 1,
  "events": ["期中考试"]
}
```
Purpose: Hero Card data source, replaces frontend self-aggregation.

#### GET /simulation/heatmap-data
Query params: `metric` (mood/anxiety/study_hours/sleep_hours), `timeline`, `start_day`, `end_day`
Returns agent x day matrix for heatmap rendering.
```json
{
  "metric": "mood",
  "timeline": "A",
  "agents": [
    {"id": "agent_001", "name": "张明远", "values": [0.65, 0.70, 0.55, ...]}
  ]
}
```

#### GET /simulation/events
Returns all event markers across days.
```json
{
  "events": [
    {"day": 42, "timeline": "A", "name": "期中考试", "type": "exam"},
    {"day": 90, "timeline": "A", "name": "期末考试", "type": "exam"}
  ]
}
```
Purpose: Replay bar event markers + overview page event tags.

#### GET /results/compare/sankey
Returns tier flow data. The frontend will render this as a Sankey-style visualization using custom SVG/Canvas (Recharts does not have a built-in Sankey). The data structure is deliberately simple to allow flexible rendering.
```json
{
  "flows": [
    {"agent_id": "agent_001", "name": "张明远", "tier_a": "985", "tier_b": "C9", "score_a": 612, "score_b": 645, "direction": "up"},
    {"agent_id": "agent_002", "name": "李思雨", "tier_a": "211", "tier_b": "一本", "score_a": 568, "score_b": 520, "direction": "down"}
  ],
  "tier_counts": {"A": {"985": 3, "211": 2, "一本": 1, "二本": 2}, "B": {"C9": 1, "985": 2, "211": 2, "一本": 2, "二本": 1}}
}
```

### Optimized existing endpoints

#### GET /agents
New query param: `fields` (comma-separated field names)
- Simplified mode: `fields=id,name,score,mood,archetype` — smaller payload
- Professional mode: no fields param — return full AgentState

#### GET /agents/{id}/history
New query params: `metrics` (which columns to return), `limit` (most recent N days)
- Sparkline only needs score trend: `metrics=score&limit=30`

#### DayUpdate WebSocket message
New fields added: `day_summary` (daily aggregate), `events` (event list for current day)
- Reduces frontend aggregation needs

### Backend new computation logic

- **Daily aggregation**: Maintain running stats in SimulationService, update on each day completion
- **Heatmap data**: On-demand query from results_store with metric + day_range filtering
- **Event index**: Maintain day_events dict during simulation for fast lookup
- **Sankey data**: Format existing compare results into Sankey node/link structure
- **Field selection**: Add Pydantic model_config to AgentState for field filtering

## Theme Migration (Old → New)

| Aspect | Old | New |
|---|---|---|
| Primary | `#0B7A75` (teal) | `#1A1A1A` (near-black) |
| Secondary | `#E76F51` (coral) | `#D97757` (warm terracotta) |
| Background | `#EEF3F2` (teal-gray) | `#FAFAF8` (warm off-white) |
| Card bg | `#FFFFFF` + teal border | `#FFFFFF` + `#E8E5E0` border |
| Shadows | 25 custom teal shadows | Subtle warm shadows |
| Border radius | 14px base | 16px cards, 12px inner, 8px small |
| Typography | Space Grotesk + SC fonts | Same fonts, refined weights |
| Navigation | Left sidebar (272px) | Top bar (minimal) |
| Animations | Fade-in on mount | Stagger fade + spring numbers |
| Visual style | Glassmorphism-lite, gradients | Clean, flat, warm minimalism |

## Implementation Scope

### Frontend
1. New theme.js (colors, typography, shadows, component overrides)
2. Top navigation bar component (brand, tabs, mode toggle, run control)
3. Overview page (5 cards: hero, gallery, charts, anomalies, paradox)
4. Timeline page (3 cards: overview, ranking+heatmap, individual)
5. Replay page (session list + day replay)
6. Floating replay bar (global bottom component)
7. Student detail drawer (desktop: right, mobile: bottom)
8. New chart components (heatmap, sankey, enhanced area chart)
9. Responsive layout system
10. Mode toggle (simplified/professional)

### Backend
1. GET /simulation/day-summary endpoint
2. GET /simulation/heatmap-data endpoint
3. GET /simulation/events endpoint
4. GET /results/compare/sankey endpoint
5. Optimize GET /agents with field selection
6. Optimize GET /agents/{id}/history with metrics/limit params
7. Enhance DayUpdate WebSocket with day_summary + events
8. Daily aggregation logic in SimulationService
9. Event index maintenance
