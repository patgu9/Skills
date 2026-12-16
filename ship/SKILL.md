---
name: ship
description: "Create standalone PRs and land verified stacks after verify passes, with atomic commits, brief PR descriptions, patch-integrity checks, and bottom-up merge confirmation. Use /ship or route from pangu."
disable-model-invocation: true
---

# Ship

Deliver verified changes as ready PRs and land authorized stacks bottom-up. Run `/ship` directly or from `pangu` after [the verify skill](../verify/SKILL.md) passes.

## Entry and merge gates

- For batch work, apply the [Batch coordination](../agent-dispatch/SKILL.md#batch-coordination) decision rollup before publication, promotion or merge. Its draft-only result overrides the ready default.
- Require a non-author `PASS` or `PASS+NOTES` verdict from [the verify skill](../verify/SKILL.md) for every PR. Never accept green CI or bot approval in its place.
- Confirm authority for the specific action and PR. Require explicit user permission to merge. Separately check the plan and repository rules for required human review and obtain that approval on the current head.
- Only the main thread calls `watch_pull_request` and `unwatch_pull_request`. Workers never do. Call `unwatch_pull_request` for every watched PR before handing back on any stop, pause, mismatch, stall, or ceiling.

## Run the preflight

Immediately before each action, run [check_ship_gate.py](scripts/check_ship_gate.py) with Python 3.9+ in the delivery checkout. Fetch the intended target and read fresh forge data, including the actual PR base and head. Use the target branch's fetched ref or full tip SHA. Check that it matches the intended trunk or parent. Repeat after any change. The read-only CLI checks local Git and supplied JSON. It cannot authenticate authority, reviews, decision evidence or inventory completeness, or intercept skipped checks. Audit those inputs and retain the output. Stop on any nonzero exit.

Supply `authority` for the requested action only, and list unresolved decisions as strings in `open_decisions` (`[]` when clear).

- Use `publish` for a ready PR or push to one, and `draft` for draft publication or updates. Only a draft can have open decisions.
- Use `ready` for promotion and `merge` for landing. Both require `pr_head` from the latest PR read. Merge also requires boolean `human_review_required` and, when true, `human_approved: true` from separate review evidence.
- Use [the separate deletion check](#protect-dependent-prs) for branch cleanup.

Set `SKILLS` to the Skills checkout and save Verify's audited delivery object as `verify.json` outside the tracked changes. It contains `verdict` (`PASS` or `PASS+NOTES`), `scope` (`delivery`), `base`, `head` and `patch_id` as full strings. These examples assume separate authority for each action, no open decisions and a confirmed required approval for merge. Set `PR_HEAD` from the fresh forge read.

```sh
gate="$SKILLS/ship/scripts/check_ship_gate.py"
python3 -B "$gate" publish <<JSON
{"authority":"publish","target":"origin/main","open_decisions":[],"verification":$(cat verify.json)}
JSON

python3 -B "$gate" merge <<JSON
{"authority":"merge","target":"origin/main","open_decisions":[],"verification":$(cat verify.json),
 "pr_head":"$PR_HEAD","human_review_required":true,"human_approved":true}
JSON
```

## Shape atomic commits

Prepare a clean commit history on the PR's target base branch (trunk, or the parent PR's branch in a stack), excluding unrelated work:

- Order Red failing tests before Green fixes for behavior additions and bug fixes.
- Commit code subtraction before reshape commits.
- Commit the benchmark baseline before optimization commits.
- Whenever extracting or transplanting commits onto a clean base (such as `origin/<trunk>`), record `git rev-parse <trunk>` beforehand, run `git rebase --no-update-refs --onto <new-base> <old-base> <branch>` (so a global `rebase.updateRefs = true` setting never silently rewrites `<trunk>` or drops unrelated local commits), and verify afterward that `<trunk>` still points to its original SHA and holds no unmerged PR commits.

## Verify patch integrity

After shaping commits, check symbol and hunk context and commit order. [Run the preflight](#run-the-preflight) against the full merge base of the fetched target and actual `HEAD`. It compares both full SHAs and the whitespace-sensitive `git patch-id --verbatim` for the entire diff. A slice, a later baseline or an extra documentation commit invalidates the old receipt.

- Route back to [verify](../verify/SKILL.md) if production code, tests, scripts, or lint config changed, or if a rebase altered hunk meaning or affected base callers.
- Apply [Verify's re-verification depth](../verify/SKILL.md#re-verification-depth) after any change. Even a permitted carry-forward needs a refreshed delivery receipt for the new range and patch, with the prior proof and reason recorded. For build-equality carry-forward on wording edits in built files, report each noise kind (differences between two builds of the verdict SHA, or embedded SHAs) and affected files.
- Before pushing a PR, if CI is configured (such as `.github/workflows/`), confirm CI target-environment parity per [verify](../verify/SKILL.md#step-4-run-independent-verification).
- Run local patch-integrity checks before pushing, then require fresh green CI on the pushed SHA before declaring merge readiness or merging.

## Open or promote a PR

Use T3 Code PR tools to publish and describe the PR:

- For each split PR, first check out its own branch in the worktree used by T3. Confirm `git branch --show-current`, `HEAD` and the target, then [run the preflight](#run-the-preflight) for that layer before `pull_request_create`. Set a stacked PR's base to its parent branch. After every push to an existing PR, make your next call `link_pull_request` (or `link_pull_requests` for a stack).
- Open ready (`draft: false`) by default. Open a draft when requested or when any decision remains unresolved, including `Assumed default (TBD)`. List open decisions at the top of the PR body.
- To promote an existing draft PR after gates clear, read it first and call `pull_request_update` with `ready: true`. Never rely on `pull_request_create` to clear draft status on an existing PR.
- Format the PR title as `type(scope): subject`, naming a real carrying symbol when one exists.
- Keep the PR body under 40 lines, cleaned with [technical-writing](../technical-writing/SKILL.md) and [unslop](../unslop/SKILL.md). Use only non-empty `##` headings in exact order: `Why`, `What changed`, `Scope`, `Tradeoffs`, `Blast radius`, `Verification`. Include only rejected alternatives a reviewer would ask about under `Tradeoffs`. Link long logs, traces, or tables instead of pasting them.

PR creation alone does not start monitoring. Before monitoring CI or reviews, load [PR babysit](../pangu/playbooks/pr-babysit.md) and declare the mode on line 1.

## Protect dependent PRs

Keep branch deletion off at merge. Check host auto-deletion before landing. If a dependent could lose its base and deletion cannot be prevented, stop. Inspect **all** open PRs across every page, including drafts, siblings and PRs above the landing ceiling. Preserve the old parent tip. After landing, retarget every dependent within authority and re-read each PR to confirm its new base. Keep the branch if any retarget is pending or outside scope.

Immediately before authorized deletion, refresh the whole inventory. Use short branch names and one `number` and `baseBranch` per open PR. Set `inventory_complete` only after all pages and retargets are confirmed. Missing, truncated or stale data blocks deletion. In this example PR #15 has moved off `lower`.

```sh
python3 -B "$SKILLS/ship/scripts/check_ship_gate.py" delete <<'JSON'
{"authority":"delete","branch":"lower","inventory_complete":true,
 "open_prs":[{"number":15,"baseBranch":"main"}]}
JSON
```

## Transplant a stacked branch

Use this procedure whenever a lower PR merges or updates and an upper branch must restack:

1. Confirm `autoMergeEnabled` is false and the upper PR is not queued (check merge-queue state via forge CLI or API when merge queues are active).
2. Retarget the upper PR to trunk when its parent merged. Because `pull_request_update` has no base-branch field, use the forge CLI (such as `gh pr edit <number> --base <trunk>`) when no native retarget tool exists.
3. Record `git rev-parse <trunk>`, transplant only the upper PR's commits locally onto updated trunk with `git rebase --no-update-refs --onto <trunk> <old-parent-tip> <upper-branch>`, and confirm `<trunk>` did not move.
4. Run local patch-integrity checks per [verify](../verify/SKILL.md#re-verification-depth) **before** pushing. If the verdict does not survive locally, stop, unwatch watched PRs, and route back to [verify](../verify/SKILL.md).
5. Check whether `<upper-branch>` is shared. Pause for explicit user approval before force-pushing any shared branch per [pangu](../pangu/SKILL.md). Push non-shared or approved branches with `--force-with-lease=<upper-branch>:<expected-remote-sha>` and wait for fresh green CI.

## Land verified PR stacks bottom-up

Land PRs only with explicit merge authorization. Never arm open-ended auto-merge that can land unverified later pushes. Arm auto-merge only when the forge enforces a commit-bound verification check on every pushed head. Leave every branch and base untouched while a merge runs, and treat an automatic base move to trunk after a parent merges as expected.

1. Walk up from the lowest unmerged PR. Stop at the first PR lacking a valid `PASS` or `PASS+NOTES` verdict, or marked for human review in `doc/<slug>/plan.md` without human approval. That prefix is the landing run, and its top PR is the ceiling. Record each PR's `headSha` before merging as the old parent boundary.
2. Call `pull_request_read` immediately before merging to verify `headSha == expectedHeadSha`, `baseBranch == trunk`, `autoMergeEnabled`, required approvals, and checks. When merge queues are enabled, also check merge-queue state via forge CLI or API and stop if required queue evidence is unavailable. If anything mismatches, unwatch and stop.
3. [Protect dependent PRs](#protect-dependent-prs) and [run the merge preflight](#run-the-preflight). Merge the lowest unmerged PR with `pull_request_merge`, `expectedHeadSha`, and squash merge or the repository default, using host protection for both head and target base wherever supported. On hosts without stack support, merge and confirm one layer at a time, retarget, then recheck each next layer.
4. If the merge waits on checks or a queue, monitor with `watch_pull_request` (if unavailable, report a blocked monitoring status and stop rather than polling). Confirm `headSha` and `baseBranch` still match before completing any merge.
5. Call `pull_request_read` to confirm `state` is merged with trunk as `baseBranch` (fetch a merge timestamp via host API only if requested). A queued, auto-merge-armed, or parent-merged PR is not landed.
6. Below the ceiling, transplant and recheck the next PR using *Transplant a stacked branch*, then repeat from step 2. At the ceiling, unwatch all watched PRs. If the local checkout is clean and no other active thread owns it, fetch `origin/<trunk>`, switch off the merged branch to local `<trunk>`, and run `git merge --ff-only origin/<trunk>`. Preserve and report any divergence.

If a verified PR sits above an unverified PR and neither holds nor needs the lower PR's code, you may transplant it onto trunk and get a fresh [verify](../verify/SKILL.md) verdict before landing.

## Report the outcome

Include:

- **PR links.** Full URL for every PR opened, updated, or checked.
- **Commit summary.** Atomic commits in the PR or stack.
- **Verdicts and patch-id checks.** Verdict, verifier, `--verbatim` `git patch-id`, base SHA, fresh versus carried-forward status, and any build-equality noise kinds and files.
- **Landed PRs.** Verified run, ceiling, and each landed PR's remote `state` and `baseBranch` confirmation against trunk.
- **Open work.** Remaining open PRs, PRs above the ceiling, and what the next gap needs.
