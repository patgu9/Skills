# Run large and autonomous workstreams

Use this playbook for authorized unattended runs and large cross-cutting tasks matching no narrower playbook.

## Frame the run

Explicit authority to work continuously through multiple PRs starts an `unattended` run, even for local-only work. Keep that mode across phases and handoffs within the approved bounds.

Lock five parameters before inspecting or editing code:

- **Done predicate.** One falsifiable check proving completion.
- **Scope size.** Subsystems, files, and PR queue included.
- **Rigor level.** Required verification bar per unit.
- **Publication authority.** Default `local-only`. Use `publish-pr` only when the user explicitly requested remote PRs.
- **Merge authority.** Default `no-merge`. Enable `auto-merge` only for named queue items with explicit user merge authority.

Planning alone grants no execution authority. Check publication, merge permission and required human approval independently under [Ship](../../ship/SKILL.md#entry-and-merge-gates). Stay within the approved queue.

## Plan and log decisions

Split work into atomic, verifiable units ordered riskiest unknown first:

1. Record `unattended`, the five bounds, authority sources and review requirements in the existing [decision log](../../decision-log/SKILL.md). Pass its resolved path to each handoff. On resume, reconcile these rows with current instructions and Git before continuing. Append changes.
2. Apply the [product decision](../../product-design/SKILL.md#when-to-run-and-status-values) in `unattended` mode before planning.
3. Settle [top-level architecture](multi-phase-plan.md#settle-top-level-architecture) before decomposing units. Run [architect](../../architect/SKILL.md) for cross-boundary changes.
4. Assign disjoint file sets to parallel workstreams. Apply [Batch coordination](../../agent-dispatch/SKILL.md#batch-coordination) for dependencies, capacity, status and delivery decisions across sessions or competing builds.
5. Branch independent PRs off trunk. Stack only when a PR depends on a lower PR. Restack upper agent-owned non-shared branches locally using [ship](../../ship/SKILL.md#transplant-a-stacked-branch), pushing only under `publish-pr` (never push under `local-only`).

## Advance one unit

1. Hold dependent writers until each prerequisite has a non-author `PASS` or `PASS+NOTES` on the integrated head used as their base. Recheck after a base change. Independent units can proceed.
2. For each feature unit, including the first, refresh [Gates 1–3](feature.md#gate-1-product-contract) against the current scope and base before dispatching any writer. Follow [Gate 4](feature.md#gate-4-implement-with-tdd) for each attempt and [Gate 5](feature.md#gate-5-integrate-and-verify) before advancing.
3. Append per-unit decisions and proof to the same [decision log](../../decision-log/SKILL.md). Include unit ID, dependencies, revision, base and head, design and verification receipt paths, verdict, blockers, open assumptions and any delivery or review evidence. Require [delivery verification](../../verify/SKILL.md#feature-verification-manifest) for the full feature at final handoff.

## Execute and verify in parallel

Dispatch disjoint workstreams to parallel worktree workers under [agent-dispatch](../../agent-dispatch/SKILL.md):

- Enforce [tdd](../../tdd/SKILL.md) on every production edit, reverting changes that do not advance the Done predicate.
- Verify every unit with non-author verification through [verify](../../verify/SKILL.md).
- Never disable a check or bypass forge approval. Relax a repo-level gate only with verifier proof plus user approval (or pre-authorized run bounds countersigned in the decision log and flagged `Assumed default (TBD)` in the PR and report).
- Fix mid-run supporting blockers (broken checks, flaky verifiers, tooling failures) via `implementation` worktree workers under `tdd` and `verify`. Publish out-of-band PRs only under approved queue or explicit publication authority.
- Change approaches after repeated failures instead of repeating failed tweaks. Report a dead end if no viable path remains, and never relax the Done predicate.

## Monitor liveness with native events

Wait reactively using T3 tools (never shell `sleep` loops):

- Call `watch_pull_request` for PR wakes and route them to [pr-babysit](pr-babysit.md). If `watch_pull_request` is unavailable, report a blocked monitoring status and stop.
- On multi-hour runs, schedule periodic liveness audits with `schedule_task` (`freshSession` or `bindToCurrentThread`) and record every schedule ID for teardown.
- Answer workers paused on the main thread or approval gates. Cancel stalled workers with `task_cancel` and replace at most once.

## Land or hand back

Green CI alone never authorizes a merge.

| Publication and merge authority | Terminal action |
| --- | --- |
| `local-only` | Verify every unit locally via [verify](../../verify/SKILL.md) and stop with a verified local handoff. Never push or open PRs. |
| `publish-pr` + `no-merge` | Publish verified PRs via [ship](../../ship/SKILL.md). Leave PRs with unresolved `Assumed default (TBD)` as draft (`"draft awaiting confirmation"`). Stop when every PR is merge-ready or `"draft awaiting confirmation"`. |
| `publish-pr` + `auto-merge` | Fetch trunk, apply trunk rules below, and land cleared PRs via [Ship preflight](../../ship/SKILL.md#run-the-preflight). Hold drafts and PRs awaiting required human approval. |

Trunk rules during `auto-merge` prep:

- **Routine trunk moves.** Do not rebase blindly.
- **Untested intersections.** When conflicts, dual-side file edits, or changed CI rules apply, rebase and re-verify locally before pushing per [ship](../../ship/SKILL.md#transplant-a-stacked-branch).
- **Shared lockfile edits.** Run a frozen install on the merge result and verify changed packages resolve identically. Skip rebase if it passes. Otherwise rebase locally to repair, re-verify via [verify](../../verify/SKILL.md), push with `--force-with-lease=<branch>:<expected-remote-sha>`, and wait for fresh green CI.
- **Trunk caller drift.** Run patch checks on the merge result when trunk changed a caller or dependency.
- **Repeated collisions.** Hold and serialize colliding PRs if trunk forces a third rebase past merge prep.

## Terminal teardown and audit

On every terminal exit (completion, handback, or user stop): cancel active workers with `task_cancel`, call `unwatch_pull_request` for every watched PR, and disable or delete every recurring `schedule_task` created for this run. Run the cross-vendor audit in [decision-log](../../decision-log/SKILL.md) on the resolved log path, write a catch-up summary, and hand back control.
