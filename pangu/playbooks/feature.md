# Feature implementation

Build a new capability through five gates. The main thread owns design, diff review, and integration. Workers edit all production and test code in isolated worktrees under [agent-dispatch](../../agent-dispatch/SKILL.md).

## Gate 1. Product contract

Explicitly record `product-design: RUN` or `product-design: EXEMPT (<exact matched skip rule>)` against [product-design](../../product-design/SKILL.md#when-to-run-and-status-values) before advancing to Gate 2 (and re-evaluate if mid-flight scope changes introduce new triggers or touch an `Agreed` contract). When `RUN`, complete it first; when `EXEMPT`, settle any reversible external surface, `Assumed default (TBD):` entries, and Pre-ship outcome checks in `architect`.

## Gate 2. Architecture

Complete [architect](../../architect/SKILL.md) and present its full labeled [settled architecture handoff](../../architect/SKILL.md#present-the-settled-architecture) (`product-design` and `arena` gates, candidate comparison, concrete types/wire/packaging contracts, test seam, explicit file scope, `Assumed default (TBD):`, and Pre-ship checks) in the main thread **before** dispatching the first — or any scope-changed replacement — implementation worker, even for small features (never hiding those specifics only inside the worker prompt). Evaluate [arena](../../arena/SKILL.md#when-to-run-and-exemptions) before picking a winning shape.

## Gate 3. Throughput checkpoint and prerequisites

1. Explicitly record all 4 labeled items of the [Throughput checkpoint](../../agent-dispatch/SKILL.md#throughput-checkpoint) in the main thread before dispatching workers, and rewrite them at phase or scope-change boundaries.
2. Assign code-coupled edits to one `implementation` owner. Reserve parallel fan-out for disjoint files or independent workstreams.
3. Sequence any zero-logic shared types, compile-only starter stubs, or test helpers per [architect](../../architect/SKILL.md#sequence-foundations-and-hand-off) and [tdd](../../tdd/SKILL.md#proof-by-change-type) (separate prerequisite worker for parallel fan-out; first commit inside a single-owner slice).

## Gate 4. Implement with TDD

Dispatch `implementation` worktree workers with `Worker Rules` under [tdd](../../tdd/SKILL.md). Start a fresh worker per fix round and never chain interrupts. For high-risk features, an independent `test` worker may commit Red tests first.

1. Derive Red tests from `F<n>-AC<m>`, `F<n>-E<m>`, and `architect` signatures (or settled scope and `architect` signatures when `product-design` was skipped).
2. Commit Red tests while failing, then commit minimal Green code separately, then refactor in green commits.
3. When improving a shared component or helper, port the improvement to every consumer and verify each consumer.

## Gate 5. Integrate and verify

1. Inspect `git log -p` in the main thread for TDD commit order, small verifiable commits, and diff quality.
2. Finish via [pangu](../SKILL.md)'s shared delivery sequence: integrate reviewed commits onto the task's working branch (see [Task branch isolation](../SKILL.md#task-branch-isolation)) and run [verify](../../verify/SKILL.md) on the real runtime channel (which also handles `interrogate` escalation in Step 5 and `safe` worktree cleanup in Step 6). Enter [ship](../../ship/SKILL.md) only when delivery is requested after `PASS` or `PASS+NOTES`.

## Report the outcome

Include what you built, each design choice with reason, a tradeoffs table if multiple alternatives were weighed, the phase-updated Throughput Checkpoint, any `Assumed default (TBD):` entries, and any open decisions or follow-ups. Include the [compact verification audit block](../../verify/SKILL.md#step-6-record-the-verdict-and-hand-off).
