# Bugfix Playbook

**You own runtime diagnosis, root-cause fix, and proof.** Every shipped line must trace to runtime evidence. Speculative guards are hypotheses—revert them if evidence refutes them.

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (Step 2, unclear subsystem or regression history), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 2 parallel probes/`git bisect`; Step 5 disjoint Tier 2 fix; Step 6 local-only non-author verification), [Verify](../capabilities/verify.md) (Step 4 & 6), [Ship and PR](ship-and-pr.md) (Step 7).
- **Skip:** `product-design`, `arena`, `benchmark`, `decision-log`, `pr-triage`, and `technical-writing` (until PR drafting).

## Steps

1. **Reproduce personally on the matching surface:**
   - Trigger the defect yourself against the real CLI, app, API, or test harness.
   - Ask the user to reproduce only when the surface is unreachable from your environment, stating the exact blocker.
   - Tighten preconditions or add temporary instrumentation until the defect reproduces reliably.
2. **Binary-search the root cause:**
   - Inspect code paths and git/PR history ([Ground Context](../capabilities/ground-context.md)) before guessing.
   - Form competing hypotheses, pick the split cutting the most search space, and gather runtime evidence. Dispatch isolated `worktree` probes or `git bisect run` per [Agent Dispatch](../../../agent-dispatch/SKILL.md) when `2–3` hypotheses need instrumentation.
   - **Premise Questioning Rule:** If two fixes sharing one premise fail the same check, stop immediately, state the premise explicitly, and test that premise directly before writing a third fix.
3. **Plan the smallest root-cause fix:**
   - Fix the first divergence point instead of masking downstream symptoms.
   - For cross-boundary fixes, trace all callers and compare `2` distinct shapes in chat before editing.
4. **Write a failing test first when cheap (TDD):**
   - Add the smallest test failing for the exact root cause and passing the Two-Mutation Filter in [Verify](../capabilities/verify.md).
   - Skip unit-test-first if it needs brittle mocks; use the closest executable repro command instead and state why.
   - Commit the failing test to `HEAD` before any `worktree` fan-out.
5. **Implement cleanly:** Keep Tier 1 and coupled fixes direct; dispatch disjoint Tier 2 fixes per [Agent Dispatch](../../../agent-dispatch/SKILL.md). Keep the diff minimal and evidence-backed.
6. **Verify on the original surface:**
   - Run the exact Step 1 repro and confirm it passes per [Verify](../capabilities/verify.md). Remove all temporary instrumentation and run regression checks.
   - Defer non-author sign-off to [Ship and PR](ship-and-pr.md) (one unified check per `PATCH_ID`), or run it here only for local-only Tier 2/3 fixes with no PR.
7. **Order commits and deliver:** Land the failing test commit before the fix commit when added, then finish with [Ship and PR](ship-and-pr.md).

## Reply Format

Report: what broke, verified root cause (`file:line`), minimal fix, and verbatim failing-then-passing reproduction receipts.
