# Formal Verification — Maintain (Sync After Drift)

**You own keeping formal checks synced with real code.** A stale proof passing on old code shape is a false proof. Edit **only** verification files (models, harnesses, properties, verify skill). Never edit product code unless asked, and never weaken properties to pass.

Pick one outcome per check: `in sync`, `updated`, `bug` (may combine as `updated + bug`), or `blocked`.

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (Step 2 `Why` evidence for intentional contract changes), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 2 wide drift scan; Step 4 slow solvers or isolated scratch breaks), [Verify](../capabilities/verify.md) (Step 4 mutation proof), [Technical Writing](../../../technical-writing/SKILL.md) (Step 5 updated skill/PR prose), [Ship and PR](ship-and-pr.md) (Step 5 separate verification PR).
- **Skip:** `product-design`, `arena`, `benchmark`, `interrogate`, `pr-triage`, and `decision-log`.

## Steps

1. **Locate checks and run as-is:** Read the project's formal verification skill(s) and record covered paths, properties, bounds, run command, and sync commit SHA (if missing, use the last commit touching the verification files and state that). Run each check before editing.
2. **Audit every code change since the sync commit:** Diff covered files from sync commit to `HEAD`, trace renamed/split/moved functions, and scan for new callers touching guarded state (dispatch read-only drift scans per [Agent Dispatch](../../../agent-dispatch/SKILL.md) for wide ranges). Classify each change:
   - `No effect` (verified against the model/harness, not commit prose).
   - `Verification drifted` (atomicity split, new/removed branch, moved guard, changed range).
   - `Promise changed on purpose` (verify with [Ground Context](../capabilities/ground-context.md) from tests, changelog, or commits).
   - `Promise may be broken` (code changed with no evidence of intentional contract change).
3. **Align models to code before rerunning:** Update models and harnesses to real `file:line` code first—never tune to chase green. Update a property only for an evidenced intentional contract change (recording old wording, new wording, and evidence). Note any bound reductions explicitly.
4. **Rerun and judge honestly:** Dispatch slow solvers to isolated async `worktree` runs per [Agent Dispatch](../../../agent-dispatch/SKILL.md) when runtime blocks main-thread work.
   - **Pass:** Run targeted scratch breaks (isolated `worktree` per [Agent Dispatch](../../../agent-dispatch/SKILL.md), or local for one fast check) proving the updated check still catches real bugs.
   - **Fail:** Replay every counterexample step against real code. Fix impossible modeling steps and note them. If every step is reachable, report a real **`bug`** naming the introducing commit, code-term steps, user harm, and cheap repro output without committing product edits.
5. **Advance sync SHA and ship separately:** Update the sync commit SHA (skip for `blocked`), verify the rerun command cleanly, and deliver verification edits in their own PR through [Ship and PR](ship-and-pr.md).

## Reply Format

Report: outcomes (`in sync`/`updated`/`bug`/`blocked`), commits reviewed, mutation proof showing failure on broken code, plain-language bug counterexamples (if any), and the exact rerun command.
