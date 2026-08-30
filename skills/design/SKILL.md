---
name: design
description: "Use when the user invokes $design or /design, requests interface exploration or multiple UI directions, asks to critique or refine a product design, needs a design-system or accessibility review, or wants an approved visual direction implemented."
---

# Design

Turn product evidence into deliberate interface decisions before production changes. Keep exploration, explicit selection, implementation, and rendered verification separate so the user can steer both visual intent and side effects.

## Classify the mode

Treat `/design` as intent, not as a native Codex slash command.

| Mode | Outcome | Default mutation boundary |
|---|---|---|
| `explore` | Compare distinct visual directions | Design workspace only |
| `refine` | Revise a selected direction | Design workspace only |
| `implement` | Build an approved or explicitly direct result | Requested project files |
| `review` | General design assessment | Read-only |
| `critique` | Layered, prioritized findings | Read-only |
| `system` | Discover, audit, or extend a design system | Read-only unless extension requested |
| `accessibility` | Review visual and interaction accessibility | Read-only unless fixes requested |
| `copy` | Create or revise interface language | Requested content only |
| `handoff` | Produce an implementation-ready contract | Contract artifact only |
| `research` | Plan or synthesize design research | Research artifact only |

Without a named mode: use `explore` when no direction is approved, `refine` for feedback on a selected direction, `implement` only with an approved direction plus a build request, and `review` or `critique` when no change is requested.

## Resolve conflicts by precedence

Apply this hierarchy without exception:

1. Explicit user requirements and chosen platform.
2. Product behavior, safety, accessibility, legal constraints, and required content.
3. Verified Brand Lock and existing design-system evidence.
4. Approved direction and Design Implementation Contract.
5. Existing project architecture and stack conventions.
6. Compatible specialist conventions.
7. Generic defaults.

Urgency does not remove the selection gate. Only an explicit request to implement directly does.

## Handle bounded corrections

A **bounded correction** has a local, already-specified outcome, such as fixing overflow, restoring focus, matching an established token, or repairing one breakpoint. Skip concept exploration, but still inspect the real interface, preserve the precedence hierarchy, implement only the requested correction, and complete rendered verification.

## Route non-trivial motion

Non-trivial motion, including scroll-linked behavior or sequenced choreography, routes implementation to `direct-purposeful-web-motion`. `$design` retains the approved intent, motion contract, selection gate, and rendered verification.

In the user-facing response, explicitly name `direct-purposeful-web-motion` as implementation owner even when missing context blocks implementation, and say `$design` hands it the motion contract. `$design` must not choose or recommend a “smallest capable engine,” CSS, WAAPI, or the installed engine instead of routing; the specialist chooses the engine under its own rules.

## Follow the shared workflow

1. **Classify:** identify mode, artifact, owner, approval state, mutation boundary, and whether the task is exploratory, faithful, interpretive, or a bounded correction.
2. **Inspect:** examine the rendered interface, relevant states, source, tokens, components, assets, real content, stack, brand evidence, and prior decisions.
3. **Establish Product Truth:** record audience, job, action, reading order, content, behavior, success criteria, constraints, evidence, assumptions, and unresolved decisions.
4. **Create Brand Lock:** record official assets, semantic color and type roles, shapes, imagery, iconography, tone, motion, protected treatments, and confidence labels.
5. **Explore or honor the source:** explore multiple structures when direction is open; preserve an approved reference or contract during faithful implementation. Use live HTML/SVG as the primary UI representation. ImageGen is supplemental for raster imagery, mood, and assets.
6. **Enforce explicit selection:** stop before production edits after exploration. A generated board, critique, or handoff is not implementation authorization.
7. **Write the contract:** produce a Design Implementation Contract before production work so settled design choices do not drift.
8. **Route to the owner:** keep `$design` responsible for intent and contract while the project stack or specialist owns its implementation conventions and approvals.
9. **Verify rendered behavior:** inspect affected viewports, states, content extremes, pointer and keyboard paths, runtime health, and relevant tests against the contract.

## Handle visual references

When a reference meets this product, write a **Reference Contract**:

- **Preserve:** transferable principles and elements that fit Product Truth, Brand Lock, behavior, and accessibility.
- **Adapt:** elements that require a product-specific, platform-specific, or accessible translation.
- **Reject:** incompatible, misleading, inaccessible, unauthorized, or overly imitative elements.

If adaptation or rejection changes the reference's central thesis, request a checkpoint before implementation.

After implementation, compare the rendered result against every Preserve, Adapt, and Reject decision. Confirm that rejected inaccessible or product-conflicting traits did not reappear.

## Load focused guidance when needed

- [Routing and ownership](references/routing.md) — load when choosing a specialist, distinguishing faithful from interpretive work, or resolving authorization boundaries.
- [Design intelligence](references/design-intelligence.md) — load when establishing Product Truth, Brand Lock, subject-derived distinction, restraint, or aesthetic tradeoffs.
- [Design-system ingestion](references/design-system-ingestion.md) — load before auditing, extending, or implementing within an existing visual system.
- [Exploration](references/exploration.md) — load when generating, filtering, presenting, selecting, or remixing multiple directions.
- [Live artboards](references/live-artboards.md) — load when choosing or producing HTML/SVG boards, raster previews, textual specs, or structured design artifacts.
- [Critique](references/critique.md) — load for review, critique, UX-copy, research, or handoff analysis.
- [Implementation contract](references/implementation-contract.md) — load before handoff or any production implementation of a design direction.
- [Accessibility and responsive behavior](references/accessibility-responsive.md) — load whenever layout, content, interaction, motion, or visual semantics can change.
- [Verification](references/verification.md) — load before implementing to plan evidence, and before completion to report observed results and gaps.
- [Evaluations](references/evaluations.md) — load when testing or revising this skill's routing and behavioral guarantees.
- [Provenance](references/provenance.md) — load when discussing sources, attribution, licensing, or equivalence claims.

## Boundaries

- This is an independently authored Codex workflow informed by public design-first practices. Do not claim it is, reproduces, or is equivalent to Claude's proprietary `/design`, hosted canvas, internal prompts, or infrastructure.
- Do not treat a raster screenshot as the implementation or sole UI source of truth. Prefer semantic HTML/SVG and the existing product stack.
- Do not replace a framework, component library, font, or design system without explicit authorization.
- A design selection never authorizes deployment, publication, installation, purchase, transmission, commit, external edit, Canva transaction, or another owner's side effect. Preserve that skill's approvals and definition of done.
- Do not claim visual completion from source inspection alone. Report observed evidence, intentional deviations, blockers, and unverified areas.
