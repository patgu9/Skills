---
name: pangu
description: "Orchestrate non-trivial product design, technical architecture, TDD engineering implementation, independent verification, PR delivery and monitoring, prototypes, investigations, performance work, and autonomous runs. Do not trigger on casual chat, pure general questions and answers, pure prose edits, or delegated worker prompts that start with Worker Rules."
---

# Pangu

Route every non-trivial development task to one active stage or playbook. Load cognitive and specialist skills on demand.

## Startup and lazy loading

- Check [Batch coordination](../agent-dispatch/SKILL.md#batch-coordination) before dispatch when sessions share a goal or worktrees compete for build capacity.
- **First reply.** Restate the user's goal and smallest target outcome in plain words. Proceed on reversible steps without asking permission, except when [product-design](../product-design/SKILL.md#when-to-run-and-status-values) triggers in `interactive` mode (where direction and contract alignment take precedence) or when diverging materially from an architecture already documented in the repository.
- **On-demand requirement deepening.** When domain terms, problem framing, or acceptance bounds are unclear on any task type, load [reframe](../reframe/SKILL.md), [sharpen](../sharpen/SKILL.md), or [in-your-own-words](../in-your-own-words/SKILL.md). When invoked inside `pangu` or `product-design`, continue with the rewritten prompt instead of stopping.
- **On-demand context rebuilding.** When existing architecture, design history, or recent threads are unclear on any task type, load [how](../how/SKILL.md), [why](../why/SKILL.md), [teach](../teach/SKILL.md), or [recall](../recall/SKILL.md).
- **Single-row playbook selection and reset.** Match one row in the **Playbooks** table below and read only that file. Never bulk-load unselected playbooks. Load **Stages** only when the active playbook reaches that gate. When the user shifts goals or says "new task", drop the old playbook and pick a new row. When a `refactoring` task also introduces a new public API, FFI boundary, or concurrent state machine, keep `refactoring` as the primary playbook for existing code while applying [architect](../architect/SKILL.md) Pre-ship checks and [verify](../verify/SKILL.md) risk gates to the newly introduced surface.

## Core invariants

1. **Main and worker separation.** Follow [agent-dispatch](../agent-dispatch/SKILL.md). Keep framing, design, diff review, integration, and final reports in the main thread. Delegate production and test edits to isolated worktree workers with `Worker Rules`.
2. **Product design.** Apply the [product decision](../product-design/SKILL.md#when-to-run-and-status-values) before every feature, including new capabilities inside other playbooks. Default to design for new user behavior. Reuse an accepted contract only within its existing scope. Never inline `prototype` inside `product-design`.
3. **Mandatory architecture.** Run [architect](../architect/SKILL.md) after `product-design` (routing unsettled empirical forks through [prototype](playbooks/prototype.md) and multi-phase interactive scope through [multi-phase-plan](playbooks/multi-phase-plan.md) first), before every `feature` (even small ones), and before cross-boundary bug fixes or refactors. Evaluate [arena](../arena/SKILL.md#when-to-run-and-exemptions) before freezing top-level multi-PR architecture or picking a winning shape in `architect`. Use the [feature design check](../agent-dispatch/SKILL.md#feature-design-check) before feature edits, including resumed work.
4. **Universal TDD.** Follow [tdd](../tdd/SKILL.md) for every production code change (`feature`, `bug-fix`, `refactoring`, `perf-forensics`, review fixes). Only throwaway `.tmp/` prototypes are fully exempt.
5. **Mandatory verification and delivery.** Finish every code playbook by integrating reviewed commits onto the task's working branch (never trunk; see [Task branch isolation](#task-branch-isolation)) and running [verify](../verify/SKILL.md). Require `PASS` or `PASS+NOTES` for requested delivery. On every delivery request, including short follow-ups, load [Ship](../ship/SKILL.md#run-the-preflight) before PR operations such as push, creation, promotion, retargeting, merge or branch deletion. Load [PR babysit](playbooks/pr-babysit.md) before monitoring CI or reviews.
6. **Autonomy, candor, and hard pause line.** Proceed on reversible technical choices and state why. Push back when a premise is wrong or scope does not earn its place. Pause only for:
   - Force-pushes to shared branches, deploys, unasked merges, or external messages.
   - Deletion of user data or production data.
   - Irreversible security, billing, privacy, or product decisions.
   - Interactive [product-design](../product-design/SKILL.md#when-to-run-and-status-values) alignment checkpoints or material divergences from an architecture already documented in the repository.

## Task branch isolation

Keep trunk (`main` or `master`) clean for every task that writes tracked files or dispatches worktree workers (including `doc/<slug>/product-design.md`, `doc/<slug>/plan.md`, worker branches, and code integration), unless the user explicitly asks to work on trunk or the task is read-only or throwaway `.tmp/` work:

- **Switch off trunk before the first write or worktree dispatch.** Check `git branch --show-current` and `git status` before creating or editing any tracked file **or** launching the first `isolation: "worktree"` worker (worktrees branch from `HEAD`, so staying on trunk propagates unrelated local commits into every worker's `base_sha` and `patch-id`). If on trunk, create and switch to a dedicated task branch (for example, `feat/<slug>`, `fix/<slug>`, or `docs/<slug>`) first.
- **Pick a clean base ref.** Compare local trunk against `origin/<trunk>` when a remote exists. If local trunk has unrelated unpublished commits, branch from `origin/<trunk>` (for example, `git switch -c <branch> origin/<trunk>`) instead of silently inheriting them (or ask when the task depends on those local commits), leave local `<trunk>` untouched at its original SHA, and state the chosen base ref. Never drag unrelated uncommitted files on trunk onto a new branch (see [agent-dispatch](../agent-dispatch/SKILL.md#snapshot-uncommitted-changes)).
- **Guard against shared-branch collisions and merged branches.** Before writing or dispatching on an existing non-trunk branch in a shared root checkout, check for sibling sessions (`t3_thread_list` or unexpected `HEAD` or index changes). If `origin` exists, fetch it and check whether `origin/<trunk>` contains the branch tip. For squash merges, compare the tip with the merged PR's head SHA. If merged, start a fresh task branch from `origin/<trunk>`. Leave active siblings' checkouts untouched.
  - Pin the expected `HEAD` before dispatch and again before integration. If another session advances `HEAD`, never run `git reset --hard`. Never review or verify a moving checkout with `isolation: "shared"`. Use `isolation: "worktree"` or `git archive <sha>` at the pinned commit.
  - Confirm `HEAD == verified_sha` before packaging or delivering final build artifacts.
- **Bind saved files to the branch with a commit.** In Git, untracked or uncommitted files belong to no branch and follow `git switch` back onto trunk. When saving draft docs to disk or moving already-written files off trunk onto a task branch, commit the scoped files on the task branch (for example, `docs(<slug>): draft product design`) before handing back or switching branches, and confirm `git status` is clean.

## Evidence, premises, and replies

- **Preserve running apps.** Before launch, identify the running build and any active session. Reuse the requested build or start an isolated instance when safe. A launch request alone does not authorize stopping an existing instance. If replacement is necessary, confirm permission first and verify the launched path.
- **Attack the premise.** After two failed fixes sharing one premise, write that premise in one sentence and test it directly before writing another fix.
- **Back every claim.** Cite direct evidence for each factual claim, or label it `measured`, `inferred`, or `guess`.
- **Own every check.** Never hand the human a check you can run yourself. Lead replies with what changes for the user.

## Playbooks and stages

Pick **one** playbook for the active task (mutually exclusive; read only that file). Load **stages** on demand as the active playbook reaches each gate.

### Playbooks (pick one)

| Playbook | When to load |
| --- | --- |
| [Feature](playbooks/feature.md) | New user or system capabilities. Start at the product decision. |
| [Bug fix](playbooks/bug-fix.md) | Defects, regressions, or broken runtime behavior needing a root-cause fix and regression test. |
| [Refactoring](playbooks/refactoring.md) | Structural code changes preserving external behavior and public contracts. |
| [Perf and forensics](playbooks/perf-forensics.md) | Latency, throughput, memory, or incident analysis backed by measurements and profiles. |
| [Prototype](playbooks/prototype.md) | Throwaway multi-variant experiments under `.tmp/` to settle an empirical fork by running code. |
| [Investigation](playbooks/investigation.md) | Read-only technical questions or root-cause discovery before committing to a code change. |
| [Multi-phase plan](playbooks/multi-phase-plan.md) | Plan-only breakdown for multi-PR or cross-module work. |
| [PR babysit](playbooks/pr-babysit.md) | Active PR checks, CI failure triage, and review comment fixes. |
| [Autopilot](playbooks/autopilot.md) | Autonomous multi-step execution across approved goals with explicit stop bounds. |
| [Handoff](playbooks/handoff.md) | Resume prior work from a known branch, PR, or thread, or pause at a clean checkpoint. |
| [Worktree cleanup](playbooks/worktree-cleanup.md) | Safe audit and pruning of stale git worktrees, temporary verification state, simulators, and caches. |

### Stages (load at the active gate)

| Stage | When to load |
| --- | --- |
| [Product design](../product-design/SKILL.md#when-to-run-and-status-values) | Evaluate before every feature. Follow the decision for new, changed or existing contracts. |
| [Architect](../architect/SKILL.md) | Technical design after `product-design`, before every `feature`, and for cross-boundary bug fixes or refactors. |
| [Arena](../arena/SKILL.md#when-to-run-and-exemptions) | Hard-triggered architectural competitions (read-only design or worktree implementation runs) gated before shape selection in `architect` or PR splitting in `multi-phase-plan`. |
| [Code hygiene](../code-hygiene/SKILL.md) | Language-agnostic code deslop, non-author comment and suppression cleanup, and structural elegance audit. |
| [Correct](../correct/SKILL.md) | Turn recurring agent mistakes into architectural, type, lint/CI, or test guards proven against real past mistakes. |
| [Verify](../verify/SKILL.md) | Independent single or parallel swarm verification after any code change, with or without a PR. |
| [Ship](../ship/SKILL.md) | PR creation, release checks, and bottom-up stack landing after a non-author `PASS` or `PASS+NOTES` verdict. |
| [Verify infra](../verify-infra/SKILL.md) | Create or maintain a repo-local `verify-<app>` skill and feature map for live checks. |
| [Verify formal](../verify-formal/SKILL.md) | Create or maintain a repo-local `verify-formal-<area>` skill for high-stakes invariants. |
| [Setup](../setup/SKILL.md) | Configure per-role provider, model, and reasoning-budget defaults (`~/.agents/pangu-models.md` or `.agents/pangu-models.md`) and optionally bootstrap verification skills. |
