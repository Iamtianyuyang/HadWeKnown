# Teacher Interaction, Student State, and LLM Prompt Design

## Goal

Extend the simulation so that students have richer internal state, the frontend can display those states, and a new teacher interaction system can influence students indirectly without directly mutating score or numeric student results by command.

This work also includes redesigning the student decision prompt so teacher interactions, richer student state, and future-memory context all shape student behavior more realistically.

## Product Intent

The simulation should feel less like a direct numeric sandbox and more like an interpretable social-learning system.

The teacher should be able to interact with students in ways that matter, but those interactions must remain soft influences:

- teacher words affect cognition, mood, confidence, strategy, trust, and behavior tendency
- those soft changes influence later decisions
- later decisions influence learning quality and performance
- teacher input must not directly command score changes or direct state mutation by fiat

This keeps the system believable and makes the resulting changes easier to explain in the frontend.

## Scope

This spec covers:

1. A richer student soft-state model
2. A new teacher-interaction event flow
3. Mixed teacher mode: user-played teacher and LLM-played teacher
4. Prompt redesign for student decision generation
5. Frontend display of richer student state and teacher interactions

This spec does not require a full independent teacher-agent life simulation. The teacher is modeled as an interaction source, not a fully autonomous long-lived planning actor.

## Core System Rule

Teacher interaction is never a direct numeric command.

The system must never allow a teacher utterance, whether user-authored or LLM-authored, to directly say “set this student's score to X” or “increase confidence by 0.2” as an authoritative command.

Instead, all teacher interactions enter the system through a soft-influence chain:

`teacher utterance -> teacher interaction event -> student interpretation -> soft-state change -> later decision change -> later behavior change -> indirect academic effect`

## Design Principles

### Interpretability over hidden magic

If the teacher affects a student, the UI should be able to show:

- what the teacher said
- who heard it
- how the student interpreted it
- which soft states shifted
- how later behavior changed

### Soft influence only

Teacher interaction affects internal state and later choices, not score by direct instruction.

### Same mechanism for user teacher and LLM teacher

Whether the teacher message comes from a user or the system, it should enter the same event pipeline so behavior stays consistent.

### Minimal actor expansion

This round adds a teacher interaction layer, not a full teacher simulation civilization. The smallest robust system should be preferred.

## 1. Student State Model Expansion

In addition to current hard/runtime fields (score, mood, anxiety, sleep, study_hours, subject scores, etc.), students gain richer soft-state fields.

## New soft-state fields

### `motivation`

How much internal drive the student currently has to engage in learning.

### `confidence`

How strongly the student believes effort can work.

### `stress_response`

How the student tends to react under pressure: stabilizing, avoidant, volatile, overworking, shutting down, etc.

### `teacher_trust`

How much the student believes teacher feedback is useful or trustworthy.

### `strategy_clarity`

Whether the student currently feels they know what to do next.

### `fatigue`

Accumulated exhaustion beyond simple sleep-hours.

### `discipline_risk`

How likely the student is to drift, resist structure, or engage in counterproductive behavior.

### `support_need`

Whether the student currently needs more support, reassurance, or targeted help.

## Representation guidance

These fields should be represented numerically for simulation logic, but surfaced with human-friendly labels in the frontend.

Suggested scale:

- normalized 0-1 values internally
- displayed in UI as descriptive bands (low / medium / high, stable / fragile, etc.) where appropriate

## Why these states

These states are enough to support believable teacher influence without exploding model complexity. They connect naturally to later decisions and are intuitive for UI presentation.

## 2. Teacher Interaction Event Model

Every teacher action is recorded as a `teacher_interaction` event.

## Event fields

- `id`
- `day`
- `timeline`
- `source`
  - `user_teacher`
  - `llm_teacher`
- `scope`
  - `class`
  - `group`
  - `individual`
- `target_agent_ids`
- `teacher_role`
  - examples: 班主任, 数学老师, 英语老师, 年级主任
- `message`
- `intent`
  - examples: 鼓励, 提醒, 施压, 安抚, 表扬, 批评, 策略指导, 纪律纠偏
- `tone`
  - examples: 温和, 严格, 坚定, 焦虑传导, 安抚, 失望, 正向肯定
- `student_interpretation`
  - how one student or a target student cohort interpreted the message
- `state_effect_summary`
  - natural-language summary of which soft states shifted and in what direction
- `visibility`
  - where this event is shown in frontend surfaces

## Event lifecycle

1. A teacher message is created by user input or LLM generation.
2. The message is stored as a teacher interaction event.
3. The student prompt references recent relevant teacher interactions.
4. The student (through LLM prompt + simulation logic) interprets the event.
5. The interpretation affects soft-state updates.
6. Soft-state changes shape later decision text and later performance indirectly.

## 3. Mixed Teacher Mode

The system supports both user-played and LLM-played teacher interactions.

## User teacher

The frontend allows the user to play the teacher by entering a teacher message.

The user chooses:

- teacher role
- scope (`class`, `group`, `individual`)
- targets
- message content

This creates a `teacher_interaction` event with `source=user_teacher`.

## LLM teacher

The system may also generate teacher interactions automatically when triggered by simulation context.

Examples of trigger conditions:

- after exam results
- after repeated low mood or low confidence
- after a paradox case or notable reversal
- after cheating / discipline events
- after sustained decline or sustained underperformance

This creates a `teacher_interaction` event with `source=llm_teacher`.

## Shared behavior rule

User teacher and LLM teacher both use the same downstream influence pipeline. The only difference is where the message originated.

## 4. Teacher Influence Boundaries

Teacher interaction affects these layers:

- mood-related interpretation
- confidence
- motivation
- strategy clarity
- support seeking tendency
- discipline / focus tendency
- next-day decision framing

Teacher interaction may then indirectly affect:

- study quality
- consistency
- later score trajectory

Teacher interaction may not directly and authoritatively set:

- total score
- subject score
- mood value by command
- anxiety value by command

Any numeric state change must come through student interpretation + simulation update logic, never from teacher imperative alone.

## 5. Student Prompt Redesign

## Current issue

The current prompt pipeline focuses heavily on the student’s immediate study decision, but does not yet fully model teacher influence or richer internal state as first-class context.

## New prompt structure

The student decision prompt should include these sections explicitly.

### A. Identity and baseline

- student name
- archetype
- current academic standing
- key strengths / weak points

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
- stress response style
- teacher trust
- strategy clarity
- fatigue
- discipline risk
- support need

### D. Recent context

- recent important events
- recent failures / successes
- future memory if present

### E. Teacher interaction context

- most recent teacher interaction(s) relevant to this student
- what was said
- who said it
- whether it was public or private
- how the student is likely to interpret it

### F. Constraints

The prompt should clearly instruct the LLM that:

- the teacher’s words do not directly determine outcomes
- the student can accept, resist, misread, overreact to, or selectively absorb the message
- decisions must reflect the student’s personality and current state
- the output should represent a believable daily choice, not arbitrary omniscient optimization

## Desired output shape

The output should be structured enough to support both simulation and frontend explainability. At minimum, the generation step should yield:

- `decision`
- `teacher_effect_interpretation`
- optional short `state_shift_reasoning` summary for logging / event explanation

The internal simulation may still only persist the pieces it truly needs, but prompt output should make teacher influence legible.

## 6. State Update Logic

Teacher interactions should not just be appended as narrative. They need to participate in state evolution.

## Update approach

When a relevant teacher interaction is present, the student-update step should:

1. interpret the message through the student’s archetype and current soft state
2. derive directional effects on soft-state variables
3. apply bounded changes to those soft states
4. let the later decision and behavior logic consume the updated state

## Example patterns

- a supportive private talk may raise confidence and strategy clarity for one student
- a harsh public criticism may reduce confidence but increase discipline pressure for another
- the same teacher message may motivate one student and destabilize another

That variability is a core design feature, not a bug.

## 7. Frontend Display

The frontend must expose richer student state and teacher influence clearly.

## Student card

Student cards should add a compact “state strip” showing a small subset of soft states.

Recommended default states:

- motivation
- confidence
- strategy clarity

In simplified mode, show only the most critical 1-2 state cues.

In professional mode, show more detail or allow expansion.

## Student detail drawer

Add a dedicated `学生状态` section containing:

- motivation
- confidence
- stress response
- teacher trust
- strategy clarity
- fatigue
- discipline risk
- support need

This section should support both current values and recent trend views where available.

The drawer should also show:

- recent teacher interactions
- how the student interpreted them
- which state shifts followed

## Teacher panel

Add a dedicated teacher interaction panel to the frontend.

This panel supports:

- mode switch: `LLM 老师` / `用户老师`
- scope selection: `全班` / `小组` / `单个学生`
- teacher role selection
- target student selection
- text input for teacher message
- submit action to create a teacher interaction event

After submission, the panel should display:

- submitted message
- targets
- inferred intent/tone
- resulting interpretation summary when available

## Overview event card

The overview page should include a teacher-interaction event surface showing recent interventions:

- who spoke
- to whom
- what kind of intervention it was
- which students were most affected

## Replay detail

Replay should surface teacher interactions in historical context so a user can see:

- what teacher event happened that day
- what student state looked like then
- how decisions changed afterward

## 8. Safety and Control

## No direct data-edit semantics

The user teacher UI must never expose a “change score/state” input. Only natural-language teacher utterances and targeting controls are allowed.

## Bounded influence

Soft-state updates derived from teacher interaction should remain bounded so one message cannot explode the simulation unrealistically.

## Explainability requirement

Every teacher interaction that affects a student should be traceable to some visible explanation in logs, student detail, or event history.

## 9. Acceptance Criteria

### Prompt and simulation

- Student decision prompting includes richer soft state and recent teacher interactions.
- Teacher messages affect later student behavior through interpretation, not direct score mutation.
- Different students can respond differently to the same teacher message.

### Student state

- The simulation persists and updates richer student soft-state fields.
- These soft states participate in later decisions.

### Teacher system

- The frontend supports mixed teacher mode: user teacher and LLM teacher.
- User teacher supports class, group, and individual scope.
- Teacher interactions are stored as structured events.

### Frontend

- Student cards and drawers display richer student state.
- Frontend shows recent teacher interactions and effect summaries.
- Replay can surface teacher interaction context historically.

### Safety

- No teacher path directly edits score or directly sets final student numeric outcome by command.
- Influence remains indirect and explainable.

## Non-goals

- No full long-horizon teacher autonomy model in this iteration
- No multi-teacher politics / scheduling simulation
- No direct manual editing of student internal numeric state from the UI
- No requirement that all teacher interactions be beneficial; they may help, destabilize, or be ignored depending on student interpretation
