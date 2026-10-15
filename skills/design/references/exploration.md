# Exploration

Use this reference when the visual direction is open. Exploration changes the design workspace, never production code, until the user explicitly selects a direction or explicitly asks to implement directly.

## Establish comparability

Freeze a shared fixture before concept generation:

- the same required content, actions, data, and behavior;
- one representative screen or flow for a multi-screen product;
- the same narrow, intermediate, and wide viewport assumptions;
- the same Product Truth, Brand Lock, accessibility invariants, and platform constraints;
- the same content edge cases when they affect structure.

Directions are not comparable if one hides hard content or uses a more favorable viewport.

## Explore broadly, present narrowly

1. Generate **six to ten internal concepts** spanning structure, density, hierarchy, disclosure, interaction, and responsive behavior.
2. Run a rejection pass. Discard concepts that are generic, redundant, inaccessible, infeasible, off-brand, or incompatible with required behavior.
3. Select the strongest **three** by default. Present fewer only when the user requests fewer or constraints make three materially wasteful; state why.
4. Give each presented direction a name, thesis, structure, visual language, subject-derived signature move, avoided cliché, best-fit context, and tradeoff.
5. Make the decision visible with the smallest appropriate visual representation. For UI, HTML/SVG is primary; raster imagery is supplemental.

## Structural difference threshold

Presented directions must differ on at least **three** axes:

- information architecture;
- dominant focal point;
- navigation or disclosure model;
- density and rhythm;
- grid and composition;
- type hierarchy;
- imagery or graphic strategy;
- interaction model;
- responsive transformation.

Palette, font, radius, shadow, texture, or effect changes alone do not create a new direction. If two concepts reduce to the same grayscale structure, merge or replace one.

## Rejection pass

For each internal concept, ask whether it derives from Product Truth, preserves Brand Lock, expresses a real structural thesis, survives actual content, remains accessible, fits the stack, and avoids ungrounded AI-design tropes. Record the short rejection reason; do not present rejected concepts as filler.

## Present and stop

Show A, B, and C together when possible, with identical content and viewport labels. Accompany each visual with its thesis and tradeoff; do not depend on text embedded in a generated image. Then stop before production edits and request one of:

- select one direction;
- combine named elements;
- revise a specific variable;
- run another exploration round;
- reject all directions.

A preview, comment, or favorable reaction is not selection unless it unambiguously chooses a source of truth.

## Selection and remix loop

When one direction is selected, record its ID, revision, thesis, invariants, and source paths. For a remix, restate the combined thesis, identify which named element comes from which direction, list unchanged invariants, and show a consolidated revision before implementation. When feedback is precise, change one variable at a time and preserve everything else.

Only after explicit selection should handoff produce the Design Implementation Contract. Implementation is a separate authorization even when selection is complete.
