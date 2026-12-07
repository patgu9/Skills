---
name: verify
description: "Run the mandatory post-coding verification gate before declaring work done or entering ship: scope audit, code hygiene, TDD audit, real-execution and formal proof, single or swarm non-author verification, and blast-radius checks. Use /verify or route from pangu."
disable-model-invocation: true
---

# Verify

Run `verify` after every coding workflow (`feature`, `bug-fix`, `refactoring`, `perf-forensics`, and review fixes), with or without a PR. The implementation author never signs off alone. Compilation, type checks, lint, mocked tests, and green CI never replace real-execution proof.

Follow these six steps in order.

## Step 1. Audit scope, clean code, and map impact

1. **Audit scope first.** Check `git status` and `git diff --stat <merge-base>..<head>` against settled `architect` file scope (or agreed task scope and kickoff bounds when `architect` was skipped). Exclude unrelated edits by default. Revert only edits confirmed to belong to the current agent run, preserving unrelated user files, hunks, and staging. Split unapproved cross-module edits into a separate task or PR.
2. **Doc-only fast path.** When a change edits only unbundled documentation (Markdown not consumed by build or runtime, leaving code, tests, scripts, and lint config untouched), skip to Step 4. Run one read-only non-author review at the exact head.
3. **Run code hygiene.** Run [the code-hygiene skill](../code-hygiene/SKILL.md) and integrate accepted commits to `HEAD`. Skip this if `verify` was invoked directly from standalone `/code-hygiene` that already returned `CLEAN` at the exact same `HEAD`. Stop immediately on `code-hygiene: FAIL` (route to [tdd](../tdd/SKILL.md)) or `BLOCKED` (report the blocker). Never edit code in the main thread.
4. **Map cross-module impact.** Whenever the diff crosses module boundaries or touches shared helpers, public types, wire formats, schemas, or configs, run [the blast-radius skill](../blast-radius/SKILL.md) before Steps 3 and 4. Feed every confirmed affected downstream module and `verify-<app>/features/` entry into Steps 3 and 4.

## Step 2. Audit TDD compliance

Inspect `git log -p` and test output against [the tdd skill](../tdd/SKILL.md):

- Commit ordering and proof match the change-type table in [tdd](../tdd/SKILL.md#proof-by-change-type).
- Assertions check observable behavior without brittle mocks or weakened checks.
- Tests cover every applicable `F<n>-AC<m>`, `F<n>-E<m>`, and `Pre-ship` `SC<n>` (including legacy `SC<n>` rows without a `Check window`). For `Post-launch` `SC<n>` metrics, verify only in-scope telemetry hooks.
- No check is disabled or soft-failed. Any loosened repo gate (raised budget or allowlist entry) requires verifier proof plus user approval, or pre-authorized run bounds flagged `Assumed default (TBD)` in the report and PR.

## Step 3. Produce real-execution and formal proof

Verify actual written state, output, or diffs directly. Treat any inconclusive run, mismatched channel, or missing critical dependency on the primary path as `FAIL` or `BLOCKED`, never `PASS+NOTES`.

- **Feature or UI.** Run the real app, CLI, or API end to end and check persisted side effects for every `Pre-ship` `SC<n>` (including legacy unclassified rows), `F<n>-E<m>`, and in-scope `Post-launch` telemetry hook. E2E driver priority: repo-local `verify-<app>` from [verify-infra](../verify-infra/SKILL.md), then the repo E2E suite, then a repeatable real-channel script. Use T3 `preview_*` tools when the user requests browser work.
- **Bug fix.** Paste raw fail-then-pass output from the same real channel where the bug occurred.
- **Refactoring.** Run an old-versus-new output equivalence check and confirm lower reader load.
- **Performance.** Complete the 7-question audit in [benchmark-checklist](../benchmark-checklist/SKILL.md).
- **Formal invariants.** For concurrency, retries, state machines, parsers, or unsafe invariants covered by a repo-local `verify-formal-<area>` skill, run it and confirm its sync commit matches current code. Complete any [verify-formal](../verify-formal/SKILL.md) Mode 1 or Mode 2 updates **before** Step 4 pins `HEAD` (either allow formal files in scope, or keep maintenance on a separate branch or PR).

## Step 4. Run independent verification

Compute the whitespace-sensitive diff identity with `git diff <merge-base>..<head> | git patch-id --verbatim` and bind receipts to `<head>`, `<merge-base>`, and changed symbols and hunk context.

### Re-verification depth

| Change since last verdict | Required verification |
| --- | --- |
| New behavior, redesign, or large diff | Full verification at the new head. |
| Clean rebase with matching `--verbatim` `git patch-id`, unchanged symbol and hunk meaning, and unchanged base callers, schemas, and dependencies | Carry prior verdict forward locally before push. Require fresh green CI on the pushed SHA before merging. |
| Clean rebase where base callers or hunk mapping are ambiguous | Recheck affected behavior on the rebased head. |
| Non-clean rebase, conflict resolution, test, script, or lint-config edit, or minor code fix | Single non-author verifier at the new head. |
| Unbundled doc-only edit (Markdown not consumed by build or runtime) | Single read-only review on the edited lines at the exact head. |
| Wording-only edit inside a file consumed by build or runtime | Deterministic build-output equality (reporting noise kinds and files) plus one read-only review. Rerun any live lane that lacks deterministic build output. |

### Verifier topology and tasks

Dispatch fresh non-author workers through `delegate_task` under [agent-dispatch](../agent-dispatch/SKILL.md), preferring a vendor family distinct from the implementation author:

- **Single verifier.** Localized change in one module and channel (`role: "test"`, `isolation: "worktree"` for live runs, or `role: "review"`, `isolation: "shared"` for read-only reviews).
- **Parallel verification swarm.** Fan out 2 to 6 async workers when work spans multiple `verify-<app>/features/` entries, crosses module boundaries, touches shared contracts, exercises multiple channels, or needs broad regression or fuzzing coverage. Partition into disjoint lanes with explicit evidence contracts: live lanes (live execution receipts), read-only audit lanes (TDD, scope, and `code-hygiene` elegance receipts), and formal or benchmark lanes.

Include `<base_sha>..<head_sha>`, `--verbatim` `git patch-id`, assigned slice, required evidence type, and pass predicates in every brief. Instruct workers to report every defect they can prove.

Across the verifier or swarm lanes, require:

1. Rerunning all required unit, integration, and E2E suites for affected downstream modules.
2. Auditing TDD commit ordering and test quality.
3. Running live end-to-end proof on assigned live lanes (and formal checks when covered). Read-only audit and doc-only lanes return review receipts instead of live execution proof.
4. Auditing change scope, cross-module impact, and structural elegance against [code-hygiene](../code-hygiene/SKILL.md) and settled [architect](../architect/SKILL.md) contracts (or agreed scope when `architect` was skipped).
5. Returning one worker status (`PASS`, `ISSUES`, or `BLOCKED`) with exact command or review receipts, head SHA, base SHA, and `--verbatim` `git patch-id`.

Audit every receipt in the main thread. Drop any result missing commit SHAs, `--verbatim` `git patch-id`, or assigned evidence, and respawn once. After a second miss, record the gap and treat that slice as `BLOCKED`.

## Step 5. Escalate high-risk and specialist checks

Run specialist checks before computing the final verdict when triggered:

- **Contested, high-risk, or cross-layer designs.** Run [the interrogate skill](../interrogate/SKILL.md).
- **Late-discovered high-stakes invariants.** When Step 4 uncovers uncovered concurrency, retry, state-machine, parser, or unsafe risks, run [the verify-formal skill](../verify-formal/SKILL.md). Keep new formal files on a separate branch or follow-up PR, or re-run affected Step 4 checks and recompute `--verbatim` `git patch-id` if committed onto `HEAD`.

## Step 6. Record the verdict and hand off

Reduce all applicable results once, after Steps 1 through 5 finish. Apply one base-attribution rule across every lane and specialist: block only on defects this change introduced, copied, or newly reached. Record pre-existing unreached base bugs in one line as follow-up work.

| Source | `FAIL` when | `BLOCKED` when | Clean when |
| --- | --- | --- | --- |
| Step 4 lane | `ISSUES` | `BLOCKED` or missing receipts | Audited `PASS` with lane evidence |
| `code-hygiene` (when run) | `FAIL` | `BLOCKED` | `CLEAN` |
| `blast-radius` (when run) | Downstream breakage proven | Main safety fact `unproven` | Safety fact proven |
| `verify-formal` (when run) | `property: bug` attributed to this change | `property: blocked` or `sync: blocked` | `sync` is `in sync` or `updated`, and `property: pass` (or only pre-existing unreached base `bug`) |
| `interrogate` (when run) | Verified finding attributed to this change | Zero completing adversaries or zero audited probe receipts | At least one audited probe receipt and zero findings attributed to this change |
| `benchmark-checklist` (when run) | `slower`, missed speedup target, or `no measurable difference` when speedup required | `inconclusive` | Target met (`faster` meeting target, or `no measurable difference` when preserving latency) |

Precedence: any `FAIL` yields overall `FAIL` (report any `BLOCKED` slices too, and fix proven defects first). Otherwise any `BLOCKED` yields overall `BLOCKED`. Otherwise return `PASS`, or `PASS+NOTES` when non-blocking follow-ups or pre-existing unreached base bugs remain.

Handle the final verdict:

- **`FAIL`.** Report failed receipts, route back to implementation via [tdd](../tdd/SKILL.md), and re-run `verify` after the fix.
- **`BLOCKED`.** Stop without entering `tdd` or `ship`. Report the exact missing dependency, environment failure, or slice gap.
- **`PASS` or `PASS+NOTES`.** Record verified commit SHA, base SHA, `--verbatim` `git patch-id`, verifier models, and audited receipts. Hand off to [ship](../ship/SKILL.md) when delivery is requested, or finish for local work.
