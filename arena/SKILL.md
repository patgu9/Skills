---
name: arena
description: "Run parallel cross-vendor candidates (read-only design runs or isolated worktree implementation runs) on the same brief, score with a cross-vendor judge, pick one base, and hand-graft winning ideas. Use /arena or escalate from architect, multi-phase-plan, or pangu."
disable-model-invocation: true
---

# Arena

Run `/arena` when [architect](../architect/SKILL.md) or [multi-phase-plan](../pangu/playbooks/multi-phase-plan.md) hits a trigger below before locking an architecture shape, or when competing implementation shapes merit side-by-side comparison. Do not run a second arena once a design is settled unless you reopen it.

## When to run and exemptions

Run `arena` whenever **any** of these hard triggers applies (evaluate **before** picking a winning shape in `architect` or freezing `doc/<slug>/plan.md` in `multi-phase-plan`):

1. **Explicit request.** The user invokes `/arena` or asks for competing designs or implementations.
2. **Hard-to-reverse contract or schema boundary.** The change introduces or materially alters a persistent storage schema or migration, public/external wire protocol, cross-process/cross-language IPC or FFI boundary, or public library/CLI/API contract with downstream consumers.
3. **High-stakes concurrency or state-machine architecture.** The change introduces or redesigns a concurrent state machine, distributed/async coordination lifecycle (locking, retries, queuing, actor isolation), or a security, permission, or isolation boundary.
4. **Documented architecture divergence or multi-PR top-level foundation.** The change materially diverges from an architecture or constraint already documented in repo `README`s, ADRs, `AGENTS.md`/`CLAUDE.md`, or enforced architecture guards, or settles the top-level cross-module architecture in [multi-phase-plan](../pangu/playbooks/multi-phase-plan.md) before decomposing work into PRs when 2+ viable structural decompositions exist.
5. **Cross-module architectural fork.** A change spanning multiple modules has 2+ genuinely viable, incompatible data-model or ownership shapes where switching later would require rewriting multiple modules.

Default run mode by caller:

- **`architect` or `multi-phase-plan` (pre-coding).** Default to a **Read-only design run** (`role: "design"`, `isolation: "shared"`), returning the winning architecture contract and synthesis note before writing code or freezing `doc/<slug>/plan.md`.
- **Implementation comparison.** Use an **Implementation run** (`role: "implementation"`, `isolation: "worktree"`) when shared contracts are framed and competing working implementations merit side-by-side comparison.

**Valid exemptions** (explicitly record `arena: EXEMPT (<exact matched skip rule>)` using the bold label below in the `architect` handoff or `doc/<slug>/plan.md`). Structural exemptions (1–3) apply **only when no hard trigger (1–5) holds**; only **Earlier settled arena** or **Explicit user opt-out** overrides a hard trigger:

- **Localized single-module change.** Single-module edit with an existing clear seam and no new persistent, wire, IPC, FFI, or public contract.
- **Purely additive extension.** Additive field or option following an already-settled repo pattern or schema, with no new external network or credential boundary, no relaxation of an enforced architecture guard, and no incompatible data-model fork (such as static allowlist vs. dynamic cloud catalog).
- **Behavior-preserving refactor.** Keeps existing module boundaries, concurrency models, and external contracts intact.
- **Earlier settled arena.** Already settled by an earlier `arena` run in the same task or top-level `multi-phase-plan` (do not re-run per PR unless reopening the settled architecture or introducing a new hard-trigger boundary).
- **Explicit user opt-out.** User explicitly opts out of `arena`.

On a [scope revision](../agent-dispatch/SKILL.md#feature-design-check), reassess all triggers before choosing a design. Reuse an earlier synthesis only after confirming that it still covers the current revision. Reopen competition if the data model changes or a new hard boundary appears.

Follow [agent-dispatch](../agent-dispatch/SKILL.md) for capability discovery, cross-vendor routing, and `Worker Rules`. Track six phases: Frame, Compete, Judge, Pick, Graft, Verify.

## Phase 1. Frame

Write one identical brief for every runner covering: problem context and grounding files, exact target artifact, exact file scope, and required constraints.

Write a separate 3-to-6-criterion gradeable rubric kept hidden from runners (visible only to the judge and you).

## Phase 2. Compete in parallel

Before an implementation run, confirm architecture framing via [architect](../architect/SKILL.md) (or frame shared contracts in Phase 1) and commit all prerequisite types, contracts, and grounding files to `HEAD`.

Launch 2 or 3 runners from distinct enabled vendor families (`mode: "async"`) with `Worker Rules`:

- **Implementation run.** `delegate_task` with `role: "implementation"`, `isolation: "worktree"`, and mandatory [tdd](../tdd/SKILL.md).
- **Read-only design run.** `delegate_task` with `role: "design"`, `isolation: "shared"`, forbidding repo edits and assigning disjoint scratch paths if drafts are written.

Launch every runner in one wave before reading any output. Require each runner to return its artifact plus a short rationale listing rejected alternatives. Never share one candidate's output with another runner.

Handle vendor and runner gaps:

- **Fewer than 2 distinct vendor families enabled.** Report the gap. Ask the user before repeating a vendor in `interactive` mode. In `unattended` mode, repeat an enabled vendor, log it in `decisions.tsv` when active, and never mislabel repeated arms as distinct vendors. Never silently substitute a user-pinned model.
- **Runner dropout.** Continue with remaining candidates and report the dropout.
- **Fewer than 2 candidates finish.** Skip Phases 3 through 5 and report `no comparison` plus the dropout. Ask whether to retry Phase 2 or evaluate the lone artifact outside `/arena`, or stop with the gap in `unattended` mode.

## Phase 3. Run a cross-vendor judge

When at least 2 candidates finish, select one enabled judge from the `arena cross-judge pool`. Require a known vendor family different from the parent's. Exclude `auto` and `inherit-parent`. Prefer families that ran no candidate, preserving pool order within each group. If only a runner family qualifies, disclose the overlap in the synthesis and independently cross-check its candidate's scores against the rubric and source evidence.

Dispatch a read-only judge (`delegate_task`, `role: "review"`, `isolation: "shared"`, `mode: "async"`). Pass the brief, rubric, and neutrally labeled candidates (`Candidate A`, `Candidate B`) with rationales and paths or commit ranges. Omit model names, vendor names, and your own scores.

Require per-criterion scores, rationale, and one recommended base. Retry a failed call once with another eligible family in the same preference order. If the parent family is unknown or no eligible judge succeeds, skip the judge and report the gap.

## Phase 4. Pick one base

Read every candidate (full diffs for code) and score against the rubric while the judge runs. When your scores disagree with the judge, inspect both rationales and candidate rationales before deciding. Break ties by cleaner boundary or smaller API.

## Phase 5. Hand-graft

Pull 1 or 2 concrete winning ideas from rejected candidates into the base by hand without pasting sections verbatim. For code runs, integrate the base first and apply grafts via a worker under [agent-dispatch](../agent-dispatch/SKILL.md) and [tdd](../tdd/SKILL.md).

If candidates converge, keep the consensus shape without grafting. If viable candidates diverge across incompatible architectures, let the Phase 1 rubric decide without averaging them. Reframe and rerun from Phase 1 only when an identified gap in the brief or rubric prevents deciding.

## Phase 6. Verify

- **Implementation run.** Route synthesized code through [verify](../verify/SKILL.md), then [ship](../ship/SKILL.md) when delivery is requested after `PASS` or `PASS+NOTES`.
- **Design run.** Check all constraints and failure modes, escalate high-risk designs to [interrogate](../interrogate/SKILL.md), and hand back to the caller ([architect](../architect/SKILL.md) or [multi-phase-plan](../pangu/playbooks/multi-phase-plan.md)).

If verification uncovers a missed defect that a rejected candidate caught, return to Phase 5 and graft its fix. Otherwise treat it as a Phase 1 gap and rerun.

## Output

Deliver one synthesized artifact (or `no comparison` when fewer than 2 candidates finished) with a 6-item synthesis note:

- **Chosen base** (or `no comparison`)
- **Judge verdict**
- **Grafted ideas** (by neutral label, or none)
- **Rejected approaches**
- **Convergence and dropouts**
- **Verification status**
