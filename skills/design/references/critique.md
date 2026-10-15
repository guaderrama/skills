# Critique and professional review

Critique is read-only by default. Inspect the real artifact and rendered states, separate evidence from interpretation, and prioritize decisions rather than rewriting the design. Do not mutate files unless the user asks for fixes.

## Layered critique

Review in this order:

1. **Two-second impression:** what dominates, what the screen appears to do, and whether the primary action is visible.
2. **Task clarity:** whether the user can recognize, start, and recover from the main job.
3. **Hierarchy:** reading order, grouping, density, emphasis, and disclosure.
4. **System consistency:** tokens, components, anatomy, vocabulary, states, and exceptions.
5. **Brand fit:** alignment with Brand Lock and subject-specific signals.
6. **Distinctiveness:** intentional product character versus generic defaults.
7. **Completeness:** interaction states, content extremes, and responsive transformations.
8. **Accessibility:** semantics, keyboard, focus, contrast, non-color meaning, motion, names, and recovery.
9. **Feasibility:** fit with the stack, stage, data, performance, and implementation constraints.

Do not let aesthetic preference obscure behavior, safety, accessibility, or required content.

## Finding schema

Each actionable finding contains:

- **Evidence:** exact element, state, route, viewport, content case, or observed behavior.
- **Impact:** consequence for the user's task, comprehension, trust, accessibility, brand, or implementation.
- **Severity:** `critical`, `high`, `medium`, or `low`, calibrated to actual harm and frequency.
- **Recommendation:** concrete change, intended outcome, and invariant to preserve.

Mark an item **Unverified** when the needed state or environment was unavailable. Distinguish defect, inconsistency, open decision, and subjective preference. Group repeated symptoms under one system-level cause.

## UX copy

Use the audience's vocabulary and name controls by recognizable outcomes. Check consistency from trigger through progress, confirmation, error, and recovery. Ensure empty and error states provide a next step. Do not invent product policy or alter behavior through copy without approval.

## Research

Separate observations, participant language, interpretation, themes, contradictions, needs, opportunities, and confidence. Never invent participants, quotes, findings, or certainty. State sample and evidence limitations before recommendations.

## Handoff review

Check that the Design Implementation Contract closes visual decisions without hiding open product questions. Require source-of-truth links, responsive transformations, content limits, component reuse, affected states, accessibility invariants, behavioral invariants, allowed deviations, and observable acceptance criteria.

Finish with the strongest two or three findings first, followed by system patterns, lower-severity polish, evidence gaps, and the smallest useful next decision. A critique response does not imply fix authorization.
