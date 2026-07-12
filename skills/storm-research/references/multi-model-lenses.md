# Multi-model lenses (optional module — OFF by default)

## Why this exists

All lenses being one model is the method's structural ceiling. Running 1–2 lenses on a
**different model family** (GPT via Codex CLI, or a self-hosted model via API) turns
convergence into *cross-model agreement* — different training data, different biases.
Still not field consensus, and Phase 4 stays mandatory (other models hallucinate citations
too), but it is the only real step toward independence this method has.

## When to use it

Only when BOTH are true:
1. The user explicitly asked for "deep mode" / "multi-model" (or has a standing instruction).
2. The host machine actually has another model available (authenticated CLI or reachable
   API). Typically true in Claude Code on the operator's own machine/VPS; typically FALSE
   inside Cowork's sandboxed VM — skip there and say so.

Always declare in the report header which lenses ran on which model.

## Which lenses to swap

Swap **1–2, never more** (fragility scales badly). Best picks: **THE SKEPTIC** and one
domain lens — adversarial roles benefit most from a genuinely different "brain". Keep the
incentives lens on the host model (it anchors the synthesis).

## How (host = Claude Code)

Instead of a subagent, run the full lens prompt through the other model from Bash and
save the output into the same `work/` folder as any other brief:

- **GPT via Codex CLI** (requires an authenticated `codex` CLI with web search enabled on
  that side). Pattern — verify exact flags with `codex exec --help` at install time:

  ```bash
  codex exec "<FULL LENS PROMPT, including the sub-questions block>" \
    -o storm-reports/{slug}/work/lens-skeptic-gpt.md
  ```

- **Self-hosted model via API** (e.g. an agent endpoint on the operator's VPS): POST the
  same full lens prompt to the endpoint from Bash (`curl`), save the response body to
  `work/lens-{name}-{model}.md`. Note: if that model cannot browse the web, its brief is
  reasoning-only — mark it as such and weight its *sources* at zero (its arguments can
  still sharpen conflicts, but citations must come from browsing-capable lenses).

## How (host = Codex)

Invert the pattern: run the swapped lenses through the Claude Code CLI's non-interactive
print mode from a shell step (confirm the exact flag with `claude --help`), saving output
to the same `work/` files.

## Validation rule

The external brief must contain the 3-part format (CORE POSITION / STRONGEST EVIDENCE
with URLs / THE ONE THING). If it doesn't, re-ask once appending: "Return EXACTLY the
3-part format." If it fails twice, fall back to a host-model lens and declare the
substitution in the report. Never patch a malformed external brief by inventing content.

## Honest costs

- CLI auth and timeout fragility; adds latency (external calls are serial from Bash).
- Citation quality varies by model; verification load in Phase 4 may go up.
- No benchmark exists for how much this improves final output quality — treat the module
  as experimental and let the verification tally speak.
