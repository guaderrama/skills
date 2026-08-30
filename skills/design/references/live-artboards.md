# Live artboards

Use this reference to choose a reviewable representation and manage an Artboard Studio workspace. UI exploration defaults to semantic HTML/SVG because it can express hierarchy, responsive transformation, states, and interaction. ImageGen and other raster tools are supplemental.

## Choose the representation

| Representation | Use when | Artifact label |
|---|---|---|
| Low-fidelity HTML/SVG | Structure, reading order, density, disclosure, or responsive behavior is the decision. | `live structural artboard` |
| High-fidelity HTML/SVG | Visual language, component anatomy, states, and interaction need comparison. | `live visual artboard` |
| Raster image or moodboard | Atmosphere, photography, texture, illustration, or a quick asset study is central. | `raster preview; not editable UI` |
| Textual specification | The decision is genuinely non-visual or visual tooling is unavailable. | `text specification; no rendered preview` |
| Structured design tool | The user explicitly requires editable source and that connected tool is available. | Name the actual tool and editable file |

Never describe a PNG as live UI, a static SVG as interactive, or a local artboard as a Figma-like canvas. Do not claim a Claude-hosted editor, collaboration model, comment system, or bidirectional design synchronization.

## Workspace naming and storage

Create explorations outside the production repository by default under a disclosed Codex-owned path shaped as:

```text
~/.codex/design-workspaces/YYYY-MM-DD/<task-slug>/
```

Use a lowercase, hyphenated task slug with no secrets, user data, or unstable identifiers. Report the absolute path. Copy a selected artifact into the project only when the user requests it or implementation needs it.

Recommended contents:

```text
<task-slug>/
├── index.html
├── design-manifest.json
└── artboards/
    ├── a.html
    ├── b.html
    └── c.html
```

## Manifest lifecycle

1. Establish Product Truth, Brand Lock, shared content, and shared viewports.
2. Create a manifest with board metadata, revision, concepts, tokens, represented states, responsive sizes, signature moves, and tradeoffs.
3. Validate before opening the board. Missing required fields, duplicate IDs, unsafe token values, unsupported viewports, or missing shared content must fail closed.
4. Review in the browser; record observations rather than silently mutating the manifest.
5. On selection, write the selected direction and revision explicitly. Never infer selection from browsing history or private storage.
6. Add targeted revision notes; retain stable direction IDs.

## Safe generator use

From the skill directory, use explicit, quoted paths and non-secret arguments. The implementation supplied by the later Studio task has this intended form:

```bash
python3 scripts/create_design_board.py --output "/absolute/design-workspace" --manifest "/absolute/design-manifest.json"
python3 scripts/validate_design_manifest.py "/absolute/design-workspace/design-manifest.json" --require-comparison
```

Inspect the destination before generation. Do not target a repository root, home directory, or unresolved variable. Do not overwrite an existing workspace unless the user requested replacement and the generator's bounded force option has been verified. The base Studio must not require remote packages, fonts, a backend, hidden user data, or publication.

Every newly generated board carries an exact `.codex-design-board` ownership marker. `--force` may replace a non-empty directory only when that regular, non-symlink marker is intact, and it always refuses a repository root. Replacement first preserves the prior board in a private sibling backup, restores it if the final rename fails, and removes the backup only after success. A board created by an older generator without the marker must use a new output path rather than weakening this gate.

Generated artboards are local review surfaces, not navigation containers. The validator rejects `base`, meta refresh, every `target`, every `href`/`xlink:href` that is not a clean local fragment, and SVG declarative animation elements that could mutate those restrictions after validation. Use inert controls or fragment-only links to represent navigation, and use CSS for visual motion. The generated document CSP blocks remote resources, forms, objects, and nested frames; Studio additionally runs each artboard in an iframe sandbox that allows its local control script but not forms, popups, downloads, or top-level navigation. Do not weaken either layer to make a concept appear more realistic.

## Browser review

Open the generated index in a real browser through the available browser owner. Verify side-by-side and focused views; direction name, thesis, tradeoff, and revision; narrow/intermediate/wide selectors; represented states; keyboard navigation; visible focus; reduced-motion control; content reflow; and runtime/console health. Exercise controls rather than judging from source.

Label every output with representation type, editability, path, viewport, state coverage, and known gaps. HTML/SVG remains primary for UI even when a raster preview or generated image is included.
