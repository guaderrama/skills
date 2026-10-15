# Design Implementation Contract

Create this contract before production edits when any pre-production contract trigger exists: explicit selection of a direction, an explicit request to implement directly, or the already specified result of a bounded correction. Selection triggers the contract, not authorization for production implementation; that authorization remains separate. For direct implementation or a bounded correction, record the user's specified outcome as the source of truth; do not invent a selected direction or reopen exploration. It is the shared public interface between design intent and implementation. Use observable language; avoid values that exist only in a screenshot.

## Required fields

1. Contract trigger; for a selection, its approved direction ID, revision, name, and thesis; otherwise, the user-specified direct or bounded outcome.
2. Source-of-truth references and their representation/editability labels.
3. Product Truth and Brand Lock, including evidence, inference, and unknowns.
4. Structure, reading order, information hierarchy, and disclosure model.
5. Typography roles, scale, line length, weight, and fallback behavior.
6. Semantic color roles, contrast obligations, and protected brand treatments.
7. Spacing, grid, density, shape, border, and elevation rules.
8. Component anatomy, reuse decisions, variants, and states.
9. Required content, vocabulary, data shapes, and length or missing-data limits.
10. Interaction, feedback, loading, empty, success, warning, error, disabled, hover, focus, active, and selected states that apply.
11. Responsive breakpoints and structural transformations—not only target widths.
12. Assets, licenses, crops, alternative text, and image treatment.
13. Motion purpose, frequency, timing role, and reduced-motion behavior.
14. Accessibility invariants and keyboard/semantic expectations.
15. Behavioral invariants that the design must not change.
16. Allowed implementation deviations and their decision owner.
17. Observable acceptance criteria and planned Verification Evidence.
18. Open questions, blocked inputs, and explicit exclusions.

## Faithful implementation rule

During faithful work, treat the contract as the approved design. Reuse the existing stack, components, tokens, assets, content model, and behavior. Engineering may choose internal structure while observable output remains within acceptance criteria. Do not add a new aesthetic thesis, substitute a generic system, or reopen selection.

When an implementation constraint requires a deviation, classify it:

- **Equivalent:** different internal technique, same observed contract; proceed and report.
- **Allowed:** explicitly listed deviation; proceed within its bound and report.
- **Thesis-preserving adaptation:** necessary for behavior, accessibility, content, or platform; document before proceeding.
- **Thesis-changing:** alters hierarchy, signature move, interaction model, brand treatment, or principal tradeoff; stop for a user checkpoint.

## Example: operations dashboard

```text
Approved direction: B / rev-03 / “Signal Lane”
Thesis: Treat the dashboard as a live operating queue, not a card gallery.
Sources: artboards/b.html (live visual artboard), design-manifest.json
Product Truth: Dispatch lead scans exceptions, assigns one, confirms resolution.
Brand Lock: Existing ink/safety-orange semantic tokens and installed grotesk; no gradients.
Structure: Persistent queue at left, active case in main pane, audit rail on wide screens.
Typography: Existing body roles; tabular numerals for age and counts; 68ch detail limit.
Color: Orange means action required only; status also uses icon and text.
Spacing/shape: Existing 4px scale; square queue rows; current system radius on dialogs only.
Components: Reuse table, badge, drawer, button, and alert; add semantic `queue-row--urgent` variant.
Content limits: 18–72 character titles; missing owner; 1–999 count; multi-line location.
States: Default, hover, keyboard focus, selected, assigning, success, conflict, empty queue.
Responsive: <720px queue→detail navigation; 720–1120px audit becomes drawer; >1120px three panes.
Assets/motion: Existing icons; 160ms selection transition, removed under reduced motion.
Accessibility: DOM order follows queue→detail→audit; focus returns to assigned row; AA contrast.
Behavioral invariants: Assignment permissions, optimistic-lock conflict, and audit order unchanged.
Allowed deviations: Exact pane width ±24px to preserve 44px targets and 68ch measure.
Acceptance: Primary task completes by pointer and keyboard at 390, 820, and 1440px;
            extreme title does not overlap age or action; no runtime errors.
Exclusions: New filtering behavior and backend changes.
```

Link the final contract from the completion report. If no contract exists, the selected, direct, or bounded implementation route has not passed its pre-production boundary.
