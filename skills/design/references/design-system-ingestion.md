# Design-system ingestion

Use this reference before critique, extension, handoff, or implementation in an existing product. The goal is to learn the actual system before adding to it.

## Inspection order

1. **Tokens:** theme files, CSS variables, semantic roles, scales, aliases, modes, and exceptions.
2. **Components:** primitives, composites, variants, anatomy, states, composition rules, and public APIs.
3. **Assets:** logos, icons, images, illustrations, licenses, formats, crops, and usage guidance.
4. **Typography:** installed fonts, loading, roles, sizes, measures, weights, numerals, and fallback behavior.
5. **Content:** real labels, vocabulary, data shapes, localization pressure, empty/error language, and length extremes.
6. **Rendered states:** default, interactive, loading, empty, success, warning, error, disabled, selected, and responsive behavior in the live product.

Do not infer rendered behavior solely from source names. Inspect the browser or available rendered surface when the task affects visual output.

## Classify every rule

- **Documented:** explicitly defined in tokens, component documentation, brand guidance, or an approved contract.
- **Observed:** consistently present in the rendered product or code but not formally documented.
- **Exception:** deliberate divergence with a known reason or bounded scope.
- **Unknown:** ambiguous, inconsistent, or unsupported by accessible evidence.

Documented rules outrank observed conventions unless current rendered behavior reveals a product, accessibility, or safety defect. Do not silently upgrade an isolated value into a system rule.

## Build a compact system map

Record semantic color roles, typography roles, spacing and size scales, shape/border/elevation logic, focus treatment, motion rules, layout primitives, component inventory, responsive conventions, content patterns, and known exceptions. Link each important conclusion to its source or rendered observation.

## Extend semantically

Extend only when the requested outcome cannot be expressed with an existing role or variant. Prefer:

1. reuse of an existing semantic role;
2. a new component variant composed from existing primitives;
3. a new semantic token that describes meaning across contexts;
4. a screen-specific value only for a documented, non-repeating exception.

Name new tokens by purpose rather than appearance. Define state, mode, contrast, fallback, and responsive implications. Test the extension against representative existing components so a local fix does not corrupt the wider system.

## Protected boundaries

Do not replace the design system, framework, component library, font family, or token architecture without explicit authorization. Do not import a specialist's defaults as a parallel system. If the approved direction conflicts with verified Brand Lock or the existing system, write Preserve/Adapt/Reject decisions and request approval when the central thesis changes.

Finish an audit with: documented rules, observed conventions, inconsistencies, accessibility risks, proposed semantic extensions, required approvals, and unresolved unknowns.
