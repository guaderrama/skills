---
name: direct-purposeful-web-motion
description: "Use when a website or web app needs new or revised interface motion, microinteractions, component or route transitions, scroll storytelling, gesture animation, autoplay interface or decorative media, Lottie or Canvas effects, motion-engine selection, or a focused review of changed animation code. Do not use for static visual redesign, general QA unrelated to motion, or unrelated functional bugs."
---

# Direct Purposeful Web Motion

Treat motion as behavior with a visual voice. Make it earn attention, fit the product, respond to the latest input, and stop when it is not wanted or visible.

## Keep the scope narrow

- Own motion direction, engine selection, implementation, and checks for the changed effects.
- Preserve the visual system. If the task also needs typography, composition, color, spacing, or static art direction and `design-polished-web-experiences` is available, load and apply that skill; otherwise keep those changes out of scope and state what remains.
- Always perform the motion-specific checks here. If exhaustive responsive, accessibility, visual, or performance acceptance is requested and `verify-responsive-web-quality` is available, also load and apply that skill; otherwise state the remaining acceptance work.
- Reuse the existing stack and tokens. Add a dependency only when a required capability is missing and the change is in scope.
- Review only motion when asked to review animation code. Do not turn a focused motion review into a general codebase audit.

## Follow the workflow

### 1. Inspect the motion context

Identify before proposing an effect:

- product tone and task density;
- expected frequency and input modality;
- current motion tokens, component conventions, and installed engines;
- whether the surface is functional, explanatory, or decorative;
- how the effect enters, exits, is interrupted, and is destroyed.

Do not prescribe exact framework APIs before inspecting the installed package and version.

### 2. Name purpose, frequency, and voice

Give each effect one primary purpose: feedback, continuity, orientation, hierarchy, progress, explanation, or delight.

Classify it as repeated expert use, frequent use, occasional use, or rare/first-time use. Define a motion voice such as operational, reassuring, expressive, or playful. Remove or reduce the effect when its purpose is unclear, its frequency makes it tiring, static styling communicates the state equally well, or it moves data the user is trying to read.

Treat input modality as part of the design. Keyboard-invoked expert actions should normally reach their usable state immediately; pointer or gesture motion may preserve spatial continuity when it does not delay focus or action.

### 3. Write a motion brief

Record this contract before non-trivial motion:

```text
Purpose:
Frequency and input modality:
Motion voice:
Trigger:
Target and changed properties:
Start and end state:
Timing, easing, and origin:
Interruption and reversal:
Reduced-motion replacement:
Start, pause, readiness, and stop conditions:
Cleanup owner:
```

Make new input win immediately. Do not queue cosmetic motion behind user actions.

Read [motion-craft.md](references/motion-craft.md) whenever timing, origin, sequencing, gesture physics, personality, or animation opportunity requires judgment.

### 4. Choose the smallest capable engine

Prefer no animation, CSS, then WAAPI. Escalate to an engine already in the stack or to GSAP, Lottie, or Canvas only for a capability the native path cannot express cleanly.

Read [engine-selection.md](references/engine-selection.md) whenever selecting or changing an engine.

### 5. Set a budget

Set duration, travel, scale, stagger, concurrency, media, and rendering limits before implementation. Tune them to frequency, distance, input modality, tone, and measured performance.

Read [motion-budgets.md](references/motion-budgets.md) for conservative starting points.

### 6. Implement control, readiness, and cleanup

- Prefer `transform` and `opacity`; animate layout only when continuity clearly justifies it.
- Keep content visible without JavaScript. Hide an enhanced start state only after its controller is ready.
- Initialize `window`, `document`, media queries, observers, and players inside a client lifecycle with a conservative server/prerender fallback.
- Preserve focus, semantics, input state, and the latest user intent.
- Before retargeting an in-flight visual, synchronize the durable model with the current visual state or use an engine that preserves continuity. Give each run an identity so stale completions cannot affect a newer run.
- Respect `prefers-reduced-motion` in CSS and JavaScript. Replace large travel, parallax, looping, and autoplay with a complete stable state.
- Do not create flashing or strobing content. If source media might flash, verify it against the current WCAG general and red-flash thresholds at its largest expected presentation; do not rely on a pause control or reduced motion to make unsafe content acceptable.
- Treat page visibility, effect visibility, `Save-Data`, readiness, and user pause as separate capabilities, not one global boolean.
- Provide pause/resume for persistent, looping, auto-advancing, or prolonged automatic motion. Keep brief one-time entrances free of unnecessary controls.
- Lazy-load costly media near the viewport. Keep the poster or stable frame until the target renderer proves that a useful frame is ready.
- Release animation handles, generations, abort controllers, observers, listeners, timers, players, media, and rendering resources during cleanup.
- Keep one owner per animated property and one scheduler per scene.

Read [implementation-patterns.md](references/implementation-patterns.md) for native, engine, media, gesture-lifecycle, and cleanup patterns.

### 7. Review the changed motion

Read [motion-review.md](references/motion-review.md) after implementing non-trivial motion or when the user requests a focused animation review. Fix blockers before reporting success. Mark feel-dependent judgments as checks to perform, not facts observed from code.

### 8. Verify in context

- Repeat frequent actions rapidly and confirm that the latest input wins without waiting.
- Test keyboard and pointer paths separately; focus must not wait for decoration.
- Interrupt gestures and transitions in both directions.
- Emulate reduced motion, `Save-Data`, hidden document, offscreen state, and user pause where applicable.
- Analyze any flashing source or effect with appropriate tooling, including its loop boundary and largest presentation.
- Verify poster-to-renderer readiness and teardown for Lottie, video, Canvas, or async assets.
- Inspect constrained viewport/device behavior for blur, large media, timelines, and render loops.
- Feel-check timing at normal speed, slowed down, and after repetition; use a real touch device for gesture physics.

Report the purpose, engine choice, motion tokens, rejected effects, verification performed, and remaining risks. Do not claim a visual or performance pass without observing it.

## References

- [motion-craft.md](references/motion-craft.md): frequency, personality, easing, origin, gestures, recipes, and feel checks.
- [engine-selection.md](references/engine-selection.md): CSS, WAAPI, Motion, GSAP, Lottie, and Canvas selection.
- [motion-budgets.md](references/motion-budgets.md): duration, distance, stagger, concurrency, and rendering budgets.
- [implementation-patterns.md](references/implementation-patterns.md): interruption, readiness, runtime gates, autoplay, keyboard, and cleanup.
- [motion-review.md](references/motion-review.md): severity, evidence, blockers, and focused review verdicts.
