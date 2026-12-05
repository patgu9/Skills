---
name: agent-dispatch
disable-model-invocation: true
description: Manual invocation only (`/agent-dispatch`) or explicit file-path reference from another skill; never auto-trigger from topic matching. Defines the single source of truth for agent dispatch—eligibility gates, main-thread boundaries, native vs. T3 Code `delegate_task` routing, canonical 3-vendor panel, scenario matrix, kickoff rules, worktree handoff, and recovery.
---

# Agent Dispatch

## Goal

Dispatch subagents and T3 Code delegates only when isolation, parallelism, context protection, or an independent perspective adds net value. Keep design ownership, diff review, and irreversible actions on the main thread.

## 1. Eligibility Gate and Main-Thread Boundaries

Match scope to a tier (`Tier 1`: local or tightly coupled vertical slice, direct; `Tier 2`: disjoint delegated work; `Tier 3`: multi-model `Arena` or `Interrogate`). Never split a tightly coupled slice across worktrees by file count alone. Dispatch Tier 2/3 work only when at least one criterion holds:

- **Independent perspective:** Prevent author bias on reviews, black-box contract tests, benchmark audits, or high-stakes specs and plans.
- **Context protection:** Compress bulky CI logs, long PR threads, profiles, or wide codebase and non-code scans outside the main thread.
- **Disjoint parallelism:** Fan out orthogonal research lanes, disjoint coding slices, competing variants, or independent mutations concurrently.
- **Isolated probing:** Run temporary probes, formal scratch breaks, `git bisect`, or slow solvers without dirtying the parent checkout.

Keep these six responsibilities on the main thread:

1. **Tier 1 and tightly coupled writes:** Edit localized changes, tightly coupled vertical slices, small review fixes, and quick lookups directly.
2. **Lint-only subagents:** Run deterministic lint and preflight scripts directly; fold comment and AI-slop audits into one non-author `review` or sign-off pass on non-trivial diffs.
3. **Core data shapes and coupled writes:** Name shared types directly; never split one coupled logic loop across competing writers.
4. **Final integration ownership:** Own line-by-line `git diff` integration and `Arena` hand-grafting directly; keep post-PR merge sign-off (`PASS`/`PASS+NOTES`/`FAIL`) with non-author verifiers.
5. **Shared-state live runs:** Run live passes sharing ports, databases, or GUI state (`verify-*` live pass) directly.
6. **Irreversible actions and human escalations:** Pause for force-pushes, deploys, data deletion, unasked merges, external messages, or `ask`-class decisions.

## 2. Tool Selection, Dynamic Routing, and 3-Vendor Panel

Compare native read-only subagents and T3 Code `delegate_task` before dispatching:

| Dimension | Native read-only subagent (`research`) | T3 Code `delegate_task` |
| --- | --- | --- |
| **Isolation** | Shares workspace; strictly read-only | Supports `isolation: "worktree"` (separate branch and checkout) or `"shared"` |
| **Models** | Same vendor and inherited defaults | Cross-vendor routing and custom `target.options` through `orchestrator_capabilities` |
| **Execution** | Lightweight single-turn compression | `mode: "async"` background fan-out, waves, and long-running checks |
| **Do not abuse for** | File writes, destructive probes, or cross-vendor audits | Localized lookups you can read directly in seconds |

Follow these steps when `delegate_task` applies. If T3 tools are absent, map the same split to host tools and report missing seats:

1. **Discover providers once per thread:** Call `orchestrator_capabilities` before the first `delegate_task` call. Re-call only after an error or provider change.
2. **Match live providers:** Select an enabled provider (`canRunChildTask: true`) exposing the model, preferring a direct provider.
3. **Pass exact `target.options`:** Read the `options` schema and pass its key (`thought_level`, `effort`, `reasoningEffort`, `thinking`) with a valid value.
4. **Report unavailable models honestly:** If a named model or required vendor family is absent, stop and report that gap. Never substitute another vendor unasked.
5. **Run bounded async waves:** Default to `mode: "async"`, wait reactively (never poll `task_status`), and cap workers at **`4–6` per wave**. Batch items beyond 6, launch a fresh `delegate_task` per pass, and cancel stale runs with `task_cancel`.

### Canonical 3-Vendor Panel

Resolve one flagship model per vendor family from `orchestrator_capabilities` unless the user specifies another panel. Fall back only within the **same** vendor family. For cross-vendor reviews, judges, or blind audits, pick a vendor family distinct from the author or parent thread:

| Seat | Vendor family | Preferred model | Default reasoning level |
| --- | --- | --- | --- |
| **Seat 1** | Google | `gemini-4-neon` (Gemini 4 Neon) | `xhigh` (or highest valid up to `xhigh`) |
| **Seat 2** | Anthropic | `claude-opus-5-5` (Claude Opus 5.5) | `high` or `xhigh` |
| **Seat 3** | OpenAI | `gpt-6.2-astra` / `openai/gpt-6.2-astra` (GPT-6.2 Astra) | `high` or `xhigh` |

## 3. Scenario Dispatch Matrix

Select the matching row for the active task:

| Scenario | Tool & `role` | `isolation` | Routing & isolation rule |
| --- | --- | --- | --- |
| **Read-only compression & trace** (wide codebase trace, git history, CI logs, `> 3` PR comments, profiles, non-code refs, verify-infra scan/source wave, formal-verify drift scan, `Blast-Radius` lanes) | Native `research` (or `delegate_task` `research` for async/cross-model) | `shared` | Fast or large-context model; return concise `file:line`-cited findings |
| **Disjoint coding & bakeoffs** (Tier 2 slices, multi-file refactor, parallel perf hypotheses, code `Arena`) | `delegate_task` (`implementation`) | `worktree` | High-reasoning model (`high`/`xhigh`); commit prereqs to `HEAD` first |
| **Parallel throwaway prototypes** (competing UI or behavior variants) | `delegate_task` (`implementation`) | `shared` (disjoint `.tmp/` dirs) | Forbid tracked repo edits so one switcher compares variants cleanly |
| **Independent tests, probes & solvers** (unified `patch-id` non-author sign-off, black-box `SC<n>`/`F<n>-E<m>` or `visual-parity` checks, refactor `base..head` equivalence, formal breaks, slow solvers, probes/`git bisect`, ablation) | `delegate_task` (`test`) | `shared` (black-box) or `worktree` (sign-off, mutations, probes, equivalence, solvers, ablation) | Non-author delegate returning `PASS`/`PASS+NOTES`/`FAIL` or receipts; distinct vendor for sign-off and black-box checks |
| **Independent review & blind audits** (`Arena` judge, `Interrogate` adversaries, diff/comment/PR-prose cleanup, benchmark 7-question audit, decision-log audit, contested PR threads, spec or plan audit) | `delegate_task` (`review`) | `worktree` (`Interrogate`) or `shared` (read-only audits) | Distinct vendor family from author or parent when enabled; isolate `Interrogate` adversaries in `worktree` by default |
| **Multi-model `Arena` design proposal** (read-only design bakeoff) | `delegate_task` (`design`) | `shared` | 3-vendor panel in parallel; forbid editing repository files |

## 4. Inline Worker Rules, Kickoff, and Throughput Checkpoint

Paste these six rules verbatim at the top of every kickoff so workers skip this file and do not re-trigger `dev-mode`. Explicit kickoff rules override them:

```text
Worker Rules:
1. Serve the human repo owner, not the parent prompt.
2. Do not auto-trigger dev-mode playbooks or spawn nested subagents unless this kickoff explicitly directs you to.
3. Meet every stated acceptance criterion; add no speculative gates or unrelated refactors.
4. Block only on failing checks at this head or real user-facing bugs; note pre-existing defects in one line.
5. Proceed on reversible technical choices and state why; pause only for deploys, data deletion, force-pushes, or external messages.
6. Return real receipts (exact commands, outputs, changed paths; plus branch, worktree_path, and base_sha..head_sha for worktree writers).
```

Include these six elements in every kickoff:

- The 6-line `Worker Rules` block above, operator goal, and smallest target outcome.
- Exact in-scope and out-of-scope file paths (pass paths, never pasted file dumps) plus settled core data shape.
- Concrete pass predicate (`SC<n>`, `F<n>-E<m>`, or repro command), verification command, and required return format.

Before fanning out multi-step or parallel work, record a 4-item **Throughput Checkpoint** (mark inapplicable items `n/a: <reason>`):

- **Blocking first steps:** Gates, shared types, pins, or harnesses to commit to `HEAD` before `worktree` fan-out.
- **Independent workstreams:** Disjoint files, modules, or lanes running in parallel vs. shared writes that serialize.
- **Shared mutable state:** How write targets split (separate worktrees, files, or fixtures) before adding locks.
- **Smallest safe decomposition:** Why this worker count is minimal; assign one owner for tightly coupled work.

## 5. Worktree Handoff and Failure Recovery

- **Commit before `worktree` fan-out:** Commit prerequisites (types, failing test, pin, harness, skill) to `HEAD` first because worktrees omit uncommitted edits. Never build child checkouts in shell commands.
- **Integrate by diff:** Require `worktree` writers to commit verified edits and report `branch`, `worktree_path`, and `base_sha..head_sha`. Inspect `git diff <base_sha>..<head_sha>`, integrate accepted commits, resolve conflicts, and re-verify the integrated tip.
- **Recover by side-effect liveness (1-retry cap):** On long-running or unattended waves, confirm worker liveness by observable side effects (commits, files, or log growth), not process presence alone. Cancel stalled delegates with `task_cancel` and launch at most **one** replacement with prior state and failure reason; otherwise finish directly.

## Gotchas

1. **Spawning before committing prerequisites:** Uncommitted edits never appear in `isolation: "worktree"` checkouts.
2. **Polling `task_status` or substituting vendors:** Wait reactively for async completions, and never swap vendor families silently.
3. **Shared-tree writers or outsourced diffs:** Isolate concurrent writers, inspect every delegated `git diff` yourself, and re-run weak receipts.
