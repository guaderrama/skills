---
name: design-polished-web-experiences
description: "Art-direct or visually refine polished, responsive web pages and webapps through deliberate hierarchy, composition, typography, color, spacing, graphic language, states, and visual accessibility. Use when visual design or polish is a primary goal: establishing a direction, restyling an experience, resolving weak hierarchy or inconsistency, or replacing a generic-looking interface. Do not use for QA-only or motion-only requests, functional bug fixes, dependency work, or faithful implementation of an approved reference unless visual reinterpretation is requested. Keep the solution framework-agnostic; hand detailed motion to direct-purposeful-web-motion and final QA to verify-responsive-web-quality."
---

# Design Polished Web Experiences

Create a coherent visual system around the product's purpose and content. Make the interface feel intentionally art-directed rather than decorated after implementation.

## Work from the product, not a preset

- Inspect the existing page, source, content, assets, components, and design tokens before proposing a direction.
- Preserve working behavior, information architecture, brand evidence, and framework conventions unless the request includes changing them.
- Infer low-risk gaps from the product and audience. Ask only when a missing choice would materially change the brand, content, or scope.
- Use real content when available. Do not let placeholder copy determine layout decisions.
- Render and inspect the actual interface with an available browser, preview, or screenshot tool; do not judge polish from source code alone. If rendering is unavailable or blocked, state what remains unverified and do not claim visual completion.

## Follow the design workflow

### 1. Frame the experience

Record a compact design brief before editing:

- primary user and their immediate goal;
- purpose of the page or screen;
- one primary action and any necessary secondary actions;
- content that must be understood first, next, and last;
- tone, density, technical constraints, and existing brand signals;
- one visual idea that can give the experience recognizable character when differentiation is in scope, or the reason disciplined system fidelity is the right direction.

Express the intended result in one sentence, such as: “A calm, editorial booking flow with generous photography and crisp operational details.” Use this thesis to reject unrelated decoration.

For a new direction or an interface that feels generic, read [references/design-decisions.md](references/design-decisions.md) before implementing.

### 2. Establish hierarchy before styling details

- Make the reading order obvious without relying on animation.
- Give each screen or section one dominant idea; subordinate supporting copy and controls.
- Distinguish primary, secondary, and tertiary actions by more than color alone.
- Group by meaning and workflow, not merely by equal-sized containers.
- Use disclosure and sequencing to reduce cognitive load instead of placing everything above the fold.
- Remove duplicated headings, labels, badges, borders, and helper text that do not aid understanding.

Verify the static hierarchy in grayscale or by mentally removing color. If everything competes equally, adjust scale, weight, position, or whitespace before adding effects.

### 3. Compose with a system

- Choose a grid and content width that suit the page type and reading behavior.
- Use alignment to create relationships; break the grid only for a deliberate focal point.
- Treat whitespace as structure. Increase space between ideas and reduce it within a related group.
- Prefer a small spacing scale with optical corrections over unrelated one-off values.
- Avoid turning every section into a card. Use cards only when boundaries, comparison, selection, or repeated entities require containment.
- Let dense application screens be efficient and scan-friendly; let narrative pages breathe where emphasis benefits from pause.

### 4. Build a role-based visual language

Define or consolidate reusable roles rather than styling individual elements independently:

- typography: display, heading, body, supporting, label, and data roles;
- color: canvas, surface, elevated surface, text, muted text, border, accent, and semantic feedback roles;
- shape: corner, border, shadow, and divider conventions;
- imagery: crop, aspect ratio, treatment, and caption conventions;
- iconography: one family, consistent optical size, stroke or fill logic, and accessible labels where needed.

Use typography to carry most of the hierarchy. Limit typefaces and weights, keep body copy comfortably readable, and control line length. Prefer color relationships that remain legible in both strong and muted contexts. Do not use gradients, blur, glow, or glass effects as substitutes for composition.

When an existing token system is present, extend it rather than bypassing it. When none exists, introduce the smallest useful set of semantic variables in the project's native styling approach.

### 5. Set the appropriate degree of personality

- Decide first whether differentiation serves the product and scope. Treat a restrained, highly consistent result as valid for operational, regulated, utility, or strict design-system work.
- When differentiation is appropriate, derive a signature motif from the domain, content, imagery, product behavior, or brand evidence.
- Repeat that motif selectively through composition, cropping, type treatment, dividers, illustration, or shape language.
- Choose at most one memorable move and support it consistently instead of combining many fashionable effects.
- Make graphic elements communicate context, sequence, comparison, place, or identity.
- Use high-quality provided assets before inventing decorative substitutes.

Actively remove common generic patterns when they are not justified: interchangeable gradient heroes, floating glow blobs, endless rounded cards, excessive pills, identical three-column blocks, random oversized type, decorative dashboards, mixed icon families, and stock illustrations unrelated to the product.

### 6. Design responsively, not by shrinking

- Decide what remains primary, becomes secondary, reorders, collapses, scrolls, or disappears as width changes.
- Choose breakpoints where the composition fails, not only conventional device labels.
- Inspect at narrow, intermediate, and wide widths; intermediate layouts often reveal the weakest decisions.
- Preserve readable line lengths, adequate control sizes, and meaningful image crops.
- Recompose dense tables, comparisons, navigation, and multi-column workflows intentionally rather than forcing them into a narrow viewport.
- Avoid hidden essential actions, clipped text, accidental horizontal scrolling, and large empty regions caused by fixed heights.

### 7. Complete states and visual accessibility

Cover the states relevant to each interactive element: default, hover where applicable, focus-visible, active, selected, disabled, loading, empty, success, warning, and error.

- Prefer native semantic elements. Establish appropriate landmarks and heading structure, and keep DOM order coherent with the visual reading and focus order.
- Give every control a programmatic name, role, and state. Use visible labels for every form field unless an established accessible pattern provides an equivalent name.
- Keep keyboard focus visible against every surface.
- Do not encode meaning through color alone; pair it with text, iconography, shape, or position.
- Maintain sufficient text and control contrast, including muted copy and boundaries needed to understand components.
- Preserve semantic elements and existing accessible names while restyling.
- Provide text alternatives for meaningful imagery and an equivalent accessible explanation for charts, diagrams, or graphical controls.
- Ensure zoom, text enlargement, and reflow do not destroy hierarchy or access to actions.
- Make touch targets and spacing forgiving without making desktop layouts feel inflated.

Treat these as design requirements, not a final compliance layer.

### 8. Finish with a focused polish pass

Review the rendered experience from macro to micro:

1. Confirm the main idea and action are immediately clear.
2. Check section rhythm, alignment, density, and content order.
3. Check typography, color roles, imagery, and graphic consistency.
4. Check responsive decisions and interactive states.
5. Remove any effect, container, label, or ornament that does not strengthen comprehension or character.
6. Compare the result with the design thesis and explain the few decisions that create its personality.

Run an authoring smoke check before declaring the design complete:

- inspect at least one narrow, one intermediate, and one wide layout;
- exercise every interaction changed by the design with pointer and keyboard where applicable;
- confirm visible focus and the principal default, loading, empty, error, and success states that were changed;
- record the routes or components changed, viewports and states inspected, risks found, and checks not executed.

Do not expand this pass into exhaustive browser, device, regression, compliance, or performance testing. Give the recorded scope and gaps to `verify-responsive-web-quality` for independent final validation.

## Coordinate with adjacent skills

- Hand detailed animation strategy, choreography, easing, scroll sequences, and runtime selection to `direct-purposeful-web-motion`. This skill may reserve space and establish static states, but must not prescribe elaborate motion.
- Own smoke checks for authored changes. Hand comprehensive viewport matrices, independent interaction testing, accessibility or compliance claims, regressions, and performance diagnosis to `verify-responsive-web-quality`, together with changed routes/components, relevant states, inspected viewports, known risks, and unexecuted checks.
- Follow supplied brand guidelines or a dedicated brand skill when available. Do not embed assumptions from any specific company or project.
- Use the project's existing framework and component architecture. Do not introduce React, Vue, Tailwind, a component library, or any other framework merely to apply this skill.

## Definition of done

Deliver a result in which:

- hierarchy and primary action are clear before motion;
- composition, typography, color, spacing, and graphics form one system;
- the interface has an appropriate degree of personality: a domain-relevant signature when differentiation is requested, or coherent restraint when it is not;
- responsive layouts express content priority rather than simple scaling;
- interactive and feedback states are visually complete;
- accessibility is built into visual decisions;
- implementation fits the existing stack and preserves working behavior;
- authoring smoke checks pass, or blocked and pending checks are reported explicitly;
- remaining motion and final QA work is handed off with a concrete scope when required.
