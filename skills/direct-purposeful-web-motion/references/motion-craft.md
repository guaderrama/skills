# Motion craft

Use this reference to turn a valid motion purpose into an effect that fits its frequency, input modality, and product voice. Reuse project tokens first; the values below are starting points when none exist.

## Contents

1. Frequency and modality
2. Motion voice
3. Craft decisions
4. Gestures and interruption
5. Interaction contracts
6. Feel checks

## Frequency and modality

| Exposure | Default posture | Typical visual budget |
| --- | --- | --- |
| Repeated expert action | Immediate usable state; decoration usually absent | 0–120ms, 0–4px |
| Frequent task action | Quiet feedback; never serialize the workflow | 80–200ms, 2–8px |
| Occasional component | Continuity and orientation may be visible | 160–320ms, 6–16px |
| Rare, onboarding, or storytelling | One deliberate expressive beat | 320–700ms, 12–24px |

Treat frequency as a product estimate, not telemetry unless measured. When uncertainty could change the design, state it and choose the quieter tier.

- Make keyboard-invoked expert surfaces usable and focused immediately. If a visual transition remains, run it around the already-usable state.
- Let pointer motion acknowledge direct manipulation without delaying click results.
- Preserve velocity and spatial continuity for drag, swipe, and reversible gestures.
- Remove repeated entrances from tables, filters, navigation, and real-time data.

## Motion voice

Choose one dominant voice for the surface:

| Voice | Suitable contexts | Ingredients | Avoid |
| --- | --- | --- | --- |
| Operational | dashboards, editors, admin tools | short travel, crisp deceleration, state continuity | ambient loops, repeated stagger, bounce |
| Reassuring | commerce, booking, forms, services | clear feedback, calm exits, visible progress | surprise, playful error motion, delayed controls |
| Expressive | marketing, onboarding, editorial stories | staged hierarchy, one hero effect, restrained depth | animating every section, hiding CTA/copy |
| Playful | creative tools, celebrations, rare delight | small overshoot, spring, characterful secondary motion | bounce on routine tasks, uncontrolled loops |

Use the product's existing motion language when it is coherent. Create shared tokens rather than one-off curves when two or more related effects need the same voice.

## Craft decisions

### Easing and timing

- Use a decisive decelerating curve for an element entering or responding to input. If no token exists, start near `cubic-bezier(.2,.8,.2,1)`.
- Use a shorter accelerating exit when removal should clear the task quickly. If no token exists, start near `cubic-bezier(.4,0,1,1)`.
- Use ease-in-out or a spring for an element already visible that moves between meaningful positions.
- Use linear timing only when progress or continuous rotation represents constant time.
- Keep exits no slower than entrances unless direct manipulation or spatial continuity requires symmetry.
- Increase duration with distance and visual mass, then reduce it as frequency rises.

### Origin, scale, and continuity

- Derive `transform-origin` from the actual anchor geometry or positioning-library variable. A side-based fallback must also respect alignment; `top center` is not correct for every bottom-side popover.
- Start ordinary UI scale near its final size, commonly `0.96–0.99`, and pair it with opacity. Never make functional content emerge from `scale(0)`.
- Exit toward the same spatial source unless dismissal direction or navigation history communicates a different destination.
- Keep modals centered unless they are intentionally attached to a source element.
- Avoid combining large travel, scale, blur, rotation, and opacity on the same ordinary UI entrance.

### Hover, stagger, and effects

- Gate hover motion with `(hover: hover) and (pointer: fine)`. Provide a stable `:focus-visible` state; do not make focus replay decorative hover motion.
- Use stagger to explain reading order. Keep actions usable before decorative siblings finish and remove stagger from repeated workflows.
- Use blur only to bridge a genuinely awkward visual substitution, generally at a few pixels and after device testing. Never blur information the user is reading.
- Use clip-path or masks when they express reveal direction and remain cheaper/clearer than extra DOM or a specialist engine.

## Gestures and interruption

Treat the visual position, durable state, and active animation handle as three separate things.

1. Capture one primary pointer and ignore later pointers until release.
2. On new input, sample the current visual position before canceling the active animation; then update the durable model to that position.
3. Give every animation or async load a generation/identity. A completion mutates state only if it still owns the effect.
4. Calculate release intent from recent velocity plus bounded progress. Let reversal near release override an earlier fast movement.
5. Apply resistance beyond boundaries; do not permit unbounded travel.
6. Prefer a spring when the engine can preserve velocity across retargeting. Use a duration curve when the transition is discrete and predictable.
7. Handle `pointercancel`, `lostpointercapture`, resize, route teardown, and reduced-motion changes.
8. Remove the exact listener functions added; anonymous wrappers require stored references.

Do not call an interaction interruptible merely because `cancel()` exists. Verify that canceling does not snap to a stale durable target and that an old `finished` callback cannot cancel or complete a newer run.

Before handoff, make a listener ledger: every `addEventListener(type, handler)` must have the same `type` and handler identity in teardown. `addEventListener("pointercancel", event => finish(event, true))` cannot be removed with `removeEventListener("pointercancel", finish)`.

## Interaction contracts

| Surface | Default motion | Interruption and exit | Reduced motion |
| --- | --- | --- | --- |
| Press/tap | 80–140ms, 2–3% scale or equivalent state feedback | Release retargets immediately | color/contrast or immediate state |
| Tooltip/popover | 120–220ms, small opacity/scale/travel from real anchor | rapid toggle reverses; exit shorter | immediate or opacity-only |
| Modal/drawer | 200–360ms based on distance; focus usable immediately | new close/open or drag owns current visual position | immediate state or short opacity |
| Toast/list item | short transition from its insertion/removal edge | repeated events retarget; no keyframe restart | immediate or opacity-only |
| Tabs/layout | preserve the selected element's spatial identity | latest selection wins; content never waits for indicator | immediate indicator/content |
| Scroll reveal | once, modest distance, content visible without enhancement | unobserve after reveal; no essential scroll choreography | stable visible state |
| Drag/swipe dismiss | direct pointer mapping plus bounded resistance | recent velocity and current progress decide; spring may preserve velocity | direct manipulation remains; settling may be immediate |
| Expressive hero | one primary sequence and at most one quiet ambient layer | CTA/copy usable first; ambient layer pausable and gated | complete static composition/poster |

For a popover enhanced by both hover and click, define modality arbitration instead of letting both blindly toggle one boolean. A pointer entering must not make the following click close a surface the user intended to open. Keep click/keyboard as the durable control unless the product explicitly specifies hover-owned state.

## Feel checks

- Repeat frequent actions 20 times. Reduce motion if it becomes the object of attention.
- Play the effect at normal speed and 2–5× slower; inspect origin, overlap, and the frame where direction changes.
- Test rapid reverse input, not only a clean start-to-finish demonstration.
- Test pointer, keyboard, and touch separately. Use a real touch device for velocity and boundary resistance.
- Compare against adjacent product motion, not an isolated demo.
- If taste remains uncertain, label the decision `feel-check required` and describe the exact comparison to observe. Do not convert preference into a fabricated fact.
