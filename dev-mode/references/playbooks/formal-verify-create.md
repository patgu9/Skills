# Formal Verification — Create (`formal-verify-<area>`)

**You own mathematical-scope proof for high-cost invariants.** Match this playbook when unit or integration tests cannot reliably cover concurrency races, retries, leases, state machines, parsers, or memory/unsafe invariants. For syncing existing checks after code changes, use [Formal Verify Maintain](formal-verify-maintain.md).

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (Step 1, unclear invariants or paths), [Verify](../capabilities/verify.md) (Step 5 mutation proof), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 5 isolated mutations or slow solvers), [Technical Writing](../../../technical-writing/SKILL.md) (Step 4 generated skill prose), [Ship and PR](ship-and-pr.md) (committing verification files separately from product code).
- **Skip:** `product-design`, `arena`, `benchmark`, `interrogate`, `pr-triage`, and `decision-log`.

## Steps

1. **Choose the highest-harm target from code:** Load [Ground Context](../capabilities/ground-context.md) if paths are unclear. Pick the highest-harm promise tests rarely reach—never the easiest function to model.
2. **Match tool to invariant:** Pick the cheapest developer-rerunnable tool and state why: **TLA+/TLC** (default for races, retries, distributed/state-machine protocols), **Kani / CBMC / Z3** (all-input code properties; fall back to property-based fuzzing over real code—never a toy model), or **Lean 4** (unbounded proofs).
3. **Hold seven non-negotiable quality bars:**
   - **True to code:** Map every model step or proof obligation to real `file:line` using repo names; keep one indivisible code step as one model step.
   - **Able to fail:** Prove every property catches a real bug by showing failure on a broken variant (removed guard, reordered step, or dropped lock).
   - **Findings stay findings:** If current code breaks a property, report the counterexample in code terms. Never weaken the property or edit product code unless asked.
   - **Honest scope:** State exact bounds, assumptions, and uncovered paths.
   - **Readable without the tool:** State each property and user harm in one plain sentence; include a Mermaid statechart of the shortest violation path for state-machine/TLA+ models.
   - **Cheap to rerun:** Expose one repeatable command with a pinned or documented tool version.
   - **Tracked sync commit:** Record covered files/symbols and the exact **sync commit SHA** matching code.
4. **Generate `<project-skills-dir>/formal-verify-<area>/SKILL.md`:** Apply [Technical Writing](../../../technical-writing/SKILL.md) with zero placeholders. Include YAML frontmatter (`name`, `disable-model-invocation: true`, `description`), covered paths/symbols, sync commit SHA, exact run command, bug-vs-modeling triage rules, and sync-commit advancement rules.
5. **Prove the skill cold before handoff:** Run the generated skill on a scratch break in real code per [Verify](../capabilities/verify.md) to confirm failure, and verify the clean baseline returns only expected results. Dispatch multiple mutations or slow solvers (`TLC`, `Kani`, `CBMC`, `Lean 4`) in isolated `worktree` runs per [Agent Dispatch](../../../agent-dispatch/SKILL.md).

## Reply Format

Report: generated skill path, target and tool rationale, bounds and uncovered scope, mutation proof showing each check fails on broken code, any real bugs found, and the exact rerun command.
