# Feature implementation

Build a new capability through five gates. The main thread owns design, diff review, and integration. Workers edit all production and test code in isolated worktrees under [agent-dispatch](../../agent-dispatch/SKILL.md).

## Gate 1. Product contract

Start the [scope revision](../../agent-dispatch/SKILL.md#feature-design-check) and apply [product-design](../../product-design/SKILL.md#when-to-run-and-status-values). Record `product-design: RUN`, `REUSE` or `EXEMPT` with evidence in the main thread. Complete the selected route before Gate 2.

## Gate 2. Architecture

Evaluate [arena](../../arena/SKILL.md#when-to-run-and-exemptions) before choosing a design. Complete [architect](../../architect/SKILL.md) and present its [settled architecture handoff](../../architect/SKILL.md#present-the-settled-architecture) in the main thread for this revision, even for small or product-exempt features.

## Gate 3. Throughput checkpoint and prerequisites

1. Explicitly record all 4 labeled items of the [Throughput checkpoint](../../agent-dispatch/SKILL.md#throughput-checkpoint) in the main thread before dispatching workers, and rewrite them at phase or scope-change boundaries.
2. Assign code-coupled edits to one `implementation` owner. Reserve parallel fan-out for disjoint files or independent workstreams.
3. Sequence any zero-logic shared types, compile-only starter stubs, or test helpers per [architect](../../architect/SKILL.md#sequence-foundations-and-hand-off) and [tdd](../../tdd/SKILL.md#proof-by-change-type) (separate prerequisite worker for parallel fan-out; first commit inside a single-owner slice).

## Gate 4. Implement with TDD

Pass the [feature design check](../../agent-dispatch/SKILL.md#feature-design-check) before any feature writer starts, including prerequisite and Red work. Dispatch `implementation` worktree workers with `Worker Rules` under [tdd](../../tdd/SKILL.md). Start a fresh worker per fix round. An independent `test` worker may commit Red tests first.

1. Derive Red tests from `F<n>-AC<m>`, `F<n>-E<m>`, and `architect` signatures (or settled scope and `architect` signatures when `product-design` was skipped).
2. Commit Red tests while failing, then commit minimal Green code separately, then refactor in green commits.
3. When improving a shared component or helper, port the improvement to every consumer and verify each consumer.

## Gate 5. Integrate and verify

1. Inspect `git log -p` in the main thread for TDD commit order, small verifiable commits, and diff quality.
2. Run the [design integration check](../../agent-dispatch/SKILL.md#feature-design-check) for each attempt before accepting its head. Integrate reviewed commits on the [task branch](../SKILL.md#task-branch-isolation).
3. Run [Verify](../../verify/SKILL.md) on the real channel with the [feature verification manifest](../../verify/SKILL.md#feature-verification-manifest). For authorized delivery, require a delivery `PASS` or `PASS+NOTES` and run the [Ship preflight](../../ship/SKILL.md#run-the-preflight).

## Report the outcome

Include what you built, each design choice with reason, a tradeoffs table if multiple alternatives were weighed, the phase-updated Throughput Checkpoint, any `Assumed default (TBD):` entries, and any open decisions or follow-ups. Include the [compact verification audit block](../../verify/SKILL.md#step-6-record-the-verdict-and-hand-off).
