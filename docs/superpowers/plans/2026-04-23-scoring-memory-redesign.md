# Scoring & Memory System Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign the scoring system with per-subject modeling, add exam cheating/super-performance models, and replace SimpleMemory with EpisodicMemory (sliding window + emotional summary).

**Architecture:** Three new modules (SubjectManager, ExamEvents, EpisodicMemory) integrated into the existing simulation pipeline. Existing files modified to delegate to new modules while maintaining backward compatibility.

**Tech Stack:** Python 3.11+, pytest, dataclasses, no new external dependencies

**Spec:** `docs/superpowers/specs/2026-04-23-scoring-memory-redesign.md`

---

## File Structure

### New Files
- `v1/blocks/subject_manager.py` - Per-subject state, ability, daily delta, imbalance penalty
- `v1/blocks/exam_events.py` - Cheating model, super-performance model, exam anomaly enhancement
- `v1/memory/episodic_memory.py` - Sliding window + compressed archive + emotional index
- `v1/tests/test_subject_manager.py` - Tests for SubjectManager
- `v1/tests/test_exam_events.py` - Tests for ExamEvents
- `v1/tests/test_episodic_memory.py` - Tests for EpisodicMemory

### Modified Files
- `v1/config/agents/agent_*.yaml` - Add subjects dict and cheating_tendency
- `v1/config/simulation.yaml` - Add subjects, cheating_model, super_performance_model, memory
- `v1/agents/student_agent.py` - Replace SimpleMemory with EpisodicMemory, add SubjectManager
- `v1/blocks/study_block.py` - Delegate _score_delta to SubjectManager, inject subject state + memory context
- `v1/simulation/environment.py` - Integrate ExamEvents, per-subject exam scores
- `v1/memory/inject.py` - Enhanced regret using emotional index
- `v1/memory/snapshot.py` - Serialize/deserialize EpisodicMemory
- `v1/simulation/run.py` - Wire new modules, update daily_row
- `v1/analysis/compare.py` - Add per-subject comparison
- `v1/analysis/visualize.py` - Add radar chart
- `v1/analysis/report.py` - Add subject dimension analysis
- `v1/tests/test_study_block.py` - Update for SubjectManager integration
- `v1/tests/test_environment.py` - Update for ExamEvents integration
- `v1/tests/test_snapshot.py` - Update for EpisodicMemory

---

### Task 1: SubjectManager - Data Model & Core Logic

**Files:**
- Create: `v1/blocks/subject_manager.py`
- Create: `v1/tests/test_subject_manager.py`

- [ ] **Step 1: Write the failing test for SubjectManager initialization and total_score**

Create `v1/tests/test_subject_manager.py`:

```python
from v1.blocks.subject_manager import SubjectManager, SubjectState


def test_subject_manager_init_from_scores():
    initial = {"chinese": 115, "math": 135, "english": 125,
               "physics": 82, "chemistry": 85, "biology": 78}
    mgr = SubjectManager(initial_scores=initial)
    assert mgr.total_score() == 620
    assert abs(mgr.subjects["chinese"].ability - 115 / (150 * 0.9)) < 0.01
    assert mgr.subjects["math"].max_score == 150
    assert mgr.subjects["physics"].max_score == 100


def test_subject_manager_default_initialization():
    mgr = SubjectManager(total_score=500)
    assert mgr.total_score() == 500
    for s in SubjectManager.SUBJECTS:
        assert s in mgr.subjects
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest v1/tests/test_subject_manager.py -v`
Expected: FAIL - module not found

- [ ] **Step 3: Write SubjectManager implementation**

Create `v1/blocks/subject_manager.py` with:
- `SubjectState` dataclass: score, max_score, ability, is_weak, daily_delta
- `SubjectManager` class with constants: SUBJECTS, MAX_SCORES, GROWTH_RATES, MATTHEW_EFFECT, SUBJECT_HIGH_EFFICIENCY (per-subject keyword lists), MEDIUM_EFFICIENCY, LOW_EFFICIENCY, NEGATIVE
- `__init__`: accept `initial_scores` dict or `total_score`; compute `ability = initial_score / (max_score * 0.9)`
- `total_score()`: sum of all subject scores
- `get_weak_subjects()`: list of subjects where is_weak is True
- `score_rates()`: dict of score/max_score per subject
- `imbalance_penalty()`: std(score_rates) * 30
- `_update_weak_labels()`: mark subject as weak if score_rate < avg_rate - 0.15
- `method_factor(subject, decision)`: subject-specific keyword scoring (high_words +0.08, medium +0.03, low -0.12, negative -0.15, clamped to [0.1, 1.2])
- `daily_update(decision, mood, anxiety, sleep_hours, study_hours, score_model, rng)`: per-subject delta with ceiling_factor, matthew_effect, anxiety 1.5x for weak subjects, mood 1.2x for strong subjects; return deltas dict; update ability incrementally
- `to_dict()` / `from_dict(data)`: serialization

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest v1/tests/test_subject_manager.py::test_subject_manager_init_from_scores -v`
Expected: PASS

- [ ] **Step 5: Write additional tests for daily_update, imbalance, weak subjects, serialization**

Append to `v1/tests/test_subject_manager.py`:

```python
import random


def test_daily_update_produces_per_subject_deltas():
    initial = {"chinese": 115, "math": 135, "english": 125,
               "physics": 82, "chemistry": 85, "biology": 78}
    mgr = SubjectManager(initial_scores=initial)
    deltas = mgr.daily_update(
        decision="复盘数学错题，做了三道变式题",
        mood=0.6, anxiety=0.5, sleep_hours=7.0, study_hours=8, rng=random.Random(42),
    )
    assert set(deltas.keys()) == set(SubjectManager.SUBJECTS)
    assert mgr.total_score() != 620
    assert mgr.subjects["math"].daily_delta != 0


def test_imbalance_penalty_for_uneven_scores():
    initial = {"chinese": 130, "math": 140, "english": 120,
               "physics": 90, "chemistry": 88, "biology": 20}
    mgr = SubjectManager(initial_scores=initial)
    assert mgr.imbalance_penalty() > 0
    assert "biology" in mgr.get_weak_subjects()


def test_weak_subject_anxiety_amplified():
    initial = {"chinese": 90, "math": 140, "english": 120,
               "physics": 85, "chemistry": 80, "biology": 20}
    mgr = SubjectManager(initial_scores=initial)
    mgr.daily_update("发呆走神", mood=0.3, anxiety=0.8,
                     sleep_hours=5.0, study_hours=4, rng=random.Random(42))
    assert mgr.subjects["biology"].is_weak


def test_subject_manager_serialization_roundtrip():
    initial = {"chinese": 115, "math": 135, "english": 125,
               "physics": 82, "chemistry": 85, "biology": 78}
    mgr = SubjectManager(initial_scores=initial)
    mgr.daily_update("刷数学题", mood=0.6, anxiety=0.5,
                     sleep_hours=7.0, study_hours=8, rng=random.Random(1))
    data = mgr.to_dict()
    restored = SubjectManager.from_dict(data)
    assert abs(restored.total_score() - mgr.total_score()) < 0.01
    for name in SubjectManager.SUBJECTS:
        assert abs(restored.subjects[name].score - mgr.subjects[name].score) < 0.01
        assert restored.subjects[name].is_weak == mgr.subjects[name].is_weak
```

- [ ] **Step 6: Run all SubjectManager tests**

Run: `python -m pytest v1/tests/test_subject_manager.py -v`
Expected: ALL PASS

- [ ] **Step 7: Commit**

```bash
git add v1/blocks/subject_manager.py v1/tests/test_subject_manager.py
git commit -m "feat: add SubjectManager with per-subject scoring and imbalance penalty"
```

---
---

### Task 2: ExamEvents - Cheating & Super-Performance Model

**Files:**
- Create: 
- Create: 

- [ ] **Step 1: Write the failing tests**

Create :



- [ ] **Step 2: Run test to verify it fails**

Run: ============================= test session starts ==============================
platform linux -- Python 3.12.7, pytest-7.4.4, pluggy-1.0.0 -- /home/tianyy/soft/anaconda/anaconda3/bin/python
cachedir: .pytest_cache
rootdir: /home/tianyy/project/HadWeKnown
plugins: anyio-4.2.0
collecting ... collected 0 items

============================ no tests ran in 0.00s =============================
Expected: FAIL - module not found

- [ ] **Step 3: Write ExamEvents implementation**

Create  with:
-  dataclass
-  dataclass
-  class:
  - 
  -  - base_tendency from drive/anxiety/resilience/cheating_tendency; importance_factor map; score_factor; per-type probability; gaokao *= 0.1
  -  - roll per type from most severe to least; determine caught; compute consequences dict (mood_delta, anxiety_delta, score_penalty, study_hours_delta)
  -  - insight prob = resilience * 0.05 * mood * (1-anxiety); full_super prob = 0.02 * mood * (1-anxiety) * sleep_factor
  -  - abs(current - mean(last_7d))
  -  - mutate pool; low resilience (resilience < 0.3) => cheating_tendency +0.01 instead of reduction
  - Cheat type configs: peek (bonus 3-8, catch 0.05-0.15, penalty -20), note_pass (bonus 5-12, catch 0.10-0.25, penalty -30), phone_search (bonus 10-20, catch 0.15-0.35, penalty=full zero), leaked_paper (bonus 15-30, catch 0.02-0.05, penalty=full zero all)

- [ ] **Step 4: Run tests**

Run: ============================= test session starts ==============================
platform linux -- Python 3.12.7, pytest-7.4.4, pluggy-1.0.0 -- /home/tianyy/soft/anaconda/anaconda3/bin/python
cachedir: .pytest_cache
rootdir: /home/tianyy/project/HadWeKnown
plugins: anyio-4.2.0
collecting ... collected 0 items

============================ no tests ran in 0.00s =============================
Expected: ALL PASS

- [ ] **Step 5: Commit**



---

### Task 3: EpisodicMemory - Sliding Window + Emotional Summary

**Files:**
- Create: 
- Create: 

- [ ] **Step 1: Write the failing tests**

Create :



- [ ] **Step 2: Run test to verify it fails**

Run: ============================= test session starts ==============================
platform linux -- Python 3.12.7, pytest-7.4.4, pluggy-1.0.0 -- /home/tianyy/soft/anaconda/anaconda3/bin/python
cachedir: .pytest_cache
rootdir: /home/tianyy/project/HadWeKnown
plugins: anyio-4.2.0
collecting ... collected 0 items

============================ no tests ran in 0.00s =============================
Expected: FAIL - module not found

- [ ] **Step 3: Write EpisodicMemory implementation**

Create  with:
-  dataclass: day, decision, context, mood, anxiety, score, subject_deltas, event_tags, emotional_valence
-  dataclass: period_start, period_end, summary_text, avg_mood, avg_anxiety, score_start, score_end, key_events, emotional_valence, dominant_subject, cheating_count, super_performance_count
-  dataclass: day, event_type, intensity
-  dataclass: day, value
-  dataclass: day, value, trigger
-  dataclass: key_events, mood_trajectory, anxiety_peaks
-  class:
  - 
  - : add to window buffer, update emotional index, compress if needed
  - : when buffer reaches compression_interval, generate MemorySummary via pure-rule compression (aggregate event_tags frequency, subject_deltas per subject, mood/anxiety stats; generate template text like "第A-B天：主要{行为}，{关键事件}，焦虑从{a1}到{a2}，分数从{s1}变到{s2}")
  - : return last n MemoryEntry from window
  - : return MemorySummary where any keyword in key_events or summary_text
  - : return recent TrajectoryPoint from mood_trajectory
  - : filter key_events by type
  - : return anxiety_peaks list
  - : format recent memories + relevant summaries + mood trend as text
  - : compat with SimpleMemory (extract content/decision, infer emotional_valence from keywords)
  - : compat with SimpleMemory (return window entries as dicts with role/content)
  - : compat with SimpleMemory
  - Mood trajectory: sample every 7 days (store TrajectoryPoint)
  - Anxiety peaks: track when anxiety > 0.8 (store AnxietyPeak)

- [ ] **Step 4: Run tests**

Run: ============================= test session starts ==============================
platform linux -- Python 3.12.7, pytest-7.4.4, pluggy-1.0.0 -- /home/tianyy/soft/anaconda/anaconda3/bin/python
cachedir: .pytest_cache
rootdir: /home/tianyy/project/HadWeKnown
plugins: anyio-4.2.0
collecting ... collected 0 items

============================ no tests ran in 0.00s =============================
Expected: ALL PASS

- [ ] **Step 5: Commit**



---
---

### Task 4: Update Agent YAML Configs

**Files:**
- Modify: `v1/config/agents/agent_*.yaml` (20 files)

- [ ] **Step 1: Add subjects and cheating_tendency to each agent YAML**

For each of the 20 agent YAML files, add a `subjects` dict under `data_pool` with 6 subject scores that sum to the existing `score` value. Also add `cheating_tendency` under `profile.personality`.

Subject score distribution: distribute the total score proportionally based on the agent archetype. Use this baseline:
- chinese = total * 0.185, math = total * 0.185, english = total * 0.185, physics = total * 0.143, chemistry = total * 0.143, biology = total * 0.143
- Then adjust by archetype (math-heavy +10 math -5 biology, etc.)
- Round each to integer, ensure sum equals total score

Cheating tendency by archetype:
- 学霸/自驱力强: 0.01-0.03
- 普通学生: 0.05-0.08
- 放弃型/网瘾: 0.12-0.20
- 焦虑型: 0.06-0.10

- [ ] **Step 2: Verify YAML loading works**

Run: `python -c "import yaml; from pathlib import Path; [yaml.safe_load((Path('v1/config/agents') / f).read_text()) for f in sorted(Path('v1/config/agents').glob('agent_*.yaml'))]; print('OK')" `

- [ ] **Step 3: Commit**

```bash
git add v1/config/agents/
git commit -m "feat: add subjects and cheating_tendency to agent configs"
```

---

### Task 5: Update Simulation Config

**Files:**
- Modify: `v1/config/simulation.yaml`

- [ ] **Step 1: Add new config sections**

Append to `v1/config/simulation.yaml`:

```yaml
subjects:
  type: science
  names: [chinese, math, english, physics, chemistry, biology]
  max_scores: {chinese: 150, math: 150, english: 150, physics: 100, chemistry: 100, biology: 100}

cheating_model:
  enable: true
  types: [peek, note_pass, phone_search, leaked_paper]

super_performance_model:
  enable: true
  retraction_ratio: 0.6

memory:
  window_size: 30
  compression_interval: 30
  recent_inject_count: 5
  enable_emotional_index: true
  trajectory_sample_weekly: true
```

- [ ] **Step 2: Verify config loads**

Run: `python -c "import yaml; cfg = yaml.safe_load(open('v1/config/simulation.yaml')); print('subjects' in cfg, 'cheating_model' in cfg, 'memory' in cfg)"`

- [ ] **Step 3: Commit**

```bash
git add v1/config/simulation.yaml
git commit -m "feat: add subjects, cheating_model, memory config sections"
```

---
---

### Task 6: Integrate into StudentAgent and StudyBlock

**Files:**
- Modify: `v1/agents/student_agent.py`
- Modify: `v1/blocks/study_block.py`
- Modify: `v1/tests/test_study_block.py`

- [ ] **Step 1: Update StudentAgent to use EpisodicMemory and SubjectManager**

In `v1/agents/student_agent.py`:
- Import `EpisodicMemory` from `v1.memory.episodic_memory`
- Import `SubjectManager` from `v1.blocks.subject_manager`
- In `__init__`: replace `self.memory = SimpleMemory()` with `self.memory = EpisodicMemory(window_size=30)`
- In `__init__`: if `data_pool.get("subjects")` exists, create `self.subject_manager = SubjectManager(initial_scores=data_pool["subjects"])`; else `self.subject_manager = SubjectManager(total_score=data_pool.get("score", 500))`
- In `__init__`: after creating subject_manager, write back `pool["score"] = self.subject_manager.total_score()` and `pool["subjects"] = self.subject_manager.to_dict()`
- Keep `SimpleMemory` import for backward compat
- In `run()`: after getting decision, also pass subject_deltas and event_tags to memory

- [ ] **Step 2: Update StudyBlock to delegate scoring to SubjectManager**

In `v1/blocks/study_block.py`:
- In `_score_delta`: instead of current formula, call `agent.subject_manager.daily_update(decision, pool["mood"], pool["anxiety_level"], pool["sleep_hours"], pool["study_hours"], self._score_model, self._rng)` if agent has subject_manager; otherwise fall back to old formula
- Update `pool["score"]` from `agent.subject_manager.total_score()`
- In `build_prompt`: add section showing per-subject scores, weak subjects, and memory context from EpisodicMemory
- Memory context: `agent.memory.build_context_for_prompt(context)` if available

- [ ] **Step 3: Update test_study_block for integration**

Modify `v1/tests/test_study_block.py`:
- Update DummyAgent to have `subjects` in custom_data_pool and EpisodicMemory
- Ensure test still passes with SubjectManager integration

- [ ] **Step 4: Run tests**

Run: `python -m pytest v1/tests/test_study_block.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add v1/agents/student_agent.py v1/blocks/study_block.py v1/tests/test_study_block.py
git commit -m "feat: integrate SubjectManager and EpisodicMemory into StudyBlock"
```

---

### Task 7: Integrate ExamEvents into Environment

**Files:**
- Modify: `v1/simulation/environment.py`
- Modify: `v1/tests/test_environment.py`

- [ ] **Step 1: Integrate ExamEvents into simulate_exam_score**

In `v1/simulation/environment.py`:
- Import `ExamEvents` from `v1.blocks.exam_events`
- In `__init__`: create `self.exam_events = ExamEvents(rng_seed=rng_seed, cheating_config=self.score_model)`
- Modify `simulate_exam_score` to compute per-subject exam scores:
  - For each subject in agent.subject_manager.SUBJECTS (or use pool["subjects"] keys):
    - base = subject score
    - mood_bonus, anxiety_penalty, sleep_bonus, drive_bonus, noise (same as before)
    - Add `anxiety_volatility_penalty = compute_anxiety_volatility(current_anxiety, last_7d_anxieties)`
    - Check cheating via `exam_events.check_cheating(profile, pool, exam_label, subject)`
    - Check super_performance via `exam_events.check_super_performance(profile, pool, subject)`
    - Handle retraction: check `pool["_super_bonus_pending_retraction"]` and apply
    - If caught cheating: apply consequences via `exam_events.apply_consequences(pool, result, profile)`
    - Sum per-subject scores to total exam score
  - Return total exam score, also store per-subject exam scores in pool["exam_subject_scores"] dict

- [ ] **Step 2: Update test_environment**

Modify `v1/tests/test_environment.py`:
- Update tests to check per-subject exam scores exist on exam days
- Verify cheating events are possible under extreme conditions
- Ensure existing tests still pass

- [ ] **Step 3: Run tests**

Run: `python -m pytest v1/tests/test_environment.py -v`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add v1/simulation/environment.py v1/tests/test_environment.py
git commit -m "feat: integrate ExamEvents into environment with per-subject exam scoring"
```

---

### Task 8: Update run.py, snapshot.py, inject.py

**Files:**
- Modify: `v1/simulation/run.py`
- Modify: `v1/memory/snapshot.py`
- Modify: `v1/memory/inject.py`

- [ ] **Step 1: Update run.py daily_row and wiring**

In `v1/simulation/run.py`:
- When building daily_row, add:
  - `"subject_scores"`: agent.subject_manager.to_dict() if available
  - `"cheating_result"`: cheating_result dict if exam day
  - `"super_performance"`: super_result dict if triggered
  - `"emotional_valence"`: agent.memory.emotional_index summary or 0.0
- Load `memory_config`, `cheating_config`, `super_config` from cfg and pass to agents/environment

- [ ] **Step 2: Update snapshot.py for EpisodicMemory**

In `v1/memory/snapshot.py`:
- In `save_snapshot`: serialize agent.memory state (recent window + archive + emotional index)
- In `load_snapshot`: restore agent.memory state (call memory.clear() then restore entries)
- Maintain backward compat with SimpleMemory

- [ ] **Step 3: Update inject.py with emotional index**

In `v1/memory/inject.py`:
- In `generate_regret`: use `agent.memory.get_key_events()` and `agent.memory.get_anxiety_peaks()` to enrich regret text
- Include specific turning points: "你在Day X经历了{event}，这导致..."
- Update future memory template to include emotional dimension

- [ ] **Step 4: Run existing pipeline tests**

Run: `python -m pytest v1/tests/test_run_pipeline.py -v`
Expected: PASS (or check for regressions)

- [ ] **Step 5: Commit**

```bash
git add v1/simulation/run.py v1/memory/snapshot.py v1/memory/inject.py
git commit -m "feat: wire new modules into simulation pipeline, snapshot, and memory injection"
```

---

### Task 9: Update Analysis Modules

**Files:**
- Modify: `v1/analysis/compare.py`
- Modify: `v1/analysis/visualize.py`
- Modify: `v1/analysis/report.py`

- [ ] **Step 1: Update compare.py with subject comparison**

In `v1/analysis/compare.py`:
- In `compare_timelines`: add per-subject score delta for each agent
- Add columns: `subject_deltas` dict with per-subject score changes
- Keep existing tier-based comparison

- [ ] **Step 2: Update visualize.py with radar chart**

In `v1/analysis/visualize.py`:
- Add `render_subject_radar_chart()` function: create a radar chart showing 6 subjects for A vs B
- Add it to `render_figures()` output
- Use matplotlib with `matplotlib.patches.Polygon`

- [ ] **Step 3: Update report.py with subject analysis**

In `v1/analysis/report.py`:
- Add section: "## 学科维度分析"
- Report which subjects improved most/least
- Report any agents who changed their weak subject focus
- Report cheating incidents summary

- [ ] **Step 4: Run tests**

Run: `python -m pytest v1/tests/test_analysis_outputs.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add v1/analysis/compare.py v1/analysis/visualize.py v1/analysis/report.py
git commit -m "feat: add subject dimension to analysis, radar chart, and report"
```

---

## Self-Review Checklist

**Spec coverage:**
- SubjectManager with per-subject scoring, ability, imbalance penalty: Task 1
- ExamEvents with cheating model (4 types) and super-performance (2 types): Task 2
- EpisodicMemory with sliding window, compressed archive, emotional index: Task 3
- Agent configs with subjects and cheating_tendency: Task 4
- Simulation config with new sections: Task 5
- Integration into StudentAgent and StudyBlock: Task 6
- Integration into Environment for per-subject exam scoring: Task 7
- run.py, snapshot.py, inject.py wiring: Task 8
- Analysis modules updated: Task 9

**Placeholder scan:** None found - all tasks have concrete implementation descriptions.

**Type consistency:** All classes and method signatures referenced across tasks use consistent naming.
