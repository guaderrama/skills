# Verification Evidence

Visual work is complete only when the changed experience is rendered, exercised, and compared with the Design Implementation Contract. Source inspection, screenshots without interaction, or a passing build alone are insufficient.

## Plan a browser-first matrix

Before implementation, list each affected route or surface against applicable evidence:

| Dimension | Minimum evidence |
|---|---|
| Viewport | Narrow, intermediate, and wide at real transformation points. |
| State | Changed default, hover, focus, active, selected, disabled, loading, empty, success, warning, and error states where applicable. |
| Content | Normal plus relevant short, long, missing, and extreme fixtures. |
| Input | Primary pointer path and complete keyboard path; touch behavior when relevant. |
| Accessibility | Semantics, names, focus order/visibility, contrast, reflow, non-color meaning, recovery, and reduced motion when affected. |
| Visual system | Hierarchy, typography, spacing, color roles, imagery, borders, elevation, overflow, and component consistency. |
| Runtime | Console errors, failed resources, hydration/runtime warnings, and visibly broken asynchronous behavior. |
| Engineering | Relevant existing tests, type checks, lint, and production build in proportion to risk. |

“Where applicable” must be decided from the affected behavior, not used to omit inconvenient states. If a state cannot be reached safely, mark it blocked or unverified.

## Browser procedure

1. Start from the real route and representative data.
2. Observe the initial render before interaction; record route, viewport, state, content fixture, and environment.
3. Exercise the primary pointer flow, including feedback and recovery.
4. Repeat the affected flow by keyboard; inspect visible focus and focus return.
5. Visit every affected state and content extreme in the matrix.
6. Resize through transformation points instead of sampling only endpoints.
7. Toggle reduced motion when motion changed and inspect zoom/reflow when layout or text changed.
8. Inspect console/runtime health and failed assets.
9. Compare observations with contract acceptance criteria and behavioral invariants.
10. Correct observable mismatches, then repeat the affected evidence—not merely the test command.

## Compare to the contract

The contract is the implementation source of truth. A screenshot may inform visual comparison but cannot define semantics, responsive behavior, content limits, or interaction states by itself. Distinguish:

- exact contract match;
- equivalent implementation technique with the same observable result;
- allowed or thesis-preserving deviation;
- mismatch requiring correction;
- thesis-changing deviation requiring a checkpoint.

Never hide an accessibility or product defect to improve screenshot similarity.

## Verify a Reference Contract

When implementation used a Reference Contract, compare the rendered result item by item: confirm Preserve traits remain recognizable, Adapt traits retain the intended principle without the conflict, and Reject traits are absent. Explicitly confirm that rejected inaccessible or product-conflicting traits did not reappear in any affected viewport, state, or interaction path.

## Completion report

Report four explicit buckets:

- **Observed:** routes, viewports, states, fixtures, input paths, runtime checks, tests/builds, and acceptance criteria personally verified.
- **Intentionally deviated:** exact contract item, reason, approval or allowed-deviation basis, and observed replacement behavior.
- **Blocked:** check that could not run, blocking condition, impact, and safe next action.
- **Unverified:** relevant behavior not observed, why, and the risk of the gap.

Also name the approved direction and revision, changed files/routes, reused or extended system elements, and any preserved behavioral invariants. Do not describe blocked, inferred, or source-only checks as passing.
