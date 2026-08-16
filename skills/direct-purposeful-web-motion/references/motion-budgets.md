# Motion budgets

Use these values as conservative starting points. Adjust for distance, density, input modality, product tone, exposure frequency, and measured device performance. Make the usable state immediate for repeated keyboard workflows; any remaining visual transition must not delay focus or action.

## Timing

| Motion | Starting range |
|---|---:|
| Press or toggle feedback | 80–160 ms |
| Hover decoration | 120–200 ms |
| Visible focus indicator | Immediate; secondary decoration at most 120 ms |
| Small component enter/exit | 160–280 ms |
| Drawer, dialog, or panel | 220–360 ms |
| Section reveal | 320–560 ms |
| Large route or storytelling transition | 400–700 ms, rarely |

Usually keep exits no slower than entrances so they do not obstruct the next task. Allow a slower or symmetric exit when spatial continuity, direct manipulation, or measured comprehension requires it. Keep task-critical feedback immediate even when a visual transition continues.

## Distance and blur

- Micro-feedback: 2–6 px equivalent travel.
- Component motion: 6–16 px.
- Section motion: 12–24 px; exceed this only for genuine spatial continuity.
- Scale: stay close to 1, commonly within 0.96–1.04 for UI.
- Blur: avoid by default; keep an occasional reveal at 3 px or less and measure low-end devices.

Do not combine large travel, scale, blur, and opacity on ordinary UI elements.

## Stagger

- Use 20–50 ms between related items.
- Keep the entire stagger under 200–300 ms.
- Reveal the actionable item without waiting for decorative siblings.
- Remove stagger from frequently repeated workflows.

## Concurrency

- Start with one foreground sequence and, when justified, one quiet ambient effect in the viewport. Permit independent local feedback to overlap when it does not compete for attention or resources.
- Pause decorative loops when a modal, task flow, or more important animation starts.
- Avoid multiple simultaneous videos, timers, timelines, or Canvas loops.
- Prefer event-driven updates over a permanent render loop.

## Easing

- Use a decelerating curve for entrances and direct manipulation settling.
- Usually use a shorter accelerating curve for exits; prefer symmetry, a spring, or another measured response when continuity or manipulation calls for it.
- Use linear timing only for continuous progress, rotation, or time representation.
- Keep related components on shared timing tokens.

Example starting tokens:

```css
:root {
  --motion-fast: 140ms;
  --motion-control: 200ms;
  --motion-component: 280ms;
  --motion-section: 480ms;
  --ease-out-ui: cubic-bezier(.2, .8, .2, 1);
  --ease-in-ui: cubic-bezier(.4, 0, 1, 1);
}
```

## Media and rendering

- Lazy-load video and Lottie near the viewport; do not preload decorative motion globally.
- Play at most one prominent media item per region on constrained viewports.
- Cap Canvas device-pixel ratio, commonly between 1.25 and 2 depending on cost.
- Set a pixel budget before allocating a full-viewport Canvas.
- Target roughly 24–36 fps for ambient Canvas; reserve 60 fps for direct manipulation that needs it.
- Resize only the active Canvas. Release inactive canvases to a minimal backing store when practical.
- Avoid persistent `will-change`; add it shortly before motion or let the browser promote naturally.

## Autoplay and loops

- Default to no autoplay for task content.
- Provide an explicit pause/resume control for persistent or automatically advancing content.
- Stop persistent decorative or costly loops when offscreen, hidden, reduced, data-saving, or manually paused; keep essential feedback available through an appropriate reduced variant.
- Do not use bouncing, pulsing, or attention loops around primary actions indefinitely.
- Replace reduced-motion loops with a meaningful static state.

## Flash safety

- Prefer no flashing or strobing. A pause control or reduced-motion branch does not repair content that can trigger a reaction before the user acts.
- Never exceed three flashes in any one-second period unless appropriate analysis verifies the effect below the current WCAG general and red-flash thresholds.
- Analyze authored animation, video, rapid contrast changes, explosions, saturated-red changes, and loop boundaries at the largest expected presentation. Use a suitable flash-analysis tool instead of visual judgment when a threshold could be approached.
- Treat a threshold failure or missing verification for potentially flashing content as a release blocker. See [WCAG 2.2 SC 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html).

## Warning signs

Reduce or remove motion when:

- the task waits for an entrance to finish;
- a transition cannot be interrupted safely;
- several elements compete for attention;
- the effect exists only to demonstrate an animation library;
- a hidden tab, offscreen section, or paused experience still consumes animation frames;
- reduced motion removes information instead of only motion;
- the implementation requires a large dependency for a local state change.
