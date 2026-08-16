# Implementation patterns

Adapt these patterns to the existing codebase. Keep one runtime controller for shared motion gates and one owner per effect.

## Contents

- [Progressive CSS reveal](#progressive-css-reveal)
- [Retargetable WAAPI state transition](#retargetable-waapi-state-transition)
- [Gesture handoff and stale completions](#gesture-handoff-and-stale-completions)
- [Capability-based runtime policy](#capability-based-runtime-policy)
- [Autoplay control](#autoplay-control)
- [Keyboard shortcut ownership](#keyboard-shortcut-ownership)
- [Video](#video)
- [Motion JavaScript and framework adapters](#motion-javascript-and-framework-adapters)
- [GSAP](#gsap)
- [Lottie](#lottie)
- [Canvas](#canvas)
- [Cleanup ledger](#cleanup-ledger)

## Progressive CSS reveal

Keep content visible by default. Add the enhanced start state only after reveal logic is ready.

```css
[data-motion="reveal"] {
  opacity: 1;
  transform: none;
}

[data-motion="reveal"][data-motion-ready]:not(.is-visible) {
  opacity: 0;
  transform: translateY(12px);
}

[data-motion="reveal"][data-motion-ready].is-visible {
  opacity: 1;
  transform: none;
  transition:
    opacity var(--motion-section) var(--ease-out-ui),
    transform var(--motion-section) var(--ease-out-ui);
}

[data-motion="reveal"][data-motion-ready]:focus-within,
[data-motion="reveal"][data-motion-ready]:target {
  opacity: 1;
  transform: none;
  transition: none;
}

@media (prefers-reduced-motion: reduce) {
  [data-motion="reveal"][data-motion-ready] {
    opacity: 1;
    transform: none;
    transition: none;
  }
}

@media print {
  [data-motion="reveal"][data-motion-ready] {
    opacity: 1;
    transform: none;
    transition: none;
  }
}
```

Use an `IntersectionObserver` to add `is-visible`, then unobserve the element. Register each element with the observer before adding its own `data-motion-ready` attribute. Do that before the element's first paint; if initialization is already late, leave that element visible instead of hiding it retroactively. For dynamically inserted content, prepare and observe the disconnected node before insertion. Do not use one global readiness class that can hide unregistered descendants forever.

Prefer revealing non-interactive decoration around content that remains visible. If a reveal contains focusable descendants, its controller must reveal and unobserve it immediately on captured `focusin`, fragment targeting, or programmatic focus. Handle a fragment whose target is a descendant in JavaScript because `:target` only matches the target itself. Without that controller, do not hide an interactive subtree.

```js
function mountRevealSafety(root, observer) {
  const listeners = new AbortController();

  function reveal(element) {
    const item = element?.closest?.('[data-motion="reveal"][data-motion-ready]');
    if (!item || !root.contains(item)) return;
    item.classList.add("is-visible");
    observer.unobserve(item);
  }

  function onFocusIn(event) {
    reveal(event.composedPath()[0]);
  }

  function onHashChange() {
    let id = "";
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch {
      return;
    }
    if (id) reveal(document.getElementById(id));
  }

  root.addEventListener("focusin", onFocusIn, {
    capture: true,
    signal: listeners.signal,
  });
  window.addEventListener("hashchange", onHashChange, {
    signal: listeners.signal,
  });
  onHashChange();

  return () => listeners.abort();
}
```

When an element starts with `hidden` or `display: none`, removing that state and applying the open state in the same rendering turn may skip interpolation. Use `@starting-style` with the required discrete-transition support, or establish the rendered closed state before applying open on the next frame. Keep focus and usability independent from that visual delay.

## Retargetable WAAPI state transition

Sample the current rendered value before canceling the previous handle. Then apply the new final state to the DOM or application state so the animation is only a temporary visual layer. Do not use `fill` as a substitute for durable state.

```js
const motionChannels = new WeakMap();

function channelsFor(element) {
  let channels = motionChannels.get(element);
  if (!channels) {
    channels = new Map();
    motionChannels.set(element, channels);
  }
  return channels;
}

function animateToState(
  element,
  channel,
  {
    targetKey,
    readVisualState,
    applyFinalState,
    buildKeyframes,
    options = {},
  },
) {
  const channels = channelsFor(element);
  const previous = channels.get(channel);
  if (previous?.targetKey === targetKey) return previous.animation;

  const from = readVisualState(element); // sample while the old effect still owns pixels
  previous?.animation?.cancel();
  const to = applyFinalState(element); // commit the durable target
  const animation = element.animate(buildKeyframes(from, to), {
    duration: 240,
    easing: "cubic-bezier(.2,.8,.2,1)",
    ...options,
  });
  const owner = { targetKey, animation };
  channels.set(channel, owner);
  animation.finished
    .catch(() => {})
    .finally(() => {
      if (channels.get(channel) === owner) {
        animation.cancel();
        owner.animation = null; // retain the settled target for idempotence
      }
    });
  return animation;
}

function cancelStateAnimation(element, channel) {
  const channels = motionChannels.get(element);
  channels?.get(channel)?.animation?.cancel();
  channels?.delete(channel);
  if (channels?.size === 0) motionChannels.delete(element);
}
```

Use a stable `targetKey` and a channel naming the owned property group, such as `"popover-visibility"`; independent channels on the same element must not cancel one another. Make `readVisualState` derive computed or engine-rendered values, not the old durable target. Call `cancelStateAnimation` with the same channel during teardown. If persistent fill is genuinely required, retain and clean that handle explicitly. Reverse only when the keyframes and state model make reversal predictable.

## Gesture handoff and stale completions

For direct manipulation, sample the rendered position before canceling an in-flight settle. The durable model may already contain the old target and is not a safe handoff point.

```js
function createYSettler(motionLayer) {
  let generation = 0;
  let activeAnimation = null;
  let desiredTarget = null;
  const originalTransform = motionLayer.style.transform;

  function renderedY() {
    const transform = getComputedStyle(motionLayer).transform;
    return transform === "none" ? 0 : new DOMMatrix(transform).m42;
  }

  function takeVisualControl() {
    const currentY = renderedY(); // sample before cancel
    generation += 1;
    activeAnimation?.cancel();
    activeAnimation = null;
    desiredTarget = null;
    motionLayer.style.transform = `translate3d(0, ${currentY}px, 0)`;
    return currentY;
  }

  function settleY(targetY, options) {
    if (
      desiredTarget === targetY &&
      (activeAnimation || Math.abs(renderedY() - targetY) < 0.5)
    ) return activeAnimation;

    const fromY = takeVisualControl();
    const owner = ++generation;
    desiredTarget = targetY;
    motionLayer.style.transform = `translate3d(0, ${targetY}px, 0)`;

    const animation = motionLayer.animate(
      [
        { transform: `translate3d(0, ${fromY}px, 0)` },
        { transform: `translate3d(0, ${targetY}px, 0)` },
      ],
      options,
    );
    activeAnimation = animation;

    animation.finished.catch(() => {}).finally(() => {
      if (owner !== generation || activeAnimation !== animation) return;
      animation.cancel();
      activeAnimation = null;
    });
    return animation;
  }

  function destroy() {
    generation += 1;
    activeAnimation?.cancel();
    activeAnimation = null;
    desiredTarget = null;
    motionLayer.style.transform = originalTransform;
  }

  return { renderedY, takeVisualControl, settleY, destroy };
}
```

Create one settler per component instance. Pass a dedicated motion wrapper whose `transform` this controller owns exclusively; keep scale, rotation, and unrelated transforms on other layers or independent properties. Use an equivalent engine API when it can preserve velocity. Keep the same invariants: one primary pointer, one active owner, current visual state captured before cancellation, obsolete callbacks ignored, bounded travel, and exact teardown for `pointercancel`, `lostpointercapture`, listeners, RAF, and handles.

## Capability-based runtime policy

Share environment signals, then answer separate questions for separate effects. Keep viewport visibility and manual pause state local to each scene or component.

```js
function createMotionPolicy() {
  if (typeof window === "undefined" || typeof document === "undefined") {
    return {
      isClient: false,
      pageVisible: () => false,
      useReducedTravel: () => true,
      allowCostlyMedia: () => false,
      allowAutomaticMotion: () => false,
      subscribe: () => () => {},
      destroy() {},
    };
  }

  const page = window.document;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const connection = window.navigator.connection;
  const subscribers = new Set();

  function notify() {
    for (const subscriber of subscribers) subscriber();
  }

  page.addEventListener("visibilitychange", notify);
  reduceMotion.addEventListener("change", notify);
  connection?.addEventListener?.("change", notify);

  return {
    isClient: true,
    pageVisible: () => !page.hidden,
    useReducedTravel: () => reduceMotion.matches,
    allowCostlyMedia: () =>
      !page.hidden && !reduceMotion.matches && !connection?.saveData,
    allowAutomaticMotion: ({ effectVisible, pausedByUser }) =>
      !page.hidden &&
      effectVisible &&
      !pausedByUser &&
      !reduceMotion.matches &&
      !connection?.saveData,
    subscribe(subscriber) {
      subscribers.add(subscriber);
      return () => subscribers.delete(subscriber);
    },
    destroy() {
      page.removeEventListener("visibilitychange", notify);
      reduceMotion.removeEventListener("change", notify);
      connection?.removeEventListener?.("change", notify);
      subscribers.clear();
    },
  };
}
```

Create this policy inside a client lifecycle, not at module evaluation. Its conservative server branch prevents DOM access during SSR or prerender; the component owner must call `destroy()` on unmount.

Use this policy deliberately:

- Essential button or input feedback still runs, using a reduced variant when requested.
- `IntersectionObserver` updates visibility for its own effect, not one global `inView` value.
- Keep load proximity and playback visibility separate. An observer with an expanded `rootMargin` can answer “near enough to load” but cannot prove that the effect is inside the actual viewport and eligible to play.
- `visibilitychange` handles hidden documents.
- The media-query `change` event selects a reduced variant live.
- The connection `change` event reconsiders costly fetches and decorative autoplay when supported.
- A pause button updates only the automatic motion within its declared scope.

Make `reconcile()` idempotent: repeated calls must not create duplicate timers, observers, players, or RAF loops.
For stateful UI, also no-op when the desired state is already settled or is the current in-flight target. A change in ownership metadata such as hover versus click pinning must not restart the same transition.

## Autoplay control

Use a real button. This example uses a changing action label without `aria-pressed`, plus a separately announced state. Do not combine a changing Pause/Resume name with toggle-button semantics.

```html
<div data-motion-control hidden>
  <button type="button" data-motion-toggle disabled>
    Automatic motion unavailable
  </button>
  <span data-motion-status aria-live="polite">Static state shown.</span>
</div>
```

```js
function mountAutoplayControl(
  root,
  { applyPolicy, subscribePolicy = () => () => {} },
) {
  const toggle = root.querySelector("[data-motion-toggle]");
  const status = root.querySelector("[data-motion-status]");
  let pausedByUser = false;

  function sync() {
    // Idempotently starts/pauses the effect and returns its effective state.
    const effective = applyPolicy({ pausedByUser });
    root.hidden = false;
    toggle.disabled = effective === "blocked";
    toggle.textContent = effective === "blocked"
      ? "Automatic motion unavailable"
      : pausedByUser
        ? "Resume automatic motion"
        : "Pause automatic motion";
    status.textContent = {
      playing: "Automatic motion is playing.",
      waiting: "Automatic motion will play when visible and allowed.",
      paused: "Automatic motion is paused.",
      blocked: "Static state shown. Automatic motion is unavailable.",
    }[effective];
  }

  function onToggle() {
    pausedByUser = !pausedByUser;
    sync();
  }

  toggle.addEventListener("click", onToggle);
  const unsubscribe = subscribePolicy(sync);
  sync();

  return {
    sync,
    destroy() {
      unsubscribe();
      toggle.removeEventListener("click", onToggle);
    },
  };
}
```

`applyPolicy` must derive `playing`, `waiting`, `paused`, or `blocked` from the full effect state: user preference, actual viewport, page visibility, reduced motion, `Save-Data`, renderer readiness, and the result of `play()`. Effect-local observer changes call `sync()`; shared policy changes use `subscribePolicy`. Do not announce playback merely because the user has not pressed Pause.

Keep the control reachable before or next to the moving region. Do not rely only on hover to pause. Preserve the user's choice for the relevant session when the product has a preference mechanism.

## Keyboard shortcut ownership

Never let page-level navigation steal keys from controls, widgets, or Shadow DOM descendants. Give the shortcut to an explicit, focusable navigation owner and run it only when that exact owner originated the event. Prefer this positive ownership rule to an ever-growing blacklist of interactive roles.

```js
function mountNavigationHotkeys(navigationOwner, movePage) {
  const listeners = new AbortController();
  const handledKeys = new Set(["PageUp", "PageDown"]);

  function onKeyDown(event) {
    const origin = event.composedPath()[0];
    if (
      origin !== navigationOwner ||
      event.defaultPrevented ||
      event.isComposing ||
      event.altKey || event.ctrlKey || event.metaKey ||
      event.shiftKey ||
      !handledKeys.has(event.key)
    ) return;

    event.preventDefault();
    movePage(event.key);
  }

  navigationOwner.addEventListener("keydown", onKeyDown, {
    signal: listeners.signal,
  });
  return () => listeners.abort();
}
```

Make the owner a native control when possible; otherwise give it appropriate semantics, an accessible name, visible focus, and `tabindex="0"`. If children need navigation keys, opt each owning child in explicitly and document its full interaction pattern. Adjust the handled key and modifier set only when the interaction documents it. Do not blur the active control during navigation. Follow established tab, carousel, grid, and tree keyboard patterns instead of layering page shortcuts over them.

## Video

- Keep `preload="none"` or metadata-only for decorative media until it nears the viewport.
- Assign the source only when loading is allowed.
- Call `pause()` when blocked or offscreen.
- On constrained layouts, play only the most visible video.
- Keep controls for meaningful video; use a separate pause-all control for silent decorative demos.
- Remove sources only when the reload cost is preferable to retained memory and the user's position is not meaningful.
- Analyze any rapid contrast or saturated-red flashes in authored video at its largest expected presentation; a pause control does not excuse unsafe source content.

## Motion JavaScript and framework adapters

Use Motion only when it is already part of the stack and layout, presence, gesture, or declarative orchestration materially simplifies the implementation. Detect the installed package, version, and adapter before using its API.

- In vanilla projects already using Motion, use its JavaScript animation and gesture APIs without introducing React.
- In React, Vue, or another supported adapter, drive animation from component state and follow that adapter's lifecycle.
- Give exits a stable lifecycle and prevent duplicate mounts.
- Preserve focus across presence changes.
- Map reduced motion to opacity or an immediate state change, not a shorter version of large travel.
- Cancel async work and animation controls during cleanup.

Do not wrap every element in an animation component.

## GSAP

Use GSAP for genuinely coordinated timelines or specialist scroll/SVG behavior.

- Scope timelines to the component or route.
- Build a reduced-motion branch before the full timeline.
- Kill timelines, tweens, and scroll triggers during cleanup.
- Refresh measurements only after layout is stable.
- Avoid pinning ordinary reading content or tying essential navigation to scroll progress.
- Keep CSS in control of ordinary hover, focus, and disabled states.

## Lottie

- Treat the animation file as an external artifact with a version and source.
- Display a useful poster or first frame before the player loads. Keep it until the target renderer emits its readiness signal and a useful frame has actually rendered; renderer events differ, so test the deployed player rather than assuming one event name is portable.
- Initialize near the viewport; pause offscreen and when hidden.
- Disable automatic download and autoplay under reduced motion or `Save-Data`; an explicit user play action may use a separately designed path.
- Reconcile live changes to reduced motion, connection policy, page visibility, effect visibility, and user pause without creating duplicate players.
- Guard async creation with one loading promise/state. Repeated idempotent reconciliation must reuse the desired in-flight load rather than aborting and restarting it.
- Use separate near-viewport and actual-viewport signals when preloading. Never derive autoplay eligibility from an observer whose `rootMargin` intentionally extends beyond the viewport.
- Give each async import/fetch/player creation a generation identity. Use an `AbortController` for owned fetches and ignore every late result whose generation is stale or whose component is disposed.
- Keep a pending player instance reachable during readiness. A readiness wait needs an abort, timeout, or disposable listener path so teardown can destroy the instance even if its expected event never arrives.
- When live policy revokes automatic motion, deliberately choose and verify a stable rendered frame or restore the poster. Keep the visible state and the pause/resume control's announced state consistent.
- Remove player event listeners, abort pending work, destroy the player, and clear renderer DOM during teardown.
- Keep text, controls, and essential meaning in semantic DOM rather than inside the animation.
- Analyze possible flashes across the artifact's loop boundary and at its largest expected presentation.

## Canvas

Use one scheduler and render only the active scene.

```js
let frameId = 0;
let lastPresented = 0;
let lastSimulation = 0;
const frameInterval = 1000 / 30;
const maxDelta = 50;

function schedule() {
  if (!frameId && canRender()) frameId = requestAnimationFrame(frame);
}

function frame(now) {
  frameId = 0;
  if (!canRender()) {
    lastPresented = 0;
    lastSimulation = 0;
    return;
  }
  if (!lastPresented || now - lastPresented >= frameInterval) {
    const deltaMs = lastSimulation
      ? Math.min(now - lastSimulation, maxDelta)
      : frameInterval;
    lastPresented = now;
    lastSimulation = now;
    draw({ now, deltaMs });
  }
  schedule();
}

function stop() {
  if (frameId) cancelAnimationFrame(frameId);
  frameId = 0;
  lastPresented = 0;
  lastSimulation = 0;
}
```

Define `canRender()` for this scene with `motionPolicy.allowAutomaticMotion({ effectVisible, pausedByUser })`. Do not share another scene's `effectVisible` or pause state.

- Keep semantic content outside Canvas and mark decorative canvases `aria-hidden="true"`.
- Cap DPR and total backing-store pixels.
- Use delta time and clamp long gaps.
- Handle `ResizeObserver` through one queued resize, not per-frame measurement.
- Replace motion with a static render when blocked.
- Shrink or release inactive backing stores when memory matters.

## Cleanup ledger

Track and release all resources created by the effect:

- animation handles and timelines;
- RAF ids, intervals, and timeouts;
- observers and media-query listeners;
- document and window listeners;
- video or Lottie players;
- Canvas backing stores and rendering state;
- temporary `will-change`, classes, and inline styles.

Treat missing cleanup as an implementation defect, even when the effect appears correct in a single visit.
