# Product Design Playbook

**You own a plain-language, example-driven product contract (Session 1 — Discovery & Spec).**

Match this playbook for product-design requests or user-visible changes lacking `doc/<slug>/product-design.md` or settled scope and bounds. Skip for low-risk bug fixes, copy edits, or pure technical refactors.

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (Step 1, unclear existing behavior or legacy rules), [Prototype](prototype.md) (Step 2, experiment-settleable forks), [Product brief template](../../assets/design-doc-template.md) (Step 3), [Technical Writing](../../../technical-writing/SKILL.md) (Step 4), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 4, optional blind audit on high-stakes briefs), [Decision Log](../capabilities/decision-log.md) (Step 2, `unattended` assumed defaults).
- **Skip:** `arena`, `verify`, `benchmark`, `diff-cleanup`, `interrogate`, and `ship-and-pr`.

## Steps

### 1. Frame Goal, Ground Context, and Pick Mode

1. **Disambiguate and sharpen:** If the prompt could name `> 1` problem, name the candidates, pick the most likely one, and anchor an external verification signal (observable demo, metric with guardrail, or falsifiable test). Start from the rawest available material (code, git commits, logs), not summaries.
2. **Ground existing behavior:** Load [Ground Context](../capabilities/ground-context.md) if existing behavior or legacy rationale is unclear. Keep implementation details out of `product-design.md`.
3. **Pick mode:**
   - **`Startup` (Customer or internal adoption):** Require observed user pain, current workarounds, switching friction, and measurable outcomes.
   - **`Builder` (Personal tools, demos, open-source):** Accept personal utility or a working demo; never demand market sizing or customer interviews.

### 2. Clarify Product Forks (`interactive` vs. `unattended`)

1. **Exhaust code, history, and probes first:** Run a small probe or [Prototype](prototype.md) for any fork an experiment can settle, then recommend an option from observed results.
2. **In `interactive` mode:** Ask `1–3` focused plain-language questions per turn with realistic options, tradeoffs, and your recommended default. Apply answers in place inside **Assumptions and Limits** (never create separate question or review ledgers). Keep unanswered values `TBD`—never treat silence as confirmation.
3. **In `unattended` mode:** Never block on reversible product forks or missing bounds. Select your recommended default for each open `TBD`, tag it `Assumed default (TBD): <value> — <why>` inside **Assumptions and Limits** (and `decisions.tsv`), and continue end to end. Stop only for irreversible security, billing, privacy, or public-contract bets.

### 3. Draft the Brief

Read [design-doc-template.md](../../assets/design-doc-template.md) and omit unused optional fields. Keep zero implementation leakage (no file trees, DB schemas, struct layouts, internal APIs, or styling).

- **Glossary & Problem:** Add a **Glossary** row only for unavoidable domain terms. Anchor **Problem & Goal** in a concrete user event, obstacle, workaround, and value over alternatives. Preserve `Why` citations, `Inference:` labels, and record gaps.
- **Solution & Scope:** Document only the current chosen solution (never `Approaches Considered`). Prefer removals, merges, and smart defaults over new settings; state v1 scope, removals, explicit non-goals, numbered **How It Works** linked to `SC<n>`/`F<n>`, **Assumptions and Limits**, and one **Next Action**.
- **Success Criteria (`SC<n>`):** Tie each row to an external verification signal (`Startup`: numerator/denominator, baseline, target, units, population, window, guardrails, or `TBD`; `Builder`: observable demo or task completion).

#### Specify Features by Example

Preserve stable `SC<n>`, `F<n>`, `F<n>-AC<m>`, and `F<n>-E<m>` IDs across updates; never reuse deleted IDs. Trace every `F<n>` to an `SC<n>` or constraint.

1. **User Story (`value -> role -> action`):** Write `To <outcome>, as a <role>, I want to <capability>` plus `Related Success Criteria`.
2. **Rules (`F<n>-AC<m>`):** State condition, actor, required behavior, units, and exact inclusive/exclusive bounds (`>`/`≥`/`≤`) in plain words. State exceptions separately.
3. **Key Examples (`F<n>-E<m>`):** Cover every `F<n>-AC<m>` across normal, **both-sides boundaries** (`9 -> 10` accepted; `10 -> 11` rejected, state unchanged), and error/recovery cases with realistic data. Pick one format per example without duplication: 5-column table (single-step default), scoped Decision Table (multi-factor matrices), or inline `Given`/`When`/`Then` (multi-step stateful flows; pair `≥ 4`-state machines with a transition table).
4. **Non-deterministic AI outputs (when applicable):** Specify representative inputs, unacceptable outputs, and user fallback paths. Never invent accuracy targets without evaluation data.

### 4. Polish, Audit, and Session Handoff

1. **Plain-language pass:** Apply [Technical Writing](../../../technical-writing/SKILL.md). Strip jargon, filler (`entity`, `artifact`), and internal skill names; keep every ID, exact bound, citation, `Inference:` label, record gap, and `TBD` intact.
2. **Single self-check (optional blind audit on high-stakes briefs):** Confirm plain readability, current-only solution, non-goals, and both-sides `F<n>-E<m>` examples. For multi-PR or high-stakes briefs, dispatch one blind `review` audit per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
3. **Deliver and hand off (Session 1 -> Session 2):** Reply inline for small features or save to `doc/<slug>/product-design.md`.
   - **`interactive`:** Highlight open `TBD` items and ask confirmation before stopping (design-only) or transitioning. For multi-phase builds, recommend starting a clean **Session 2 (Build)** from `doc/<slug>/product-design.md`.
   - **`unattended`:** Save `doc/<slug>/product-design.md` and transition directly to [Feature](feature.md) or [Custom Plan](custom-plan.md) (ideally in a fresh Build context reading only the saved brief).

### 5. Revisit an Existing Brief

Update `product-design.md` in place (use Git for history). Load [Ground Context](../capabilities/ground-context.md) if code or history drifted. Reopen only affected IDs, rerun Step 4, and confirm before coding resumes (`interactive`) or log superseded defaults (`unattended`).

## Gotchas

- Never invent thresholds (`max 10 items`) without user input (`interactive`) or an explicit `Assumed default (TBD):` tag (`unattended`).
- Never write `"Users lack an X button"` as the problem, invent weak strawman options, omit rejection boundaries, or leak implementation internals.

## Reply Format

Report: the plain-language brief (inline or saved path), open or assumed `TBD` items, blind audit notes (if run), and the next step (Session 2 handoff to [Feature](feature.md) / [Custom Plan](custom-plan.md) or stop).
