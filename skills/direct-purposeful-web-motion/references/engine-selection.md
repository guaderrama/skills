# Engine selection

Choose the least powerful engine that expresses the required behavior cleanly. Reuse the application's current stack. Add a new engine only when its capability is genuinely necessary and the dependency change is within the requested scope and project policy.

## Decision order

1. **Use no animation** when the purpose is unclear or a static state change is equally understandable.
2. **Use CSS** for hover, focus, disclosure, simple enter/exit states, keyframes, and reduced-motion fallbacks.
3. **Use WAAPI** when native motion needs programmatic play, cancel, reverse, sequencing, or per-instance control.
4. **Use an existing application engine** only when its JavaScript or framework API solves a real orchestration problem in that stack.
5. **Use a specialist renderer** only when the artifact or scene requires it.

## Selection matrix

| Engine | Choose it for | Avoid it when | Required guardrails |
|---|---|---|---|
| CSS | Two-state transitions, short keyframes, hover/focus, simple reveals | Logic needs cancellation across many elements or dynamic sequencing | Scope selectors; keep base content visible; add reduced-motion rules |
| WAAPI | Native programmatic control, reversible interactions, small timelines | A CSS class change is sufficient | Track handles; cancel/replace; clean up on removal |
| Motion | An existing Motion installation needing layout, presence, gestures, or declarative orchestration through its JavaScript or framework API | A simple CSS transition, or adding the package only for one effect | Detect the installed package and adapter; preserve focus; replace large travel for reduced motion |
| GSAP | Complex coordinated timelines, SVG choreography, or scroll scenes with multiple dependent targets | Simple UI feedback, ordinary reveals, or a single transform | Scope contexts; kill timelines and triggers; gate scroll effects; justify payload |
| Lottie | A supplied vector animation artifact whose authored shapes and timing must be preserved | Basic icon state, text, DOM layout, or an effect easier to build in CSS | Lazy-load; pause offscreen; provide a static frame; destroy the player |
| Canvas | Many dynamic primitives, particles, procedural fields, or rendering that would create excessive DOM | A handful of DOM elements or content that must remain semantic | Keep semantics in DOM; cap DPR/pixels/FPS; render one active scene; stop and release offscreen |

## Escalation test

Before escalating beyond CSS or WAAPI, answer all of these:

- What exact required capability is missing from the native path?
- Is the candidate already installed and consistent with the application architecture?
- Can it pause, cancel, reverse, and clean up predictably?
- Can reduced motion produce a complete static experience?
- Can offscreen and hidden-document work be stopped?
- Is the payload and runtime cost proportional to the effect's product value?

Do not escalate when any answer is missing.

## Common choices

- Toggle, tooltip, menu, button feedback: CSS.
- Interruptible drawer or disclosure without a framework engine: WAAPI or CSS classes.
- Shared-layout, presence, or gesture transition in a project already using Motion: use its installed JavaScript or framework API.
- Multi-part marketing sequence with dependent timing: GSAP only if CSS/WAAPI becomes brittle.
- Designer-delivered vector illustration: Lottie.
- Responsive procedural background with hundreds of points: Canvas with a static fallback.

## Mixing engines

- Assign one owner to each animated property.
- Keep native CSS for local control states even when a specialist engine owns a larger sequence.
- Do not animate the same transform through CSS and JavaScript simultaneously.
- Share one policy for page visibility, reduced motion, data saving, and cleanup, but keep visibility and user-pause state scoped to the effect they control. Do not collapse distinct capabilities into one global allow/deny flag.
