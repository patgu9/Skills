# Refactor Playbook

**You own the behavioral contract: structure changes, observable behavior must not.** Split discovered bugs or features into separate tasks; land the structural change first against a pinned contract.

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (Step 1, unclear boundaries or legacy rationale), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 4–5 wide non-code scan, disjoint multi-file edits, or independent `base..head` equivalence test), [Verify](../capabilities/verify.md) (Step 5), [Ship and PR](ship-and-pr.md) (Step 7).
- **Skip:** `product-design`, `arena`, `benchmark`, `decision-log`, `pr-triage`, and `technical-writing` (until PR drafting).

## Steps

1. **Pin current behavior before moving code:**
   - Ground boundaries and legacy rules directly or with [Ground Context](../capabilities/ground-context.md).
   - Add a characterization test, golden snapshot, or equivalence script capturing current outputs before moving code. Type checks and linting are not a behavior pin.
2. **Name the target shape:**
   - Define the core data structure that removes branches, hidden state, or illegal states as if designed today. Keep boring local code if already clear.
   - For cross-boundary refactors, trace all callers and compare `2` distinct shapes in chat before moving files.
3. **Subtract before adding:** Delete dead code, single-caller wrappers, redundant internal validators, and orphan stubs first. Revert speculative cleanups that do not serve the target shape.
4. **Move in small, green, behavior-preserving waves:**
   - Keep the behavior pin green after every step.
   - **Migrate and delete together:** Migrate every caller and delete the legacy internal API in the same wave; leave zero compatibility shims.
   - Scan strings, configs, scripts, and docs on every rename (dispatch a read-only scan per [Agent Dispatch](../../../agent-dispatch/SKILL.md) on large repos).
   - For broad disjoint mechanical edits, commit the behavior pin and subtraction wave to `HEAD` first, then dispatch isolated `worktree` workers per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
5. **Prove equivalence on the real artifact:**
   - Run the behavior pin plus an end-to-end equivalence check (diffing old-vs-new outputs or replaying fixtures) per [Verify](../capabilities/verify.md).
   - For Tier 2 multi-module refactors, include an independent `base_sha..head_sha` equivalence check during [Ship and PR](ship-and-pr.md) sign-off (or locally if no PR is opened).
6. **Verify reader-load improvement:** Confirm the final diff lowers indirection, branches, or hidden state. Revert the refactor if reader load did not improve.
7. **Order commits and deliver:** Commit subtraction first, then reshape commit(s), then follow-on cleanup—each green—and finish with [Ship and PR](ship-and-pr.md).

## Reply Format

Report: what structure changed, behavior pin used, equivalence proof receipts, reader-load improvement, anything reverted, and confirmation of zero behavior change.
