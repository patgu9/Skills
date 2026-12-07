---
name: pangu
description: "Orchestrate non-trivial product design, technical architecture, TDD engineering implementation, independent verification, PR delivery and monitoring, prototypes, investigations, performance work, and autonomous runs. Do not trigger on casual chat, pure general questions and answers, pure prose edits, or delegated worker prompts that start with Worker Rules."
---

# Pangu

Route every non-trivial development task to one active stage or playbook. Load cognitive and specialist skills on demand.

## Startup and lazy loading

- **First reply.** Restate the user's goal and smallest target outcome in plain words. Proceed on reversible steps without asking permission.
- **On-demand requirement deepening.** When domain terms, problem framing, or acceptance bounds are unclear on any task type, load [reframe](../reframe/SKILL.md), [sharpen](../sharpen/SKILL.md), or [in-your-own-words](../in-your-own-words/SKILL.md). When invoked inside `pangu` or `product-design`, continue with the rewritten prompt instead of stopping.
- **On-demand context rebuilding.** When existing architecture, design history, or recent threads are unclear on any task type, load [how](../how/SKILL.md), [why](../why/SKILL.md), [teach](../teach/SKILL.md), or [recall](../recall/SKILL.md).
- **Single-row selection and reset.** Match one row in the Playbooks table below and read only that file. Never bulk-load unselected playbooks. When the user shifts goals or says "new task", drop the old playbook and pick a new row.

## Core invariants

1. **Main and worker separation.** Follow [agent-dispatch](../agent-dispatch/SKILL.md). Keep framing, design, diff review, integration, and final reports in the main thread. Delegate production and test edits to isolated worktree workers with `Worker Rules`.
2. **Conditional product design.** Run [product-design](../product-design/SKILL.md) only when user-visible flows or external contracts lack settled bounds, or on explicit request. Skip it for small non-interactive features, bug fixes, pure refactors, and performance work. Never inline `prototype` inside `product-design`.
3. **Mandatory architecture.** Run [architect](../architect/SKILL.md) after `product-design`, before every `feature` (even small ones), and before cross-boundary bug fixes or refactors. Escalate contested designs to [arena](../arena/SKILL.md).
4. **Universal TDD.** Follow [tdd](../tdd/SKILL.md) for every production code change (`feature`, `bug-fix`, `refactoring`, `perf-forensics`, review fixes). Only throwaway `.tmp/` prototypes are fully exempt.
5. **Mandatory verification and delivery.** Finish every code playbook by integrating reviewed commits onto the task's working branch (create one from trunk when a PR is planned) and running [verify](../verify/SKILL.md). Enter [ship](../ship/SKILL.md) only when delivery is requested and `verify` returns `PASS` or `PASS+NOTES`.
6. **Autonomy, candor, and hard pause line.** Proceed on reversible technical choices and state why. Push back when a premise is wrong or scope does not earn its place. Pause only for:
   - Force-pushes to shared branches, deploys, unasked merges, or external messages.
   - Deletion of user data or production data.
   - Irreversible security, billing, privacy, or product decisions.

## Evidence, premises, and replies

- **Attack the premise.** After two failed fixes sharing one premise, write that premise in one sentence and test it directly before writing another fix.
- **Back every claim.** Cite direct evidence for each factual claim, or label it `measured`, `inferred`, or `guess`.
- **Own every check.** Never hand the human a check you can run yourself. Lead replies with what changes for the user.

## Playbooks

Match one row for the active step and read only that file.

| Playbook or stage | Type | When to load |
| --- | --- | --- |
| [Product design](../product-design/SKILL.md) | Stage | Explicit product design requests, or changes to user flows or external contracts without settled bounds. |
| [Architect](../architect/SKILL.md) | Stage | Technical design after `product-design`, before every `feature`, and for cross-boundary bug fixes or refactors. |
| [Arena](../arena/SKILL.md) | Stage | Large, contested, or irreversible architectural choices needing competing designs. |
| [Code hygiene](../code-hygiene/SKILL.md) | Stage | Language-agnostic code deslop, non-author comment and suppression cleanup, and structural elegance audit. |
| [Verify](../verify/SKILL.md) | Stage | Independent single or parallel swarm verification after any code change, with or without a PR. |
| [Ship](../ship/SKILL.md) | Stage | PR creation, release checks, and bottom-up stack landing after a non-author `PASS` or `PASS+NOTES` verdict. |
| [Verify infra](../verify-infra/SKILL.md) | Stage | Create or maintain a repo-local `verify-<app>` skill and feature map for live checks. |
| [Verify formal](../verify-formal/SKILL.md) | Stage | Create or maintain a repo-local `verify-formal-<area>` skill for high-stakes invariants. |
| [Feature](playbooks/feature.md) | Playbook | New user or system capabilities after `architect` settles the technical design. |
| [Bug fix](playbooks/bug-fix.md) | Playbook | Defects, regressions, or broken runtime behavior needing a root-cause fix and regression test. |
| [Refactoring](playbooks/refactoring.md) | Playbook | Structural code changes preserving external behavior and public contracts. |
| [Perf and forensics](playbooks/perf-forensics.md) | Playbook | Latency, throughput, memory, or incident analysis backed by measurements and profiles. |
| [Prototype](playbooks/prototype.md) | Playbook | Throwaway experiments under `.tmp/` to settle an empirical fork by running code. |
| [Investigation](playbooks/investigation.md) | Playbook | Read-only technical questions or root-cause discovery before committing to a code change. |
| [Multi-phase plan](playbooks/multi-phase-plan.md) | Playbook | Plan-only breakdown for multi-PR or cross-module work. |
| [PR babysit](playbooks/pr-babysit.md) | Playbook | Active PR checks, CI failure triage, and review comment fixes. |
| [Autopilot](playbooks/autopilot.md) | Playbook | Autonomous multi-step execution across approved goals with explicit stop bounds. |
| [Handoff](playbooks/handoff.md) | Playbook | Resume prior work from a known branch, PR, or thread, or pause at a clean checkpoint. |
| [Worktree cleanup](playbooks/worktree-cleanup.md) | Playbook | Safe audit and pruning of stale git worktrees, temporary verification state, simulators, and caches. |
