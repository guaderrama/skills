# Focused motion review

Review the changed motion surface, not the entire product. Prefer deletion or simplification before tuning a weak effect.

## Review order

1. **Purpose and frequency:** Does the effect help feedback, continuity, orientation, hierarchy, progress, explanation, or rare delight? Is its intensity appropriate for repeated use and input modality?
2. **Usability:** Does content, focus, or the next action wait for decoration? Can the latest input interrupt or reverse it?
3. **Voice and physicality:** Do duration, easing, origin, travel, exit path, stagger, and spring behavior fit the product and source element?
4. **Accessibility and control:** Are reduced motion, pointer capability, keyboard/focus, autoplay, pause, and stable alternatives correct?
5. **Runtime and lifecycle:** Is there one owner per property, one scheduler per scene, no stale completion, no premature poster swap, and complete cleanup?
6. **Performance:** Are properties, payload, concurrency, offscreen behavior, hidden-document behavior, DPR/FPS, and `will-change` proportional to value?
7. **Evidence:** Which findings are visible in code/runtime, and which still require a feel or performance check?

## Severity

| Severity | Meaning |
| --- | --- |
| `blocker` | Delays or breaks the task; removes content/focus; ignores required user control; creates unsafe flashing; leaks persistent work; or lets stale async/animation ownership corrupt state |
| `major` | Clearly wrong purpose, frequency, easing/origin, interruptibility, accessibility, or measured performance with a concrete correction |
| `minor` | Local polish or consistency issue that does not compromise control or comprehension |
| `uncertain` | Code alone cannot establish the feel, renderer readiness, compatibility, or runtime cost; a named check is required |

## Automatic scrutiny

Treat these as evidence to inspect, not regex convictions:

- `transition: all`, large UI travel, `scale(0)`, persistent `will-change`, or layout properties animated per frame;
- a reveal that can hide unregistered dynamic content, remain hidden when focused/fragment-targeted/printed, or leave an invisible interactive subtree in keyboard navigation;
- `ease-in` on a response entrance, long routine UI durations, or repeated stagger;
- a trigger-anchored surface using an unrelated origin;
- keyframes or fixed queues on rapidly retargeted interactions;
- canceling an animation without sampling its current visual state;
- a shared handle whose old `finished` callback can mutate a newer run;
- animation state shared across component instances, or one element-wide handle that cancels an independent property channel;
- listener teardown whose event type or function identity differs from registration, including anonymous registration wrappers removed with another function;
- a `hidden`/`display:none` element opened in the same rendering turn without `@starting-style`, a discrete-transition strategy, or a rendered closed frame;
- hover-open and click-toggle handlers that make the click close the surface immediately after pointer entry;
- repeated reconciliation that restarts an already settled state or the same in-flight target merely because hover/click ownership metadata changed;
- hover motion without pointer gating or a meaningful focus state;
- a global reduced-motion override that breaks essential transitions or component state;
- browser globals or players created at module evaluation without an SSR/prerender-safe client lifecycle;
- autoplay, loops, video, Lottie, Canvas, or timers without scoped pause/offscreen/hidden/cleanup behavior;
- a pause control whose label or announcement reflects only user preference instead of actual playback, visibility, policy, readiness, or `play()` failure;
- content that flashes more than three times in one second, or any possible general/red-threshold flash that was not tested at its largest expected presentation and across loop boundaries;
- a poster hidden before a usable renderer frame is confirmed;
- an async load without abort or stale-generation protection during teardown.
- preloading and playback driven by the same expanded-`rootMargin` visibility signal, or repeated reconciliation that starts duplicate async loads.
- a player hidden behind a readiness promise that teardown cannot abort, time out, or destroy if the expected event never arrives;
- a live policy change that pauses costly media without defining whether a verified static frame or the poster remains visible and accurately announced;
- a throttled Canvas loop that passes wall-clock time without a bounded simulation delta after hidden/offscreen pauses;

## Output contract

For a code review, report only actionable findings:

| Severity | Location | Observed evidence | Required correction | Verification |
| --- | --- | --- | --- | --- |

Use `file:line` when files are available. Do not report a pass based only on reading a requested recipe; inspect the implementation or label it unverified.

Finish with one verdict:

- **Block:** one or more unresolved blockers.
- **Conditional pass:** no blocker, but named runtime, compatibility, performance, or feel checks remain.
- **Pass:** changed effects satisfy purpose, control, lifecycle, and observed checks.

Always finish the motion-specific review here. If the task also needs general visual design or exhaustive acceptance and the corresponding sibling skill is available, load and apply `design-polished-web-experiences` or `verify-responsive-web-quality`; otherwise label that work as out of scope or remaining rather than pretending it occurred.
