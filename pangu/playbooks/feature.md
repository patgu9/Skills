# Feature implementation

Build a new capability through five gates. The main thread owns design, diff review, and integration. Workers edit all production and test code in isolated worktrees under [agent-dispatch](../../agent-dispatch/SKILL.md).

## Gate 1. Product contract

Run [product-design](../../product-design/SKILL.md) first if user-visible interactions, core flows, or external contracts change without a settled contract. Skip it for small non-interactive features with clear scope or settled contracts.

## Gate 2. Architecture

Complete [architect](../../architect/SKILL.md) before anyone writes code, even for small features. Escalate large, contested, or multi-shape designs to [arena](../../arena/SKILL.md) first.

## Gate 3. Throughput checkpoint and prerequisites

1. Record the 4-item Throughput Checkpoint from [agent-dispatch](../../agent-dispatch/SKILL.md) and update it at phase boundaries.
2. Assign code-coupled edits to one `implementation` owner. Reserve parallel fan-out for disjoint files or independent workstreams.
3. Have a prerequisite `implementation` or `test` worktree worker commit any zero-logic shared types, unimplemented starter stubs, or test helpers with the scaffolding override in [the worker rules](../worker.md) keeping suites green. Review and integrate to `HEAD`.

## Gate 4. Implement with TDD

Dispatch `implementation` worktree workers with `Worker Rules` under [tdd](../../tdd/SKILL.md). Start a fresh worker per fix round and never chain interrupts. For high-risk features, an independent `test` worker may commit Red tests first.

1. Derive Red tests from `F<n>-AC<m>`, `F<n>-E<m>`, and `architect` signatures (or settled scope and `architect` signatures when `product-design` was skipped).
2. Commit Red tests while failing, then commit minimal Green code separately, then refactor in green commits.
3. When improving a shared component or helper, port the improvement to every consumer and verify each consumer.

## Gate 5. Integrate and verify

1. Inspect `git log -p` in the main thread for TDD commit order, small verifiable commits, and diff quality.
2. Finish via [pangu](../SKILL.md)'s shared delivery sequence: integrate reviewed commits onto the task's working branch (create one from trunk when a PR is planned) and run [verify](../../verify/SKILL.md) on the real runtime channel. Escalate contested designs to [interrogate](../../interrogate/SKILL.md) inside `verify` Step 5. Enter [ship](../../ship/SKILL.md) only when delivery is requested after `PASS` or `PASS+NOTES`.

## Report the outcome

Include what you built, each design choice with reason, a tradeoffs table if multiple alternatives were weighed, the Throughput Checkpoint, and any open decisions or follow-ups.
