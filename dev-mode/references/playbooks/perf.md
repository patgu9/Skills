# Performance and Metric Optimization Playbook

**You own measurement integrity.** Never optimize from source reading without profiling, and never keep a tweak that does not beat noise. Covers both one-off fixes and multi-iteration hillclimbs.

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (Step 1, unclear critical path or tuning history), [Benchmark](../capabilities/benchmark.md) (Step 2 & 5), [Decision Log](../capabilities/decision-log.md) (Step 2, hillclimb or `unattended`), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 1 bulky profile, Step 4 parallel hypotheses, Step 5 benchmark audit), [Ship and PR](ship-and-pr.md) (Step 5, shipping code).
- **Skip:** `product-design`, `arena`, `pr-triage`, and `technical-writing` (until PR drafting).

## Steps

1. **Ground workload and profile:**
   - Reproduce the slowness, leak, or resource spike on a realistic workload (matching size, state, and concurrency). Load [Ground Context](../capabilities/ground-context.md) if critical-path flow or existing tuning thresholds are unclear.
   - For bulky captured profiles (`cpuprofile`, trace, heap snapshot, spindump), dispatch read-only parsing per [Agent Dispatch](../../../agent-dispatch/SKILL.md), summarize with a script/SQLite, and map hot frames to `file:line`.
   - If the user asked for diagnosis only, stop here and report the cited bottleneck without editing code.
2. **Build, vet, and freeze the harness:**
   - Create one repeatable command emitting the target metric across **`N ≥ 5` alternating runs** (reporting median, range, error count, and work-done count).
   - Prove sensitivity with contrasting workloads, vet the baseline against [Benchmark](../capabilities/benchmark.md), freeze the harness, and record baseline plus a green regression run.
   - For hillclimbs (`≥ 3` planned iterations or a target threshold), set a stop predicate (target gain + iteration floor) and open [Decision Log](../capabilities/decision-log.md) (`decisions.tsv`).
3. **Rank trace-backed hypotheses:** Tie every hypothesis to profile evidence, ordered cheapest mantra first: `1. Don't do it` → `2. Don't do it again` → `3. Do it less` → `4. Do it later` → `5. Do it off the wait path` → `6. Do it concurrently` → `7. Do it cheaper`.
4. **Loop one hypothesis at a time:**
   - For cross-boundary edits, compare `2` shapes in chat first. For parallel independent hypotheses, commit the frozen harness to `HEAD` and dispatch `worktree` workers per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
   - Measure before and after on the frozen harness and run the regression gate.
   - **Strict keep/revert:** Keep only changes that beat noise and stay green (or simplifications holding the number steady). Revert everything else completely. Commit one accepted win per commit and log every attempt in `decisions.tsv` during hillclimbs.
   - On a plateau (consecutive rejects), pivot mantra category or re-profile the new bottleneck. Never relax the stop predicate.
5. **Vet final numbers and deliver:**
   - Rerun [Benchmark](../capabilities/benchmark.md) on baseline vs. final tip and inspect before/after profiles.
   - For high-stakes claims or hillclimbs, dispatch an independent benchmark auditor per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
   - Ship with exact numbers, `N`, median, range, limiter, and artifact paths through [Ship and PR](ship-and-pr.md).

## Reply Format

Report: target metric and stop predicate, baseline-to-final delta (`N`, median, range, limiter), benchmark verdict, kept vs. reverted iterations (`decisions.tsv` path if used), artifact paths, and next best idea.
