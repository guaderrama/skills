# Routing and ownership

Use this reference after classifying the mode and before invoking an adjacent skill, platform, or tool. `$design` owns Product Truth, Brand Lock, the Reference Contract, visual intent, selection gates, the Design Implementation Contract, and Verification Evidence. The routed owner keeps its own authorization rules and definition of done.

## Precedence

| Rank | Authority | Routing consequence |
|---:|---|---|
| 1 | Explicit user requirements and chosen platform | Route to the named surface; do not silently substitute another one. |
| 2 | Behavior, safety, accessibility, legal, required content | Adapt or reject visual choices that conflict. |
| 3 | Verified Brand Lock and design-system evidence | Preserve established semantic roles and protected treatments. |
| 4 | Approved direction and contract | Implement faithfully; do not reopen art direction. |
| 5 | Existing project architecture and stack | Use its components, tokens, data model, and conventions. |
| 6 | Compatible specialist conventions | Apply only within the contract and higher-ranked constraints. |
| 7 | Generic defaults | Use only when evidence and the selected direction are silent. |

Urgency never changes this order or grants a side-effect authorization.

## Faithful versus interpretive work

**Faithful** work has an approved internal source and a sufficiently complete contract. Route implementation to the existing project or framework owner. Preserve hierarchy, roles, behavior, and thesis; use specialist art direction only to resolve a named gap. Do not “improve” the design into a new concept.

**Interpretive** work has an open direction, an external inspiration that needs translation, or unresolved art direction. Establish a Reference Contract, explore differences, and use the appropriate creative specialist. Return for explicit selection before production edits.

If a requested deviation would alter the approved thesis, stop for a checkpoint. Local engineering substitutions that preserve observable acceptance criteria may proceed and must be reported.

## Owner routing

| Condition | Owner | `$design` supplies and preserves |
|---|---|---|
| Browser is the named or required review surface | Browser skill/plugin | Routes, viewports, states, interaction paths, and evidence checklist. |
| Existing application implementation | Project stack and its framework skills | Contract, Brand Lock, behavioral invariants, acceptance criteria. |
| New or reinterpreted web direction | `design-polished-web-experiences` | Product Truth, Brand Lock, mode, anti-convergence findings. Use conditionally, not for automatic restyling. |
| Non-trivial approved motion | `direct-purposeful-web-motion` | Purpose, frequency, voice, state transitions, reduced-motion invariant. |
| Raster mockup, image, texture, illustration, or asset | `imagegen` | Visual spec and invariants. ImageGen is supplemental, never the sole UI representation. |
| Sites project or explicit Sites request | Sites skills | Creative direction and contract; Sites retains build and publish ownership. |
| Existing Canva design or requested Canva artifact | Canva skills | Critique or edit goals; Canva retains edit and transaction approvals. |
| Explicit Higgsfield Websites flow | Higgsfield Websites | Route the complete build flow there; do not compose incompatible generators. |
| Editable structured design source requested and Figma is available | Figma | Artboard goals, component semantics, and handoff; Figma owns the editable file. |
| Presentation or slide deck | `presentations:Presentations` | Supply visual intent and the Design Implementation Contract. |
| Document | `documents:documents` | Supply visual intent and the Design Implementation Contract. |
| Spreadsheet | `spreadsheets:Spreadsheets` | Supply visual intent and the Design Implementation Contract. |
| PDF | `pdf:pdf` | Supply visual intent and the Design Implementation Contract. |
| Existing shadcn system | shadcn skill | Treat its primitives and variants as implementation constraints, not an aesthetic preset. |
| Existing Geist system | Geist skill | Preserve its documented token/component rules without assuming every product needs Geist. |
| React project | React-oriented project skill | Component boundaries, state, and semantics under the approved contract. |
| Next.js project | Next.js skill | App architecture, rendering, routing, and asset conventions under the contract. |
| Explicit v0 workflow or existing v0 artifact | v0 skill | Direction and acceptance criteria; v0 remains an implementation surface, not brand evidence. |
| Explicit terminal or browser automation request | Playwright or agent-browser skill | The same routes, states, viewports, and Verification Evidence contract. |

For these four artifact families, selecting a visual direction is separate from authorization to edit or perform another specialist-managed side effect. Each specialist retains its format workflow, editing rules, QA, authorizations, and definition of done; `$design` must not restate or duplicate those protocols.

If a named platform, format, or routed owner is unavailable, declare the limitation, do not substitute another surface, and do not take ownership of that owner's implementation or side effects. Stop at the design intent, contract, or read-only analysis that `$design` can truthfully provide.

Only for an existing application implementation, when an optional specialist is unavailable and the project itself remains the named owner, continue with the existing project stack and declare the missing specialist. Do not claim a tool or editable surface was used when it was not.

Treat motion as non-trivial when implementation must coordinate progress or timing across elements or states—for example, scroll-linked behavior, sequenced choreography, or an interruptible multi-step transition. Explicitly route that implementation to `direct-purposeful-web-motion`; do not silently choose a motion engine inside `$design`. `$design` retains the approved visual intent, motion purpose and voice, static fallback, reduced-motion fallback, selection gate, and Verification Evidence. The motion owner implements within that contract and reports any thesis-changing constraint back for a checkpoint.

Always name `direct-purposeful-web-motion` as implementation owner in the user-facing response, including when missing context blocks implementation: state that `$design` hands it the motion contract. `$design` must not choose or recommend a “smallest capable engine,” CSS, WAAPI, or an installed engine instead of specialist routing; the specialist may choose the engine under its own rules.

## Side-effect boundaries

Exploration may write only to the disclosed design workspace. Review, critique, system audit, and accessibility review are read-only unless fixes are requested. Handoff writes only the contract artifact. Production implementation changes only requested project scope.

Selection does not authorize deployment, publication, package installation, framework replacement, purchase, external transmission, messages, commits, or mutations in connected platforms. Ask for or preserve the owning capability's explicit authorization. Never weaken a higher-ranked safety or accessibility constraint to avoid a checkpoint.
