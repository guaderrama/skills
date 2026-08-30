# Accessibility and responsive behavior

Accessibility and product behavior outrank visual fidelity. Plan these invariants during exploration, include them in the Design Implementation Contract, and verify them in the rendered result.

## Interaction and perception checklist

- **Keyboard:** every action is reachable in a logical order; no trap; skip or landmark navigation exists where needed; focus returns predictably after overlays or mutations.
- **Focus:** indicators are visible against every state and are not clipped, obscured, or replaced by hover-only treatment.
- **Semantics:** elements, headings, landmarks, controls, tables, lists, names, descriptions, relationships, and live updates express their real role.
- **Contrast:** text, icons, boundaries, focus, selected state, and data marks remain perceivable in all themes and states.
- **Resize and reflow:** content remains usable at text zoom and narrow widths without hidden information or two-dimensional scrolling except where intrinsically necessary.
- **Target size:** pointer targets are operable without precision; adjacent targets have sufficient spacing; keyboard and touch affordances remain equivalent.
- **Non-color meaning:** status, validation, selection, and charts pair color with text, shape, icon, pattern, or position.
- **Alternative text:** informative imagery has useful alternatives; decorative imagery is ignored; complex visuals have an equivalent explanation.
- **Error recovery:** errors identify the problem, associate with the affected field or action, preserve user input, and offer a recovery step.
- **Reduced motion:** remove or simplify non-essential movement; preserve state comprehension; avoid motion that is required to access content.
- **Content names:** visible labels and accessible names agree; controls describe outcomes rather than internal mechanics.

Do not certify a standard level without evidence appropriate to that claim. Report observed checks and tools, plus what remains unverified.

## Responsive transformations

Specify changes in composition, order, visibility, density, and interaction—not only three screenshots.

| Range | Questions to resolve |
|---|---|
| Narrow | What becomes sequential? Which secondary region becomes a drawer or route? Where do actions remain visible? Can content wrap without changing meaning? |
| Intermediate | Which split views remain useful? What collapses first? How are density and target size balanced? |
| Wide | What additional context earns persistent space? What limits line length and scanning distance? Does width create hierarchy rather than empty stretch? |

Choose representative widths around actual transformation points. Orientation, zoom, browser chrome, and virtual keyboards may expose failures between named breakpoints, so inspect the interval where the composition changes.

Preserve DOM and reading order whenever possible. Do not visually reorder content into a sequence that differs from keyboard or assistive-technology order. Hidden content must remain reachable through a clear control with state communicated.

## Representative content

Verify each affected pattern with:

- **short:** minimum valid label, record, or value;
- **normal:** realistic primary fixture;
- **long:** localized or verbose but plausible content;
- **missing:** optional image, owner, description, value, or action absent;
- **extreme:** maximum count, unbroken token, multiple errors, dense list, or media edge case allowed by the product.

Avoid truncation when the hidden content is needed to decide or act. When truncation is intentional, specify the full-content access path for pointer, keyboard, touch, and assistive technology.

## Contract and evidence

For every material transformation, record the trigger, before/after structure, content priority, focus behavior, interaction change, and acceptance criterion. Verification Evidence must include at least narrow, intermediate, and wide observations where those modes differ, plus keyboard paths, focus, reflow, representative content, and reduced motion when motion changed.
