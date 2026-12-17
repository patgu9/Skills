---
name: agent-dispatch
description: "Single source of truth for T3 Code subagent and delegate_task dispatch: main-and-worker separation, multi-vendor routing, worker rules, parallel fan-out, uncommitted snapshots, and worktree handoff. Run /agent-dispatch or load from pangu."
disable-model-invocation: true
---

# Agent dispatch

Route every T3 Code subagent and `delegate_task` call through these rules. Keep decisions in the main thread and code edits in workers.

## Main thread versus worker duties

Keep these duties in the main thread:

- Restate the goal, select the playbook, and run on-demand cognitive skills.
- Shape `product-design`, `architect`, and plan contracts. Limit main-thread documentation edits to `doc/<slug>/product-design.md` and `doc/<slug>/plan.md`. Delegate `README.md` and all other docs.
- Judge or hand-graft `arena` drafts.
- Record the [Throughput checkpoint](#throughput-checkpoint) and run the [feature design check](#feature-design-check) where applicable.
- Integrate reviewed worker commits to `HEAD`, checking line-by-line diffs and TDD commit order.
- On a clean task branch, the main thread may commit a **trivial review or `code-hygiene` Pass 1 fix** only if it changes at most 5 lines total across all files, preserves behavior and architecture, and a fresh non-author verifies the resulting `HEAD`. Exclude user-facing copy and any change to concurrency, isolation, types, or signatures (including `@MainActor`, `Sendable`, and protocol signatures).
- Control irreversible boundaries: force-pushes to shared branches, data deletion, deploys, unasked merges, and external messages.

Route worker work by task type:

| Task | Tool and mode | Notes |
| --- | --- | --- |
| Production and test edits (including prerequisite types, stubs, helpers, failing tests) and other tracked edits | `delegate_task`, `role: "implementation"` or `"test"`, `isolation: "worktree"` | Delegate `README.md`, user-facing copy, concurrency, isolation, type and signature changes, and fixes over 5 lines total. Only the explicit exceptions above and below apply. |
| `code-hygiene` Pass 2 comment and style-suppression deletion | `delegate_task`, `role: "review"`, `isolation: "worktree"` | Zero application-logic edits. |
| `interrogate` throwaway reproduction probes | `delegate_task`, `role: "review"`, `isolation: "worktree"` | Throwaway probes stay in the adversary worktree and are never integrated. |
| `prototype` throwaway `.tmp/` variants | `delegate_task`, `role: "implementation"` or `"design"`, `isolation: "shared"` | Disjoint `.tmp/<variant>` directories only. Tracked edits are forbidden. |
| Short zero-mutation API/SDK/hardware constraint probes | Main thread during `architect`, or `isolation: "worktree"` / self-cleaned `/tmp` probe during `verify` | Inline (`swift -`, `python -c`) or `/tmp` check only. Zero repo or git state mutations; no multi-variant `prototype` ceremony required. |
| Local read-only file inspection (no MCP, network, shell, or cross-vendor need) | Runtime's native read-only exploration subagent, when available on parent provider | Some harnesses block MCP and network in this sandbox. |
| Read-only lookup needing MCP (`t3_thread_read`, `pull_request_*`), network, shell, git, cross-vendor routing, or no native role | `delegate_task`, `role: "research"`, `isolation: "shared"` | Use for thread, PR, and forge lookups. |
| `arena` runners, `arena` judges, `verify` single or swarm lanes | `delegate_task`, `mode: "async"` | Pick distinct vendor families when available. |

## Batch coordination

Use a batch when multiple sessions coordinate one delivery, or when heavy commands across worktrees compete on one machine. Either condition applies in any programming language and toolchain, including test-only work. Start distinct top-level sessions only on explicit user request. Otherwise coordinate delegates from one main thread. Batch limits and shared cooldowns take precedence over standalone defaults below. Keep all design, TDD, independent verification and delivery gates.

**Plan before dispatch.** One coordinator pins the base, scope, exclusions and batch revision. Build a dependency DAG with task IDs, owners, task revisions, prerequisites, write paths and shared contracts. Reject cycles and unordered overlapping writes. Give each shared file, interface or mutable resource one active writer, even across branches. In wave zero, settle shared contracts and integrate reviewed prerequisites. Release dependents on the integrated base only when their prerequisites pass. Waiting sessions may research or plan tests within budget.

**Share capacity.** Count active work across batches, repositories, top-level sessions and nested workers for the same user on the machine. Use one shared state directory. Reserve capacity before dispatch and release it on completion or cancellation.

- Allow up to 4 readers and 3 writers in total. A child consumes a slot from the same pool.
- Route heavy commands through the shared executor, including builds, full tests and packaging. Allow one heavy command with at most 2 compiler jobs. Run benchmarks exclusively. Bound queue waits and command runtime.
- Prioritize Red and minimal blocking tests, then Green and local regression, module verification, then full regression and packaging. Raise priority with wait time to prevent starvation.
- Record quota pool failures and cooldowns for all sessions. Check before dispatch and retry only after reset where permitted. Reuse approved contracts by ID and revision, and toolchain probes only for matching environments. Review differences and retain the [feature design check](#feature-design-check).

**Propagate changes.** Pass the batch and task IDs, both revisions, base, exclusions, write scope and dependencies in each brief. Check authorization and the expected Git head before edits, when queued work starts and before integration or delivery. On scope change, advance the batch revision. Identify affected tasks and transitive dependents, advance their task revisions and revoke stale permissions and proof. Stop obsolete work, update exclusions and repeat affected gates. Reject stale receipts and check actual changed paths against ownership and exclusions.

**Track decisions.** Roll up decisions from every task, contract diff and [decision log](../decision-log/SKILL.md) before integration and each delivery action. Bind the rollup to both revisions and the exact heads. Deduplicate by decision and retain sources, owner, status and confirmation evidence. Missing or stale evidence blocks clearance. Unresolved product assumptions, including `Assumed default (TBD)`, mean draft-only when publication is authorized. List them in handoff and PR. Never promote or merge until resolved and rechecked.

**Recover state.** Each owner records structured status on transitions with IDs, revisions, dependencies, branch, worktree, base, head, blockers, open decisions and receipt references. Aggregate on completion events. Read transcripts for gaps, conflicts or audit. On resume, reconcile live workers, queue, Git and receipts before reclaiming abandoned slots or retrying. Preserve dirty work.

**Audit proof.** Bind command, stage, timing and exit status to the revisions and exact commit. Reuse results only when test scope and environment still match and [re-verification depth](../verify/SKILL.md#re-verification-depth) permits it. These checks apply only to participating calls. They cannot intercept T3 dispatch or arbitrary shell commands. Audit for bypasses and rerun uncovered checks through the executor.

### Run a batch

Use Python 3.9 or later on a local POSIX host. Set `D` to the absolute path of the main checkout's `agent-dispatch/scripts` folder. All participants must share the same private local `PANGU_STATE_DIR` (default `~/.local/state/pangu`, mode 0700). Keep it outside worktrees. [Batch control](scripts/batch.py) keys each plan by Git common directory and batch name. Use a fresh name for each delivery.

From the clean integration base, load a JSON plan with `init -` (stdin) or `init plan.json`. This example reserves a final verification task.

```sh
python3 -B "$D/batch.py" wave init - <<'JSON'
{
  "batch_revision": 1,
  "excluded_scope": ["vendor/"],
  "open_decisions": [],
  "tasks": {
    "wire": {"task_revision": 1, "writes": ["src/wire.py"]},
    "client": {"task_revision": 1, "writes": ["src/client.py"], "depends_on": ["wire"]},
    "audit": {"task_revision": 1, "writes": [], "depends_on": ["client"]}
  }
}
JSON
python3 -B "$D/batch.py" wave status
```

Use literal repo-relative files or directory prefixes. Use an empty `writes` list for a reader. Include an explicit final reader depending on every terminal task for integrated verification. Keep the source plan. Store task-specific assumptions in each task's `open_decisions` list. Use stable strings with a decision ID and source. Keep confirmation evidence in the decision log.

1. From the intended base, reserve one ready task before dispatch. Use `python3 -B "$D/batch.py" wave claim wire 1 1 pool-id` with the actual quota pool ID. The numbers are batch and task revisions. Each active worker needs a separate claim. Idle coordinators hold none. For a pool outage, record the observed reset interval in seconds with `wave cooldown pool-id 3600`. Check `status` for active cooldowns.
2. Pass the absolute script paths, claim and expected full commit SHA to the worker. Before edits run `python3 -B "$D/batch.py" wave check wire 1 1 "$expected_head"`. Compare its write scope with the brief. Use the [executor](scripts/batch_run.py) for each heavy command, for example `python3 -B "$D/batch_run.py" wave wire 1 1 red -- python3 -m unittest tests.test_wire`. Choose `scaffold`, `red`, `green`, `module`, `verify` or `benchmark`. Check the expected assertion for Red. Use `--timeout 900` before the batch name to change the default 3,600-second budget for waiting and execution. Save stdout as a JSON receipt and redact stderr before sharing. Keep the exact redacted command. Set `--env-fingerprint` to the relevant toolchain, SDK and build settings before considering reuse. Never reuse dirty-tree results or infer equivalence from a digest alone. Inspect wrappers for inner job overrides. The executor limits recognized direct commands and environment variables only.
3. Run `python3 -B "$D/batch.py" wave complete wire 1 1 "$(git rev-parse HEAD)" "$review_receipt"` in the task checkout only after independent verification succeeds. On `FAIL`, `ISSUES` or `BLOCKED`, keep the task incomplete and do not release dependents. For both `complete` and `integrate`, supply a reference to the actual verifier receipt. The script rejects obvious verdicts and raw JSON. The coordinator must still audit each external reference and confirm success at the recorded head. Merge reviewed histories so the next base contains the completed heads. A cherry-pick alone lacks that ancestry. Repeat for each ready task, including the final reader on the combined head.
4. On the verified integration branch run `python3 -B "$D/batch.py" wave integrate 1 "$(git rev-parse HEAD)" "$integration_receipt"`, then `python3 -B "$D/batch.py" wave ship 1`. Read the JSON `draft` and `open_decisions` fields even on exit zero. This command never publishes or grants merge authority.

Use `wave resume` to read saved state. After confirming a worker has stopped, `wave release wire 1 1` frees its claim and advances its task revision. For scope changes stop affected work and drain all active claims before `wave replan updated.json`. Increment the batch revision by one. Use current task revisions and bump any whose behavior changed without a path change. List removed decisions in `resolved_decisions` with matching evidence in the log. Replanning clears all claims and integration proof. Read back revisions before redispatch. Reuse only still-valid completed results.

## Model routing and concurrency

- Call `orchestrator_capabilities` once per thread before the first `delegate_task`, and again only after an error or provider change.
- Default to `mode: "async"` for `implementation`, `test`, `code-hygiene`, `verify`, `arena`, and `interrogate`. Give each dispatch a short descriptive `title`. Start every worker brief, including `research`, with the exact [two-line header and seven rules](#worker-rules-and-kickoff-contract).
- **Load configured role models first.** Before choosing models, read `~/.agents/pangu-models.md` and (when present in the active repo) `.agents/pangu-models.md`, with repo-local entries overriding global entries per role (configured via [setup](../setup/SKILL.md)). Missing roles fall back to dynamic selection below. If a config file lacks `# schema: 1`, keep honoring valid entries and remind the user once per session to re-run `/setup`.
  - Split `<providerInstanceId>:<model> @ <effort>` on the first `:` and `@`. Set `target.providerInstanceId` and `target.model`. Use the exact `target.options` key reported by `orchestrator_capabilities` for the model (`codex` → `reasoningEffort`, `antigravity` → `thought_level`, `pi` → `thinking`, `claudeAgent` → `effort`). Never assume `reasoningEffort` for another provider.
  - Read optional `# model-bounds: <providerInstanceId>:<model> = min:<effort>, default:<effort>, max:<effort>` lines. Repo-local bounds override global bounds per model. Use the model's declared default when an entry omits effort. Omit `target.options` if neither effort nor default exists or the model has no reasoning option.
  - For `inherit-parent` or `auto`, omit `target.providerInstanceId`, `target.model`, and `target.options` so the worker runs on the parent thread's model and settings.
  - Map workflows to config roles: `feature` / `refactoring` → `feature, refactoring`; `bug-fix` → `bug-fix`; `perf-forensics` → `perf-forensics`; `research` / `prototype` → `research, prototype`; `code-hygiene` → `code-hygiene`; `verify` → `verify` (single verifier picks the first entry whose vendor family differs from the implementation author; swarm lanes spread across distinct entries in list order); `arena` → `arena runners` and `arena cross-judge pool` (follow the [Arena judge preference order](../arena/SKILL.md)); `interrogate` → `interrogate`; `decision-log` → `decision-log` (first entry whose vendor family differs from the parent; `inherit-parent`/`auto` never audits).
- Pick enabled providers with `canRunChildTask: true` (and `canRunCrossProviderChildTask: true` for cross-provider calls). For unconfigured roles use the [large budget baselines](../setup/SKILL.md#3-budget-map-and-confirm). Keep panel seats at their listed level. Other roles may step down for trivial work or up one step for unusually subtle work or after a failed attempt.
  - Clamp configured efforts, dynamic fallbacks, and every step up or down to the model's allowed non-`off` values within its declared `min` and `max`. Cap automatic selection at `xhigh`. Higher levels (`max` or `ultra`) require explicit user configuration or request.
- Never reuse a rejected model slug. Refresh `orchestrator_capabilities`, pick another valid slug in the same vendor family or omit `target.model` (unless the user pinned a model, in which case report unavailability without switching), and report the fallback.
- On quota or rate-limit exhaustion, skip that quota pool for the rest of the thread. Choose another available vendor family from `orchestrator_capabilities`. For an unlisted fallback, cap effort at the role's configured budget and respect the fallback model's bounds. If no allowed level fits, choose another eligible model. In the final reply, name the fallback and the exhausted pinned entry so the user can reorder or replace it via `/setup`. Include the failed empty worktree in cleanup.
  - Never replace independent `verify` or `interrogate` with a main-thread self-check. If no distinct non-author vendor family remains, report `BLOCKED` or flag the missing review. If no `pangu-models.md` exists, remind the user once that `/setup` pins working models.
- Report every missing model or vendor family. Never substitute another vendor silently or mislabel a same-vendor review as cross-vendor.
- Pick distinct enabled vendor families for cross-vendor panels (`arena`, `interrogate`, `verify`, `decision-log`), preferring one flagship per family (Google, Anthropic, OpenAI, DeepSeek).
- For standalone work, cap async waves at 4 to 6 concurrent workers (2 or 3 workers are valid when fewer independent lanes exist) and compile-heavy builders at 2 to 3. For multiple sessions or competing heavy commands apply [Batch coordination](#batch-coordination). Split large greenfield surfaces along settled contract boundaries (for example, protocol/core logic versus UI/packaging) instead of assigning a monolithic multi-subsystem build to one worker.
- While any `implementation`, `test`, or `verify` worktree worker is running, never run full builds, packaging (`build.sh`), or full test or lint suites (`cargo test`, `swift test`, `lint.sh`) in the main thread. Remove temporary main-thread `/tmp` probe directories before handback unless saved as requested visual evidence.
- Wait reactively for completion notifications. Never poll `task_status`. Cancel unneeded runs with `task_cancel`.
- Start a fresh `delegate_task` for every new review, re-check, fix round, retry, or next queue item. Never use `t3_thread_send` for delegate reviews. Forward the original brief, later directives, prior findings, prior branch, and any exact environment variables, flags, or toolchain invocations a prior verifier used to reproduce a failing check (redacting any secrets, tokens, or credentials from prior receipts first).

## Worker rules and kickoff contract

Put `Worker Rules` on line 1, `Read <abs-path>/pangu/worker.md before anything else.` on line 2, and the 7-rule block below at the top of every worker kickoff:

```text
Worker Rules
Read <abs-path>/pangu/worker.md before anything else.
1. Serve the human owner.
2. Never auto-trigger pangu or spawn nested subagents unless directed.
3. Follow Red-before-Green TDD for every production code edit.
4. Meet stated acceptance checks with no speculative refactors or weakened assertions.
5. Return ISSUES on failing checks at this head or proven in-scope bugs; return BLOCKED only on missing required runtime dependencies, permissions, design evidence, or verification prerequisites (naming the exact blocker). Report pre-existing unreached base bugs in one line.
6. Return real command receipts, changed paths, and (for worktree writers) branch, worktree_path, and base_sha..head_sha.
7. Never call a tool that prompts the human, never call watch_pull_request, and pause only for deploys, data deletion, force-pushes to shared branches, unasked merges, or external messages.
```

Include in every kickoff:

- User goal, work type and settled data shapes. For feature writers, include the [feature design check](#feature-design-check) evidence.
- File pointers to read (never paste full-file dumps).
- Exact in-scope and out-of-scope paths.
- Pass predicates and exact verification commands.
- Any explicit TDD override authorized by [the tdd skill](../tdd/SKILL.md#proof-by-change-type).
- For verification or benchmark briefs: exact commit SHAs, plus sample count, unit, and run order for measurements.

## Throughput checkpoint

Explicitly record all four labeled items in the main thread before multi-step or implementation dispatch, and rewrite all four at every phase or scope-change boundary (write `n/a` with reason when inapplicable; never omit items or collapse them into casual prose):

- **Blocking first steps.** Prerequisites that must finish before workers start.
- **Independent workstreams.** Parallel tasks with disjoint file scopes.
- **Shared mutable state.** Shared files, keys, or branches. Give each worker its own write target and merge on read, or serialize with a single writer.
- **Smallest safe decomposition.** Smallest split keeping each edit focused and verifiable.

Assign code-coupled work to one owner. Reserve fan-out for slices with independent files, branches, or artifacts.

## Feature design check

Apply this check to **every feature production or test writer**, including prerequisite scaffolding, Red tests, retries, fixes, resumed work and features inside other playbooks. Read-only design, throwaway prototypes and maintenance outside a feature are out of scope. Classify by the work requested, even when the brief omits the playbook or uses another role.

1. **Track scope in the main thread.** Start a new feature at revision 1. On resume, recover the last revision and decisions from the prior record. Increment immediately when a directive or finding changes behavior, defaults, data sources, permissions, external contracts, data models or module boundaries. Stop affected work, cancel obsolete runs and invalidate earlier evidence, even if the owner stays the same. Reject stale results before integration. Repeat [feature Gates 1–3](../pangu/playbooks/feature.md#gate-1-product-contract) for the new revision. A same-scope retry can retain the revision and design. Refresh the checkpoint at phase changes. Each of the four sections must carry the revision at which it was assessed.
2. **Before dispatch**, publish the [settled architecture handoff](../architect/SKILL.md#present-the-settled-architecture) in the main thread. Cite that message in `architecture.handoff` and only then set `architecture.published` to `true`. Compare the latest request and contracts with the [product decision](../product-design/SKILL.md#when-to-run-and-status-values), [arena decision](../arena/SKILL.md#when-to-run-and-exemptions), handoff and [checkpoint](#throughput-checkpoint). Pin the starting commit and run the [checker](scripts/check_design_gate.py) at that commit. After Worker Rules, pass the absolute checker path, record, dispatch receipt and all attempt parameters. Keep secrets out of the record.
3. **Before the first edit**, the worker compares the brief with the published decisions and runs the pre-edit check in its own checkout. Return the pre-edit receipt with the result. If a new user-visible choice emerges, follow the [worker stop rule](../pangu/worker.md#before-feature-edits). Review its impact, source and validation against the contract and [decision log](../decision-log/SKILL.md). Refresh affected gates and issue a new attempt before work resumes.
4. **Before integration**, obtain the [TDD receipt](#tdd-receipt) and run the integration check in the worker checkout against the original parameters and current design. Compare `worker_head` with the exact result under review. Audit thread and tool history for the actual order of publication, dispatch check, dispatch, pre-edit check and first write. Check the diff against that scope. Receipts cannot prove timing, authorship, publication or completeness, or intercept T3 calls.
5. **Fail closed.** Missing, inconsistent or stale evidence, an unavailable checker or any nonzero exit blocks dispatch, edits and integration. Report `BLOCKED` with the missing prerequisite. Correct the source decision before retrying.

Set `SKILLS` to the absolute directory containing `agent-dispatch` in the main checkout. Run from the target repo root. Worktrees can exclude ignored skills. Use `--example RUN`, `--example REUSE` or `--example EXEMPT` alone to print a revision 1 JSON template. Replace sample evidence and commit references. A plain check reads JSON on stdin and prints `PASS` or `BLOCKED` with the reason. It issues no receipt. This plain example covers an internal feature.

```sh
python3 "$SKILLS/agent-dispatch/scripts/check_design_gate.py" --revision 1 --mode interactive <<'JSON'
{
  "scope_revision": 1,
  "scope": "Index parsed rows by ID inside the importer",
  "product_design": {
    "revision": 1, "status": "EXEMPT", "rule": "Directed engineering feature",
    "reason": "Only internal lookup changes. Import results and inputs stay identical.",
    "new_user_behavior": false, "contract_change": false, "product_trigger": false
  },
  "arena": {
    "revision": 1, "status": "EXEMPT", "rule": "Localized single-module change",
    "hard_trigger": false, "evidence": "Importer-local, no persisted or public format change"
  },
  "architecture": {
    "revision": 1, "status": "SETTLED", "handoff": "Main thread, importer revision 1",
    "candidates": "Use a dict over a sorted index for repeated exact lookups",
    "signatures": "index(rows: list[Row]) -> dict[str, Row]",
    "seam": "Pure importer index with in-memory rows",
    "files": "importer.py, test_importer.py", "defaults": "None",
    "checks": "Import a duplicate ID twice and confirm the first row still wins"
  },
  "throughput": {
    "revision": 1, "blocking": "Pin duplicate handling", "independent": "n/a, single module",
    "shared": "Importer tests", "split": "One owner for tests and code"
  }
}
JSON
```

For `RUN` or `REUSE`, supply `revision`, `status`, `contract` (repo-relative `doc/<slug>/product-design.md`) and `commit` (full SHA). For `REUSE` also require `"contract_change": false` and cite covering IDs in the handoff. For legacy reuse without a status line, include `legacy_approval` with the prior approval reference. Use `--mode unattended` only for an active unattended session. For `arena` use `{"revision":1,"status":"RAN","evidence":"<chosen base and synthesis reference>"}` or the current revision, exact exemption, actual trigger assessment and evidence. For an earlier competition, set `arena.covers_revision` to the current integer revision only if the decision still covers it. The alias `settled_revision` remains valid. If both appear, both must equal the current revision. Never copy a new revision number onto an obsolete design.

**Phase approval.** For a phased contract, replace inline decisions such as `- Phase: Voice IA [Agreed], Installer [Draft]` with one exact row per phase in the committed contract. Retain the global status.

```text
- Status: Agreed
- Phase status: P1 = Agreed
- Phase status: P2 = Draft
```

Use unique IDs `P1`, `P2`, … (positive decimal, no leading zeros). Set `"phase":"P1"` inside `product_design` for this attempt. The selected row and global approval must both permit work. `Agreed` permits either mode. `Assumed (unattended)` requires unattended mode. `Draft` blocks work. Without phase decisions the existing global rules apply. The checker recognizes inline Draft or Assumed on a `- Phase:` line. Review free text and match the selected ID to the actual scope and plan. Refresh the contract SHA and design after migration.

**Receipts for one attempt.** Use the main thread's current revision and mode, a stable task ID and a fresh attempt ID for each dispatch, including retries and resumes. Pin `start` with `git rev-parse HEAD` before dispatch. Pass this full SHA unchanged to the worker and reviewer. Use a separate private directory `proof` outside the repo per attempt. Transfer files intact if the directory is not shared. Set these variables and the same arguments in each checkout. Run only the command for the current stage and stop on error.

```sh
gate="$SKILLS/agent-dispatch/scripts/check_design_gate.py"
set -- --revision "$revision" --mode "$mode" --task "$task" --attempt "$attempt" --start-sha "$start"

# Main thread at the pinned commit, after publication
python3 "$gate" "$@" --stage dispatch < "$proof/design.json" > "$proof/dispatch.json"

# Worker at the same commit, before any write
python3 "$gate" "$@" --stage pre-edit --dispatch-receipt "$proof/dispatch.json" \
  < "$proof/design.json" > "$proof/pre-edit.json"

# Main thread in the worker checkout at the result commit
python3 "$gate" "$@" --stage integration --dispatch-receipt "$proof/dispatch.json" \
  --pre-edit-receipt "$proof/pre-edit.json" --tdd-receipt "$proof/tdd.json" \
  < "$proof/design.json" > "$proof/integration.json"
```

Each successful stage emits one JSON line with `status`, `role`, `task`, `attempt`, `revision`, `mode`, `start_sha` and `design_sha256` (SHA-256 of the entire record serialized with Python's `json.dumps(record, sort_keys=True, separators=(",", ":"))` and UTF-8). Pre-edit checks the dispatch receipt. Integration requires both matching roles, verifies the start commit is in the actual worker HEAD history and adds `worker_head`. Preserve each attempt's receipts for [verification](../verify/SKILL.md).

### TDD receipt

Before dispatch, choose the [TDD proof by change type](../tdd/SKILL.md#proof-by-change-type). Feature implementations use `red-green` by default, including slices with initial scaffolding. For an exception, set the top-level design field `tdd_kind` before dispatch and record the explicit assignment or override in the kickoff. The design digest pins this choice.

The worker supplies `tdd.json` for integration only. Use these exact fields. Replace the example values with the actual attempt IDs, full lowercase Git hashes, commands, exit codes and output paths.

```json
{
  "task": "importer", "attempt": "a1", "kind": "red-green",
  "start_sha": "<pinned start>", "worker_head": "<result HEAD>",
  "red": {"sha": "<Red commit>", "command": "python3 -m unittest test_importer", "exit_code": 1, "evidence": "red.log"},
  "green": {"sha": "<Green commit>", "command": "python3 -m unittest test_importer", "exit_code": 0, "evidence": "green.log"}
}
```

Both commits must change their parent's tree, have one parent and lie in `start_sha..worker_head`. Red must be a strict ancestor of Green. Later green refactors are allowed. For an independent Red worker, start the implementation attempt at the pre-Red base, run pre-edit, then fast-forward to the reviewed Red commit and reproduce the failure before Green. Retain both attempts.

Each exception keeps `task`, `attempt`, `start_sha`, `worker_head`, sets `kind` to the pinned value, adds `"kickoff":"kickoff.txt"` and includes only the proof objects below. Use the same four fields as above for each object. The result commit must be nonempty with one parent.

| Kind | Scope | Proof objects |
| --- | --- | --- |
| `red-only` | Independent failing tests only | `red` at worker HEAD |
| `scaffold-only` | Prerequisite scaffolding only | `green` at worker HEAD |
| `code-hygiene` | Authorized deletions only | `green` at worker HEAD |
| `static-check` | Diagnostic fix with unchanged behavior | `red` at start, `green` at worker HEAD |
| `verify-infra-test` | Mode 2 helper or driver | `red` at start, `green` at worker HEAD |
| `verify-infra-live` | Mode 1 helper or driver | `doctor` and feature drive `green` at worker HEAD |

Use integer exit codes 1–255 for Red and 0 for Green and Doctor. Each `evidence` and `kickoff` must reference a separate nonblank local file, absolute or relative to `tdd.json`. Save actual redacted command output. The checker verifies file presence and Git order. Review the kickoff, every diff and the logs for correct scope, test coverage, the intended failure and subsequent success. It cannot authenticate files, classify edits or rerun commands. Retain all logs alongside the receipts.

## Parallel fan-out and aggregation

- Declare wave shape before launch: disjoint partition, race on identical briefs, or mix. For races, declare `first pass`, `rank all`, or `best-of` and each arm's model up front.
- Require each worker to return `PASS`, `ISSUES`, or `BLOCKED` with evidence, listing every defect it can prove.
- Drop any verification or benchmark result missing required commit SHAs or measurement method. Respawn once. After a second miss, record the gap and treat a required slice as `BLOCKED`, never `PASS`.
- In a partition wave where every slice is required (such as `verify`), any dropped slice yields `BLOCKED`. In best-effort exploration or adversarial waves (such as `interrogate` with at least one completed audited adversary), proceed with `N-1` workers and report the gap.
- Consolidate results in the main thread into one summary table, issue one-liners, gaps or dropouts, and any race rule. Never paste raw worker dumps.

## Snapshot uncommitted changes

Worktrees start from `HEAD` and omit uncommitted edits. Keep task writes off trunk per [Task branch isolation](../pangu/SKILL.md#task-branch-isolation).

- **Out-of-scope uncommitted user edits on the main checkout.** Never touch, revert, or stage unrelated user files. When the main checkout has uncommitted edits to **tracked** files, avoid dragging those edits onto a new feature branch or running `isolation: "shared"` reviewers over the dirty tree: integrate reviewed commits on a clean branch/worktree (or explicitly exclude the unrelated paths and use `isolation: "worktree"` for verification lanes). When all tracked files are clean and only unrelated **untracked** directories exist (such as a local `doc/` folder), strictly read-only review lanes inspecting `git diff <base>..<head>` may still use `isolation: "shared"` without creating an extra worktree.
- **Confirmed in-scope uncommitted user edits at task start.** When existing unstaged or staged edits are confirmed in scope for `feature`, `refactoring`, or `bug-fix`, commit them onto the task's working branch (or explicitly include them in the first baseline commit) before launching parallel worktree workers, so early worktrees do not build or lint against stale `HEAD` files.
- **Uncommitted in-scope edits (`code-hygiene` or `interrogate`).** When a workflow runs on uncommitted in-scope edits not ready to keep as a commit:

1. Audit scope across staged, unstaged, and untracked paths. Exclude unrelated edits.
2. If an in-scope file mixes user-staged unrelated hunks, isolate only in-scope hunks or ask the user to stash or commit unrelated hunks first.
3. Record `<pre-temp-sha>`.
4. Preserve out-of-scope staged state. Use a temporary branch or separate checkout or index whenever the index holds intent-to-add or unmerged entries (which `git write-tree` cannot represent).
5. Commit only in-scope hunks to the temporary snapshot commit and launch worktree workers from it.
6. Never drop or `git reset --hard` that snapshot commit. Restore per the caller's contract: `interrogate` leaves the caller's branch and index untouched, while `code-hygiene` keeps the snapshot through `verify` then runs `git reset --mixed <pre-temp-sha>`.

## Worktree handoff and stall recovery

1. Integrate prerequisite worker commits (types, contracts, failing tests, scripts) to `HEAD` before launching parallel `isolation: "worktree"` workers (for single-owner slices, see [architect](../architect/SKILL.md#sequence-foundations-and-hand-off)). Never create child checkouts with shell commands.
2. Require every worktree writer to commit verified edits directly on the T3-prepared worktree branch (do not create extra `git checkout -b` branches unless explicitly directed) and return `branch`, `worktree_path`, and `base_sha..head_sha`.
3. Review `git diff <base_sha>..<head_sha>` and `git log -p` in the main thread.
4. Before fast-forwarding or integrating, confirm `HEAD` equals the [pinned base SHA](../pangu/SKILL.md#task-branch-isolation) and `git status --porcelain` is empty. If another session moved `HEAD`, inspect the delta, preserve its work, and select a clean base without a force reset. Recheck both conditions, integrate accepted commits, and re-verify the integrated head.
5. Before final handback, audit and prune this task's confirmed `safe` integrated worker worktrees and temporary branches with [the worktree cleanup playbook](../pangu/playbooks/worktree-cleanup.md) so completed tasks do not leak stale worktrees.

Judge worker liveness by observable side effects (commits, file updates, log growth). Cancel a stalled worker with `task_cancel` and launch at most one replacement carrying prior state and failure reason. When a cancelled worker leaves dirty edits behind (even after recovering its diff onto a replacement branch), include that cancelled worktree in the final [worktree-cleanup](../pangu/playbooks/worktree-cleanup.md) audit as `wip` so it is surfaced for explicit user cleanup rather than left orphaned.
