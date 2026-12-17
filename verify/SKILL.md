---
name: verify
description: "Run the mandatory post-coding verification gate before declaring work done or entering ship: scope audit, code hygiene, TDD audit, real-execution and formal proof, single or swarm non-author verification, and blast-radius checks. Use /verify or route from pangu."
disable-model-invocation: true
---

# Verify

Run `verify` after every coding workflow (`feature`, `bug-fix`, `refactoring`, `perf-forensics`, and review fixes), with or without a PR. The implementation author never signs off alone. Compilation, type checks, lint, mocked tests, and green CI never replace real-execution proof.

Follow these six steps in order. For **every feature**, including each phase and final delivery, prepare the [feature verification manifest](#feature-verification-manifest) before assigning checks. Run its checker in Step 6.

## Step 1. Audit scope, clean code, and map impact

1. **Audit scope first.** Check `git status` and `git diff --stat <merge-base>..<head>` against settled `architect` file scope (or agreed task scope and kickoff bounds when `architect` was skipped). Exclude unrelated edits by default. Revert only edits confirmed to belong to the current agent run, preserving unrelated user files, hunks, and staging. Split unapproved cross-module edits into a separate task or PR.
2. **Doc-only fast path.** When a change edits only unbundled documentation (Markdown not consumed by build or runtime, leaving code, tests, scripts, and lint config untouched), skip to Step 4. Run one read-only non-author review at the exact head.
3. **Run code hygiene.** Wait until all pending implementation or fix workers have been reviewed and integrated onto `HEAD` before running full Step 1 cleanup or Step 4 verification. Run [the code-hygiene skill](../code-hygiene/SKILL.md) and integrate accepted commits to `HEAD` **before** Step 4 pins `HEAD`. Step 1 owns Pass 1 and 2 deletions and root-cause fixes for `MUST KILL` suppressions or workarounds. Never silently skip cleanup or fold it into a Step 4 review. If the diff adds or modifies no comments or suppressions, record `Pass 2: EXEMPT (no added or modified comments or suppressions)` in Step 1 before Step 4. Reuse prior cleanup only if `verify` was invoked directly from standalone `/code-hygiene` that already returned `CLEAN` at the exact same `HEAD`. If any later commit or post-verify Fix Wave adds substantive code or comments after Pass 2, run a delta `code-hygiene` check (or explicitly record `Pass 2 delta: EXEMPT`) before final Step 4 sign-off. Stop immediately on `code-hygiene: FAIL` (route to [tdd](../tdd/SKILL.md)) or `BLOCKED` (report the blocker). Route substantive code fixes to worktree workers (see the narrow main-thread exception in [agent-dispatch](../agent-dispatch/SKILL.md#main-thread-versus-worker-duties)).
4. **Map cross-module impact.** Whenever the diff crosses module boundaries or touches shared helpers, public types, wire formats, schemas, or configs, run [the blast-radius skill](../blast-radius/SKILL.md) before Steps 3 and 4—explicitly naming the `main safety fact`, the concrete paths or queries checked across all five beyond-grep areas (including cross-language/app-shell consumers and existing live or ignored test suites affected by default changes; empty hits count only when the checked scope is stated), and the Level 4/5 proof receipt. Never reduce it to a one-line caller check inside Step 4 or retroactively relabel Step 4's generic test suite as `blast-radius`. Feed every confirmed affected downstream module and `verify-<app>/features/` entry into Steps 3 and 4.

## Step 2. Audit TDD compliance

Inspect `git log -p` and test output against [the tdd skill](../tdd/SKILL.md):

- Commit ordering and proof match the change-type table in [tdd](../tdd/SKILL.md#proof-by-change-type).
- For each required Red, inspect the raw command, exit status and failure at the Red revision. Confirm the intended behavior failed and the same check passed on Green. Reject unrelated setup, import or fixture failures.
- Assertions check observable behavior through public interfaces—never asserting private helpers, using brittle mocks, weakening existing checks, or adding lint suppressions on production code to match a Red test signature.
- Tests cover every applicable `F<n>-AC<m>`, `F<n>-E<m>`, and `Pre-ship` `SC<n>` (including legacy `SC<n>` rows without a `Check window`), or the `architect` Pre-ship outcome checks when `product-design` was skipped. For `Post-launch` `SC<n>` metrics, verify only in-scope telemetry hooks.
- No check is disabled or soft-failed. Any loosened repo gate (raised budget or allowlist entry) requires verifier proof plus user approval, or pre-authorized run bounds flagged `Assumed default (TBD)` in the report and PR.

## Step 3. Produce real-execution and formal proof

Verify actual written state, output, or diffs directly on the integrated `HEAD` **after** Step 1 (`code-hygiene`) commits land. If Step 3 ran earlier and a follow-up Step 1 commit only deleted comments or unbundled docs, explicitly attribute each Step 3 receipt to its exact executed SHA in the final report and PR body rather than silently attributing an earlier SHA's live run to the newer `HEAD`. Treat any inconclusive run, mismatched channel, or missing critical dependency on the primary path as `FAIL` or `BLOCKED`, never `PASS+NOTES`. Initialization or non-zero-output smoke tests never substitute for proving the change's core user-facing goal. Never hand an automatable core-goal check to the human as `PASS+NOTES`; if a check is genuinely physically or subjectively unautomatable (e.g., human room-acoustic perception), prove every automatable proxy and explicitly state the unverified subjective boundary.

- **Feature or UI.** Run the real app, CLI, or API end to end and check persisted side effects for every `Pre-ship` `SC<n>` (including legacy unclassified rows), `F<n>-E<m>`, and in-scope `Post-launch` telemetry hook—or the `architect` Pre-ship outcome checks when `product-design` was skipped. E2E driver priority: repo-local `verify-<app>` from [verify-infra](../verify-infra/SKILL.md), then the repo E2E suite, then a repeatable real-channel script (if a repo E2E/live suite exists and you fall back to a custom script instead, explicitly state why the suite was skipped and confirm whether default-behavior changes break it). Use T3 `preview_*` tools when the user requests browser work.
- **Complex UI.** Run the [first-use and recovery examples](../product-design/SKILL.md#2-clarify-before-guessing) in the app. Check the result on each page and in the next session. Screenshot counts cannot prove task completion.
- **Unavailable release dependency.** Mark the affected [channel](#feature-verification-manifest) `BLOCKED` and report local proof separately. Immediately update the existing plan or release checklist with the owner, pinned artifact, version and checksum (flag missing values), missing proof, recovery steps and exact clean-client retest. Give the starting state, commands or actions and expected result. Link the entry in the handoff. Never publish automatically to unblock verification.
- **Bug fix.** Paste raw fail-then-pass output from the same real channel where the bug occurred.
- **Refactoring.** Run an old-versus-new output equivalence check and confirm lower reader load.
- **Performance.** Complete the 7-question audit in [benchmark-checklist](../benchmark-checklist/SKILL.md).
- **Formal invariants.** For concurrency, retries, state machines, parsers, or unsafe invariants covered by a repo-local `verify-formal-<area>` skill, run it and confirm its sync commit matches current code. Complete any [verify-formal](../verify-formal/SKILL.md) Mode 1 or Mode 2 updates **before** Step 4 pins `HEAD` (either allow formal files in scope, or keep maintenance on a separate branch or PR).

## Step 4. Run independent verification

For batches, have the non-author verifier audit revisions, actual write scope, decision evidence and executor receipts against [Batch coordination](../agent-dispatch/SKILL.md#batch-coordination). Report proven bypasses as `ISSUES` and missing proof as `BLOCKED`.

Use the [manifest commands](#feature-verification-manifest) to identify the whole patch, including docs. Bind receipts to the unique merge base, head, whitespace-sensitive patch ID, changed symbols and hunk context.

### Feature verification manifest

Verify owns this check. The main thread pins `requirements` before assigning verification lanes. Have a non-author independently read the **full** contract at `HEAD`, settled architecture, plan and scope decisions. Compare them with the manifest before assignment. Record the audit with the brief. Resolve omissions first. Keep this original record separate from returned `receipts`. Never derive requirements from successful runs.

- Pin both records to the actual merge base with the integration target, full head SHA, verbatim patch ID and `scope`. List all implementation authors and assigned non-author verifiers by stable worker ID. Pin each conditional exemption to its exact matched reason. All other gates must run.
- Map each criterion ID to **all** required channels. Include the pass predicate and observable result in the brief. At the pinned head the checker reads `doc/<slug>/product-design.md` for `SC<n>` table IDs (ID column, first by default), `F<n>-AC<m>` bullet declarations such as `- **F1-AC1.**` and `F<n>-E<m>` table IDs or example bullets. Include legacy SC rows. Exclude only SC metrics explicitly marked `Post-launch` under `Check window`. Add in-scope telemetry hooks and any cases outside these formats by ID.
- Declare channels in a `Required channels` column on the ID row or in a separate `ID | Required channels` table in the contract. Use distinct, comma-separated names in each cell. Both tables contribute requirements. Include every declared channel in `criteria` and a receipt per ID and channel in `evidence`. For example, if promised, test `Local import, Official download, Mirror download, Resume` separately. Interrupt a transfer and resume it to prove recovery.
- If product design was exempt, replace `contract` with `product_exemption` citing the approved decision. When no pre-ship IDs exist, supply `architecture` with the handoff reference and map its outcome checks.
- For `scope: phase`, include the same `phase` name in both records. In requirements add `"source":"plan.md#sequence","phases":{"SC1":"P1","SC2":"P2"}` with the settled source and a phase for every ID. Require all current checks. A phase verdict covers only that phase. For `delivery`, remove phase fields and verify the whole contract together. Only an authorized change to the contract or settled plan can narrow scope. Record its source, refresh the revision, repeat the independent comparison and obtain current receipts. A blocked lane cannot change scope.
- Audit each `ref` against the original command or review, identity, channel and observed result. Replay cannot prove Live. A build cannot prove meeting audio. Prove every automatable proxy before recording a subjective boundary in `notes`. The script checks structure and Git identity. Reviewers check coverage beyond parsed declarations, identity and independence of people or agents, exemption validity and what the evidence proves.

Run [the checker](scripts/check_verification_gate.py) from the project root with Python 3.9+ and Git. Pass the actual target with `--target`. Supply one JSON object on stdin. This runnable fixture assumes a nonempty diff against `HEAD^` and a committed voice contract with one pre-ship ID. Set `V` to the absolute checker path. The fixture uses sample references and shared pins for illustration only. For real runs preserve each record's original pins.

```sh
target=HEAD^
head=$(git --no-replace-objects rev-parse --verify --end-of-options 'HEAD^{commit}')
tip=$(git --no-replace-objects rev-parse --verify --end-of-options "$target^{commit}")
base=$(git --no-replace-objects merge-base --all "$tip" "$head") || exit 1
test "$(printf '%s\n' "$base" | wc -l)" -eq 1 || exit 1
patch=$(git --no-replace-objects diff --no-relative --no-ext-diff --no-textconv "$base" "$head" -- |
  git --no-replace-objects patch-id --verbatim | cut -d' ' -f1)
python3 -B "$V" --target "$target" <<JSON
{
  "requirements": {
    "base":"$base", "head":"$head", "patch_id":"$patch", "scope":"delivery",
    "contract":"doc/voice/product-design.md", "criteria":{"SC1":["Replay","Live"]},
    "authors":["writer"], "verifiers":["tester"],
    "exemptions":{"interrogate":"Uncontested low-risk single layer",
      "verify-formal":"No covered or newly risky invariant",
      "benchmark-checklist":"No performance objective"}
  },
  "receipts": {
    "base":"$base", "head":"$head", "patch_id":"$patch", "scope":"delivery",
    "evidence":{"SC1":{"Replay":{"status":"PASS","ref":"fixture#2"},
                       "Live":{"status":"PASS","ref":"live#4"}}},
    "verifiers":{"tester":{"status":"PASS","ref":"review#7"}},
    "gates":{
      "code-hygiene":{"action":"RAN","status":"PASS","ref":"cleanup#1"},
      "blast-radius":{"action":"RAN","status":"PASS","ref":"downstream#2"},
      "interrogate":{"action":"EXEMPT","reason":"Uncontested low-risk single layer"},
      "verify-formal":{"action":"EXEMPT","reason":"No covered or newly risky invariant"},
      "benchmark-checklist":{"action":"EXEMPT","reason":"No performance objective"}
    },
    "notes":[]
  }
}
JSON
```

Normalize each ran gate to `PASS`, `FAIL` or `BLOCKED` under the [Step 6 table](#step-6-record-the-verdict-and-hand-off). Keep the raw result in the referenced receipt. Use those statuses for channel proof and Step 4 statuses for verifier verdicts. On exit 1, read JSON `failures` and `gaps`. Any `FAIL` or `ISSUES` takes precedence over missing proof (`BLOCKED`). Notes never waive a check.

### Re-verification depth

| Change since last verdict | Required verification |
| --- | --- |
| New behavior, redesign, or large diff | Full verification at the new head. |
| Clean rebase with matching `--verbatim` `git patch-id`, unchanged symbol and hunk meaning, and unchanged base callers, schemas, and dependencies | Carry prior verdict forward locally before push. Require fresh green CI on the pushed SHA before merging. |
| Clean rebase where base callers or hunk mapping are ambiguous | Recheck affected behavior on the rebased head. |
| Non-clean rebase, conflict resolution, test, script, or lint-config edit, or minor code fix | Single executing non-author verifier at the new head (`role: "test"`, `isolation: "worktree"`) that runs the affected tests/checks—never substitute a read-only `isolation: "shared"` review for a code or test fix. |
| Unbundled doc-only edit (Markdown not consumed by build or runtime) | Single read-only review on the edited lines at the exact head. |
| Wording-only edit inside a file consumed by build or runtime | Deterministic build-output equality (reporting noise kinds and files) plus one read-only review. Rerun any live lane that lacks deterministic build output. |

If you add an unbundled doc-only commit to the task branch after Step 4 (such as a `product-design.md` update), get one read-only non-author review of the edited lines at the new `HEAD` before handback.

When a minor follow-up fix uses a single re-verifier at the new `HEAD`, attribute each lane to its exact verified SHA in the final report and PR body rather than implying an earlier-SHA lane re-audited the new `HEAD`.

### Verifier topology and tasks

Dispatch fresh non-author workers through `delegate_task` under [agent-dispatch](../agent-dispatch/SKILL.md), preferring a vendor family distinct from the implementation author:

- **Single verifier.** Localized change in one module and channel (`role: "test"`, `isolation: "worktree"` for live or compiled probe runs, or `role: "review"`, `isolation: "shared"` for strictly read-only reviews on a clean tree).
- **Parallel verification swarm.** Fan out 2 to 6 async workers when work spans multiple `verify-<app>/features/` entries, crosses module boundaries, touches shared contracts, exercises multiple channels, or needs broad regression or fuzzing coverage. Partition into disjoint lanes with explicit evidence contracts and **deduplicated execution**: assign full offline lint/unit/integration suites to **one** worktree execution lane rather than repeating identical offline runs across the main thread, read-only audit lanes, and live lanes. Keep `isolation: "shared"` review lanes strictly read-only (no repo builds or edits; any lane compiling or executing throwaway probes uses `isolation: "worktree"` or self-cleaned `/tmp` probes leaving the repo untouched). Return concise redacted receipts inline rather than relying on uncleaned `/tmp` log files as the sole proof.

Include `<base_sha>..<head_sha>`, `--verbatim` `git patch-id`, assigned slice, required evidence type, and pass predicates in every brief. Instruct workers to report every defect they can prove. For feature audits include the revision history and the evidence in task 4 below.

Across the verifier or swarm lanes, require:

1. Rerunning all required unit, integration, and E2E suites for affected downstream modules (assigned once to an execution lane in a swarm). When CI is configured (such as `.github/workflows/`), compare the local OS, SDK, and toolchain with the runner targets. If any local version is newer, audit new version-gated APIs for compile-time guards (`#if compiler(...)` or feature gates) before sign-off. Runtime `#available` checks alone cannot protect against missing compiler or SDK support. Check headless CI defaults and OS-sensitive UI assertions too.
2. Auditing TDD commit ordering, public-interface test quality, and absence of test-induced lint suppressions.
3. Running live end-to-end proof on assigned live lanes (and formal checks when covered). Read-only audit and doc-only lanes return review receipts instead of live execution proof.
4. Independently audit scope, Step 1 `code-hygiene` and `blast-radius` outcomes and conformance to [architect](../architect/SKILL.md). For each feature attempt, including retries and resumes, require the [design record](../agent-dispatch/SKILL.md#feature-design-check), dispatch and pre-edit receipts, and integration result. Match task, attempt, revision, mode, start SHA and design digest across all three outputs. Check `worker_head` against the reviewed commit. Audit actual directives, exemptions, contract IDs, handoff and check order against the history and diff. Confirm no obsolete result was integrated. Flag missing evidence as `BLOCKED` and proven mismatches as `ISSUES`. Check that architecture changes updated the relevant docs and guards.
5. Returning one worker status (`PASS`, `ISSUES`, or `BLOCKED`) with exact command or review receipts, head SHA, base SHA, and `--verbatim` `git patch-id`.

Audit every receipt in the main thread. Drop any result missing commit SHAs, `--verbatim` `git patch-id`, or assigned evidence, and respawn once. After a second miss, record the gap and treat that slice as `BLOCKED`.

## Step 5. Escalate high-risk and specialist checks

Run specialist checks before computing the final verdict when triggered:

- **Contested, high-risk, or cross-layer designs.** Run [the interrogate skill](../interrogate/SKILL.md).
- **Late-discovered high-stakes invariants.** When Step 4 uncovers uncovered concurrency, retry, state-machine, parser, or unsafe risks, run [the verify-formal skill](../verify-formal/SKILL.md). Keep new formal files on a separate branch or follow-up PR, or re-run affected Step 4 checks and recompute `--verbatim` `git patch-id` if committed onto `HEAD`.

## Step 6. Record the verdict and hand off

Reduce all applicable results once, **only after Steps 1 through 5 finish and zero dispatched `implementation`, `code-hygiene`, `verify`, or `interrogate` workers remain pending**. Never declare work complete, deliver final artifacts, or close out while any delegated worker is still running; when ending a turn to wait for async completion, send only a brief in-progress status line. **Enforce gate applicability:** for every conditional gate below (`code-hygiene`, `blast-radius`, `interrogate`, `verify-formal`, `benchmark-checklist`), explicitly record either `RAN (<status & receipt>)` or `EXEMPT (<exact matched exemption>)`. For `blast-radius`, `RAN` must name the `main safety fact`, checked beyond-grep areas, and proof level. For `verify-formal` and `interrogate`, never exempt a newly introduced concurrent state machine or FFI lifecycle solely because the outer task used `refactoring`. If a gate's trigger condition matched and it was skipped without a valid exemption, treat that gate as `BLOCKED`, never clean.

Apply one base-attribution rule across every lane and specialist: block only on defects this change introduced, copied, or newly reached. Record pre-existing unreached base bugs in one line as follow-up work.

| Source | `FAIL` when | `BLOCKED` when | Clean when |
| --- | --- | --- | --- |
| Step 4 lane | `ISSUES` (or proven in-scope code/check failure) | `BLOCKED` (missing prerequisite/env failure) or missing receipts | Audited `PASS` with lane evidence |
| `code-hygiene` (mandatory unless doc-only or standalone `CLEAN` at exact `HEAD`) | `FAIL`, or avoidable lint suppression / hygiene defect introduced by this diff | `BLOCKED`, or triggered and skipped | `CLEAN`, or valid `EXEMPT` |
| `blast-radius` (mandatory on cross-module / shared-contract diffs) | Downstream breakage proven | Main safety fact `unproven`, or triggered and skipped | Safety fact proven at Level 4/5, or valid `EXEMPT` |
| `verify-formal` (when covered or triggered) | `property: bug` attributed to this change | `property: blocked`, `sync: blocked`, or triggered and skipped | `sync` is `in sync` or `updated` and `property: pass` (or only pre-existing unreached base `bug`), or valid `EXEMPT` |
| `interrogate` (when escalated in Step 5) | Verified finding attributed to this change | Zero completing adversaries, zero audited probe receipts, or triggered and skipped | At least one audited probe receipt and zero findings attributed to this change, or valid `EXEMPT` |
| `benchmark-checklist` (when perf-scoped) | `slower`, missed speedup target, or `no measurable difference` when speedup required | `inconclusive`, or triggered and skipped | Target met (`faster` meeting target, or `no measurable difference` when preserving latency), or valid `EXEMPT` |

Precedence: any `FAIL` yields overall `FAIL` (report any `BLOCKED` slices too, and fix proven defects first). Otherwise any `BLOCKED` yields overall `BLOCKED`. Otherwise return `PASS`, or `PASS+NOTES` when non-blocking follow-ups, explicit unautomatable subjective boundaries, or pre-existing unreached base bugs remain. Account for **every** non-author verifier observation (never silently drop non-blocking reviewer notes: either fix them, state why each was declined, or list it as a follow-up); whenever any unaddressed non-blocking follow-up remains in the report, return `PASS+NOTES` instead of bare `PASS`. **Never use `PASS+NOTES`** to waive an avoidable lint suppression or `code-hygiene` defect introduced by this diff, or to defer an automatable core-goal check to the human.

For features, run the [feature verification manifest](#feature-verification-manifest) checker now. Include all unresolved non-blocking notes. Require exit 0 and retain its stdout JSON with the audited inputs. Give [Ship](../ship/SKILL.md) the `delivery` result with `verdict` (`PASS` or `PASS+NOTES`), `base`, `head`, `patch_id` and `scope`. Never substitute a phase result for final delivery.

Handle the final verdict:

- **`FAIL`.** Report failed receipts, route back to implementation via [tdd](../tdd/SKILL.md), and re-run `verify` after the fix.
- **`BLOCKED`.** Stop without entering `tdd` or `ship`. Report the exact missing dependency, environment failure, skipped mandatory gate, or slice gap.
- **`PASS` or `PASS+NOTES`.** Include a compact verification audit block in the final delivery reply (even when keeping user-facing prose brief): verified commit SHA, base SHA, `--verbatim` `git patch-id`, gate applicability (`RAN` / `EXEMPT`), verifier models, audited receipts, and any unverified runtime boundaries. Prune this task's confirmed `safe` integrated worker worktrees and temporary branches via [worktree-cleanup](../pangu/playbooks/worktree-cleanup.md) before handback. Hand off to [ship](../ship/SKILL.md) when delivery is requested, or finish for local work.
