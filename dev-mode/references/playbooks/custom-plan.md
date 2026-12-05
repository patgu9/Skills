# Custom Plan Playbook

**You own multi-phase risk ordering, session boundaries, and audit trail.** Match this playbook for large, cross-cutting, multi-PR, `unattended`, or unmatched engineering work.

- **Load only when triggered:** [Product Design](product-design.md) (Phase A, mid-trace product gaps), [Ground Context](../capabilities/ground-context.md) (Phase A, unclear codebase or history), [Prototype](prototype.md) (Phase B, empirical forks), [Arena](../capabilities/arena.md) (Phase A/B, contested one-way doors), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Phase B–C delegation, parallelism, or blind plan audit), [Decision Log](../capabilities/decision-log.md) (Phase B–C when running now), [Technical Writing](../../../technical-writing/SKILL.md) (Phase B plan file only), [Verify](../capabilities/verify.md) / [Benchmark](../capabilities/benchmark.md) (Phase C final proof), [Ship and PR](ship-and-pr.md) (Phase C stack delivery).
- **Skip:** Any capability or playbook whose phase has not started.

## Phase A: Frame and Gate

Do not edit production code until these three items are explicit:

1. **Falsifiable done predicate:** State executable pass/fail checks on the real product (incorporating all `SC<n>` rows if `product-design.md` exists). Close unsettled user-visible bounds through [Product Design](product-design.md) (`interactive`: confirm `TBD`s; `unattended`: log `Assumed default (TBD):`).
2. **Quantified scope and blockers:** Use direct reads or [Ground Context](../capabilities/ground-context.md) to state rough unit count, affected subsystems, external dependencies, and risks.
3. **Risk-scaled rigor:** Assign heavier gates ([Arena](../capabilities/arena.md), [Interrogate](../capabilities/interrogate.md), full non-author verifier panel) to one-way doors and high-blast-radius changes; keep reversible steps lean.

- **`interactive`:** Present Phase A framing before starting a multi-hour or multi-PR run.
- **`unattended`:** Log Phase A framing in `decisions.tsv` and proceed automatically across reversible phases.

## Phase B: Design the Execution Plan

1. **Settle empirical forks first:** Run [Prototype](prototype.md) for choices an experiment can settle. Reserve non-empirical preference calls for the user (`interactive`) or log recommended defaults (`unattended`).
2. **Sequence riskiest-unknown-first:** Order atomic, independently landable units (or PRs) so shared types, scaffold, and verification harnesses land before feature waves.
3. **Capture baseline and commit prerequisites:** Record pre-change baseline outputs/metrics and commit shared scaffolding plus the harness to `HEAD` before any `worktree` fan-out.
4. **Plan safe parallelism and clean sessions:** Partition disjoint seams into separate worktrees per [Agent Dispatch](../../../agent-dispatch/SKILL.md) (record the 4-item throughput checkpoint). For multi-phase or multi-PR work, separate **Session 1 (`Spec`)**, **Session 2 (`Build`)**, and **Session 3 (`Verify & Ship`)** using on-disk artifacts (`product-design.md`, plan file, `decisions.tsv`, `branch + PATCH_ID`).
5. **Plan-only vs. running now:**
   - **Optional blind plan audit (high-stakes):** Dispatch a read-only `review` auditor per [Agent Dispatch](../../../agent-dispatch/SKILL.md) to stress-test PR boundaries, shared writes, dependency order, and done predicates.
   - **Plan-only request:** Skip planning for trivial 1–2 file edits (state why and stop). Otherwise write one concise plan file using [Technical Writing](../../../technical-writing/SKILL.md) with PR landing order, dependency graph, and per-PR checklists (dependencies, files, single change, observable result, verification; mark UI PRs human-review-gated), then hand back the path and stop (`interactive`).
   - **Running now:** Add concrete units to your task tracker and open [Decision Log](../capabilities/decision-log.md) (`decisions.tsv`).

## Phase C: Run, Audit, and Harden

1. **Run unit-by-unit loops:** Build each unit in minimal verified increments (dispatching disjoint Tier 2/3 slices per [Agent Dispatch](../../../agent-dispatch/SKILL.md)), keep or revert cleanly, and log one row in `decisions.tsv`.
2. **Patrol long-running waves by side effects:** Inspect real commits, artifact outputs, or `decisions.tsv` growth rather than process presence; cancel and replace stalled delegates once per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
3. **Enforce strict verdicts:** Mark every unit `VERIFIED`, `NOT VERIFIED`, or `INCONCLUSIVE`. Never pass `INCONCLUSIVE`; fix broken gates in their own commit, and require two-signature sign-off to relax any gate.
4. **Verify whole and encode recurring fixes:**
   - Prove the integrated tip against the Phase A done predicate per [Verify](../capabilities/verify.md) (and [Benchmark](../capabilities/benchmark.md) if metric-gated).
   - Audit `decisions.tsv` per [Decision Log](../capabilities/decision-log.md) (including independent trail review for high-stakes or `unattended` runs).
   - **Encode lessons in structure:** If the same class of mistake occurs twice, block it with types, lint, CI, or a reusable script instead of adding prose reminders.
5. **Deliver with stack governance:** Ship each unit or PR through [Ship and PR](ship-and-pr.md) using unified `PATCH_ID` sign-off and contiguous `PASS` `ceiling` gating (`unattended` opens Draft PRs if assumed `TBD`s remain).

## Reply Format

Report: phases or PR dependency graph, autonomy mode and rigor level, `decisions.tsv` path (if run), verified receipts against Phase A predicates, independent audit `Attention` notes (if run), and open or assumed items.
