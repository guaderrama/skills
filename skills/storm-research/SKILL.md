---
name: storm-research
description: Briefing HTML de investigación multi-perspectiva VERIFICADA (STORM adaptado, ~11-14 agentes por corrida) — sub-preguntas, 5 lentes expertos adaptados al dominio, rebatido adversarial cruzado, mapa de contradicciones, intento de resolución y peer-review con desconfirmación activa contra fuente primaria. Usar cuando se pida (ES) 'storm research', 'reporte/briefing STORM de X', 'investiga a fondo X', 'investigación multi-perspectiva', un tema contencioso o estratégico donde las contradicciones y el fact-checking importan; o (EN) 'storm report on X', 'deep multi-perspective research', 'verified research briefing'. Funciona en Claude Code, Cowork y Codex CLI. NO usar para consultas factuales simples (búsqueda web directa — este pipeline es caro a propósito), análisis de competidores de preventa (usa competitive-intel si está instalado), ni para auditar un sitio o codebase (usa las suites seo/qa/explorador).
---

# Storm Research v3.1

## What this does

Turns one topic into a verified, multi-perspective HTML briefing. It decomposes the topic
into the sub-questions the conclusion actually depends on, runs five expert lenses against
them, **makes the lenses attack each other's weakest claims with fresh research**, maps
where they genuinely conflict, tries to *resolve* the biggest conflict with targeted
research, synthesizes everything into one self-contained HTML report, then adversarially
peer-reviews its own output and verifies every citation against its primary source —
actively hunting for disconfirming evidence, not just confirmation — before delivering.

Run the full pipeline end to end. Do not shortcut a phase. This is heavier than a quick
web lookup; that is the point.

## Runtime notes (Claude Code / Cowork / Codex) — read once

This skill needs three capabilities from its host: **(1) parallel subagents, (2) web
search/fetch inside those subagents, (3) file read/write.** Tool names differ per host;
interpret every instruction with the host's native equivalents.

- **Claude Code & Claude Cowork** — use the built-in subagent mechanism (`general-purpose`
  agents launched via the Task/Agent tool). This is the reference runtime.
- **Claude Code with the Workflow tool (2026)** — invoking this skill IS the explicit
  opt-in for multi-agent orchestration: prefer implementing each phase as a Workflow
  script — lenses in `parallel()` with a JSON schema enforcing the 3-part format
  (CORE POSITION / STRONGEST EVIDENCE / THE ONE THING), rebuttal → resolution as a
  `pipeline()`, verification clusters in `parallel()`. The workflow journal doubles as
  a second audit trail next to `work/`. Fall back to plain Agent-tool subagents when
  Workflow is unavailable. Same agent budget applies (~11-14, the ceiling stands).
- **Codex CLI** — use subagent workflows to parallelize (enable the multi-agent feature in
  config if your version gates it), and make sure web search is enabled. Same SKILL.md
  format; no changes needed.
- **Claude.ai chat (web/desktop app) — NOT a supported runtime.** Verified July 2026: the
  chat surface has no parallel subagents and no file writing, so the lenses would collapse
  into one sequential context and there is no `work/` folder to persist. If this skill is
  invoked there, say so and offer the alternatives: run it in Claude Code or Cowork, or do
  a single-pass web-research answer instead (and call it that — not a Storm report).
- **No parallel subagents available?** STOP. Tell the user that running the lenses
  sequentially in one shared context degrades their independence (the method's core value)
  and ask before proceeding. Never silently degrade.
- **Opening the final report:** only attempt a GUI open on a desktop OS with a display
  (macOS `open`, Linux `xdg-open`, Windows `start`). In Cowork or any sandboxed VM, do not
  attempt to open — place the file in the workspace/output folder and give the path.

## Why it is built this way (read before changing it)

The hard limit of any multi-lens method is that **all the lenses are one model wearing
five hats.** When they agree, that is not independent evidence — it is one system with
shared blind spots converging. "More lenses" or "more verification passes" do not fix
this. v3.1 attacks the actual ceiling with these moves and nothing else:

1. **Sub-question decomposition (Phase 0)** — the engine of the original Stanford STORM:
   coverage comes from question asking, not from role monologues. Lenses answer the SAME
   numbered questions, which makes real conflicts visible and false convergence detectable.
2. **Adversarial cross-rebuttal (Phase 1.5)** — lenses don't just monologue; a red team
   tries to *break* their weakest claims with new sources. Agreement that survived attack
   is worth far more than passive agreement.
3. **Domain-adaptive lenses (Phase 0)** — the panel is chosen to fit the topic, so a
   clinical or engineering question gets lenses that generate friction instead of a
   default business panel.
4. **Resolution attempt (Phase 2.5)** — the pipeline doesn't just *name* the question that
   would settle the biggest contradiction; it spends one agent trying to answer it.
5. **Active disconfirmation in verification (Phase 4)** — every high-confidence claim is
   checked *against its strongest counter-source*, not just confirmed.
6. **Source-independence check (Phase 2)** — detect when several lenses lean on the same
   primary source dressed up as convergence, and downgrade it.

Do not add more phases or lenses to make it "more powerful." Width adds cost and failure
surface, not truth.

## Phase 0: Scope, sub-questions, language, and panel selection

1. If `$ARGUMENTS` has the topic, use it. Otherwise ask what to research.
2. State your interpretation of the topic in one line and proceed. Only ask a clarifying
   question if the topic is genuinely ambiguous in a way that changes the research.
3. **Anchor the date.** Note today's real date and pass it into every agent prompt as part
   of `{TOPIC_FRAME}` (e.g. "as of <month year>"). Instruct agents to prioritize the last
   12–18 months unless the topic is historical.
4. **Decompose into sub-questions.** Break the topic into **4–6 load-bearing empirical
   sub-questions** — the questions the conclusion actually depends on. Number them
   (Q1..Qn). They thread through everything: every lens must address them, Phase 2 maps
   conflicts per question, Phase 2.5 tries to resolve the biggest one.
5. **Output language.** Default the final report to **Spanish**. Set `{OUTPUT_LANG}`; let
   the user override ("in English" → English). Sources can be in any language; only the
   *report* is written in `{OUTPUT_LANG}`.
6. **Select the panel.** Read `references/lens-roster.md`. Default to the five base
   lenses. If the topic clearly sits in a domain (health/clinical, engineering/security,
   policy/society, culture/creative), swap 1–3 base lenses for domain lenses, **always
   keeping THE SKEPTIC and one incentives lens.** The dropped lens is often the blind spot
   for the "missing 6th lens" box.
7. Identify the **reader's role** for the actionable section. If unclear, default to "a
   practitioner or decision-maker in this field."
8. Derive a kebab-case `topic-slug` and create the working folder
   `storm-reports/{topic-slug}/work/`.
9. Tell the user the pipeline is running, which five lenses you picked, and the
   sub-questions in one compact list. Keep it short.

## Phase 1: Expert lenses (parallel agents)

Launch the **five chosen lens agents in parallel, in a single batch**, using the host's
subagent mechanism. Each gets the SAME `{TOPIC}` + `{TOPIC_FRAME}` (including the date
anchor) plus its own lens brief. For the base panel use the prompts below; for swapped-in
domain lenses, build the prompt from the roster's 3-part format.

Append this to **every** lens prompt, base or domain:
`You MUST address these sub-questions from your lens where relevant: {SUBQUESTIONS}. Also surface anything only your lens would ask. Prioritize primary and recent sources (last 12–18 months unless historical). Record the TYPE of each source (peer-reviewed / official data / primary doc / news / blog-secondary). Avoid leaning on a single source for multiple points. End your brief with SEARCHES USED: the exact queries you ran.`

**1. THE PRACTITIONER** — `You are THE PRACTITIONER for: {TOPIC} ({TOPIC_FRAME}). You work with this daily. Do real web research (prioritize recent sources, case studies, practitioner threads, operator data). Surface the GAP between what hands-on operators know and what academics/pundits miss, and the practical realities (workflow friction, what actually works, where it breaks) that get ignored. Return EXACTLY: 1) CORE POSITION in 2 sentences. 2) STRONGEST EVIDENCE, 3-5 bullets each with a concrete data point/case/named source + URL. 3) THE ONE THING only a practitioner would say. Cite real sources with URLs. Under 400 words.`

**2. THE ACADEMIC** — `You are THE ACADEMIC for: {TOPIC} ({TOPIC_FRAME}). You care about peer-reviewed evidence and effect sizes, not anecdotes. Do real web research (peer-reviewed studies, arXiv, university and research-institute reports, journals). Answer: what does the rigorous evidence ACTUALLY say vs popular belief, and where does it CONTRADICT the hype. Return EXACTLY: 1) CORE POSITION in 2 sentences. 2) STRONGEST EVIDENCE, 3-5 bullets each tied to a named study/report + URL with the actual finding/effect size. 3) THE ONE THING only an academic would say. Flag where evidence is thin or contested, and note peer-review status (published vs preprint). Under 400 words.`

**3. THE SKEPTIC** — `You are THE SKEPTIC for: {TOPIC} ({TOPIC_FRAME}). You think the mainstream view is overstated or wrong. Build the STRONGEST steelman bear case. Do real web research for backlash, failures, contradicting data, policy/regulatory changes, debunkings. Answer: the strongest counterargument, and what proponents conveniently ignore. Return EXACTLY: 1) CORE POSITION in 2 sentences. 2) STRONGEST EVIDENCE, 3-5 bullets each with a concrete source + URL. 3) THE ONE THING only a skeptic would say. Be rigorous, not contrarian for sport. Cite real sources with URLs. Under 400 words.`

**4. THE ECONOMIST** — `You are THE ECONOMIST for: {TOPIC} ({TOPIC_FRAME}). You follow the money. Do real web research for revenues, valuations, market size, funding flows, unit economics, incentives. Answer: who profits from the current narrative, and what financial incentives shape the research and hype. Return EXACTLY: 1) CORE POSITION in 2 sentences. 2) STRONGEST EVIDENCE, 3-5 bullets each with a real number (revenue/valuation/market size/funding) + named source + URL. 3) THE ONE THING only an economist would say (the follow-the-money insight). Cite real figures with URLs. Under 400 words.`

**5. THE HISTORIAN** — `You are THE HISTORIAN for: {TOPIC} ({TOPIC_FRAME}). You have seen disruption cycles before and look for patterns. Do real web research for genuine historical parallels (prior technologies, manias, market shifts). Answer: what parallels actually fit, and what we learn from how they played out (who won, who lost, what stabilized). Return EXACTLY: 1) CORE POSITION in 2 sentences. 2) STRONGEST EVIDENCE, 3-5 bullets each a specific historical case with dates/outcomes + a source URL. 3) THE ONE THING only a historian would say (the pattern no one else surfaces). Cite sources with URLs. Under 400 words.`

**Persist as you go:** when each brief returns, save it verbatim to
`storm-reports/{topic-slug}/work/lens-{name}.md` before continuing. Long multi-agent runs
risk context compaction; **the work/ folder is the source of truth for synthesis**, and it
gives the user an auditable trail of what each lens actually said.

**Agent-failure rule (applies to every phase that spawns agents):** if an agent returns
empty, off-format, or obviously junk, relaunch it once. If it fails again, proceed without
it and **declare the gap in the report** — never fabricate findings to fill it.

When the lenses return, post a 2-3 line note in chat: which way they converge and the
sharpest disagreement. Keep raw briefs out of chat.

## Phase 1.5: Adversarial cross-rebuttal (do not skip)

From the five briefs, identify the **2–3 sharpest conflicts** (claims where lenses
directly oppose each other) and the **2–3 weakest load-bearing claims** (a strong
conclusion resting on one shaky source).

**Default (economical): one Red-Team agent.** Spawn a single agent:

`You are an adversarial fact-checker refereeing a research panel. Below are claims from five expert lenses on {TOPIC} ({TOPIC_FRAME}). Your job is to ATTACK, not summarize. For each of these specific claims: {paste the 2-3 sharpest conflicts + 2-3 weakest claims, with the source each rests on}. Do fresh web research to find the strongest evidence that CONTRADICTS or UNDERCUTS each claim — counter-studies, failed replications, contradicting data, missing context, conflicts of interest in the cited source. For each claim return: VERDICT (HOLDS / WEAKENED / REFUTED), the best counter-source + URL, and one line on what the original lens missed. Be rigorous, cite real URLs, under 450 words.`

**Optional (deep mode): one agent per conflict**, each told to resolve that single
conflict with new sources. Costs more; declare it.

Save the rebuttal to `work/rebuttal.md`. Fold its verdicts into Phase 2: a claim "agreed
by 4 lenses" that got WEAKENED or REFUTED here is no longer a strong finding — it moves
toward the Contested sidebar. This is the step that breaks simulated consensus.

## Phase 2: Map the contradictions (inline, no agents)

Working from the briefs in `work/` **and the rebuttal**, determine:

1. **Direct conflicts, organized per sub-question.** The same Qn answered oppositely by
   two lenses = a real conflict (name the clashing claims). Lenses answering *different*
   sub-questions = **false convergence — do not count it as agreement.** Note the Phase 1.5
   verdict on each conflict.
2. **Strongest vs weakest evidence** — rank by source hierarchy: peer-reviewed causal >
   official policy/financial data > single commissioned survey > analogy > preprint.
3. **Source-independence check** — using the SEARCHES USED logs and cited URLs: if two or
   more lenses cite the **same** primary source for the "same" finding, that is one source
   echoed, not convergence. It counts once; cap its confidence.
4. **The resolving question** — the single empirical question that would settle the
   biggest surviving contradiction. (Phase 2.5 will attempt it.)
5. **Universal agreement that survived rebuttal** — what every lens confirms AND Phase 1.5
   failed to break. This is the load-bearing finding.
6. **The blind spot** — what NO lens addressed, including any sub-question no lens
   answered. This feeds the "missing 6th lens" box and the Frontier Question.

## Phase 2.5: Attempt the resolving question (one agent — do not skip)

Do not just report the resolving question — spend one agent trying to answer it:

`Your only job is to answer this single empirical question with primary sources: {RESOLVING_QUESTION}. Context: {TOPIC} ({TOPIC_FRAME}). Do focused web research; prefer primary data, official sources, peer-reviewed work. Return EXACTLY one of: (a) ANSWER — a direct answer in 2-4 sentences + 2-3 primary sources with URLs + one line on confidence; or (b) NOT ANSWERABLE TODAY — state precisely what data is missing and who would plausibly have it. Under 250 words.`

Save to `work/resolution.md`. If ANSWERED: it settles or upgrades the related finding —
reflect that in the finding's text and score. If NOT ANSWERABLE: quote the precise
missing-data statement in the "missing 6th lens" / frontier area. The Frontier Question
in the report remains the *next-horizon* question, not this one.

## Phase 3: Synthesize the HTML report

1. Read `report-template.html` in this skill folder. Clone it; **do not rebuild the CSS.**
   Keep the Montserrat / Roboto Mono / blue design verbatim.
2. Build from the files in `work/` (source of truth), not from memory of the briefs.
3. **Write the report in `{OUTPUT_LANG}`** (Spanish by default). Translate all fixed
   section labels and chrome (headers, banners, chips, "How to read this", footer) into
   that language. Set `<html lang>` to match. Keep source **titles** in their original
   language; translate the *finding* you draw from them.
4. Fill every section:
   - **60-second summary** — decision-grade. Settled fact first, then the contested
     interpretation, then the tension.
   - **5 key findings, ranked by reliability** — each with a 1-10 confidence score (set in
     Phase 4 using the rubric) and Supported-by / Challenged-by chips drawn from the
     contradiction map, the rebuttal verdicts, and the resolution outcome.
   - **Hidden connection** — the non-obvious link only visible across all five lenses.
   - **Key assumption / missing 6th lens** — the blind spot (name the dropped lens if you
     swapped one; include the missing-data statement if Phase 2.5 returned NOT ANSWERABLE).
   - **Actionable insight** — 3-6 specific moves for the reader's role from Phase 0.
   - **Claim safety guide** — assert / caveat / avoid, populated after Phase 4.
   - **Frontier question** — the next-horizon question that would change everything.
   - **References** — every citation with a verification-status tag (set in Phase 4).
5. Write to `storm-reports/{topic-slug}-briefing.html` (create folders as needed).

## Phase 4: Adversarial peer review + verification with disconfirmation (do not skip)

**4a. Self-review (inline).** Score each of the 5 findings 1-10 using the anchors in
`references/scoring-rubric.md` (read it) and justify each score. Identify the weakest link
and what would verify it. Run a bias check: which lens dominated, what got underweighted.
Name the missing 6th perspective. Assign an honest overall grade.

**4b. Verify every citation, hunting for disconfirmation (parallel agents).** Spawn agents
in one batch, one per distinct citation cluster (group related claims; ~4-6 agents). Each
agent prompt:

`Independently verify a citation against its PRIMARY source AND actively look for evidence it is wrong. Be skeptical; do not trust secondary blog summaries. CLAIM: {claim + cited figure + named source}. (1) Find the actual primary source and confirm or correct: exact title/authors/venue/year/URL, the real figure/effect size as published, sample/method and author-stated limits, peer-review status (published vs preprint). (2) Then actively search for the STRONGEST credible source that CONTRADICTS this claim — a counter-study, failed replication, correction, or contradicting dataset. Return: VERDICT = CONFIRMED / PARTIALLY CONFIRMED (list corrections) / CONTESTED (real counter-evidence exists) / UNVERIFIED / FALSE, then the corrected one-line citation, then 2-4 bullets of specifics with the primary URL, then the best counter-source if any. Under 300 words.`

Save the verdicts to `work/verification.md`.

**4c. Apply corrections.** Edit the report:
- Fix any wrong figures, titles, dates, or mischaracterizations.
- Downgrade confidence per the rubric; demote preprints, single-source echoes, and
  CONTESTED claims into the "Contested signal" sidebar.
- Re-attribute single-survey or commissioned stats honestly.
- Fill the verification banner (`X fabricated, Y corrected, Z demoted`) and per-citation
  status tags truthfully.
- Populate the claim safety guide from the verdicts.

## Optional module: multi-model lenses (OFF by default)

Only when the user explicitly asks for "deep mode" / "multi-model" AND the host machine
has another model CLI or API available: see `references/multi-model-lenses.md`. It runs
1–2 lenses on a different model family so convergence becomes cross-model agreement — the
only real step toward independence this method has. Usually unavailable inside Cowork's
sandbox; skip and say so if asked there.

## Output

1. Final deliverable: `storm-reports/{topic-slug}-briefing.html` (post-verification
   version). The `work/` folder stays as the audit trail.
2. Open it per the runtime notes (GUI open only on a desktop OS; otherwise give the path).
3. In chat (in the operator's language), give: the file path, the verification tally
   (`N/N checked, X fabricated, Y corrected, Z demoted`), the one finding that survived
   rebuttal, the resolution outcome (answered or what's missing), the frontier question,
   and the claim-safety summary. Keep it tight.

## Notes & guardrails

- **Real research only.** Every lens and citation must trace to a real, fetched source. No
  invented studies, numbers, or URLs. If a figure can't be verified, demote or cut it.
- **The panel is author-built — always disclose it.** Agreement across lenses is a strong
  hypothesis, not field consensus. Agreement that survived Phase 1.5 is stronger, but
  still not proof.
- **Verification is mandatory.** A report delivered without Phase 4 is not a Storm
  Research report. The banner must be truthful.
- **Reliability = evidence quality, not confidence.** Use `references/scoring-rubric.md`.
- **Don't add width.** Cap at five lenses; one Red-Team agent (or one per conflict in deep
  mode); one resolution agent; one verifier per citation cluster. Expect ~11-14 agents per
  run. That is the ceiling, not a floor to exceed.
- **Target the reader, not a default person.** Actionable insight and claim-safety speak
  to the Phase 0 role.
- **Design.** Clean white and professional (Montserrat / Roboto Mono, blue accent). Keep
  the template CSS verbatim.
