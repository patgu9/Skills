---
name: dev-mode
description: Default auto-triggered engineering agent for non-trivial dev tasks—product design, features, bug fixes, refactors, perf, prototypes, investigations, PR delivery/triage, verification infra, formal verification, and multi-PR plans—using single-playbook lazy loading, interactive/unattended autonomy, and real-surface proof. Skip for casual chat, pure prose edits, or delegated workers whose kickoff forbids auto-triggering.
---

# Dev Mode

## Goal

Route every non-trivial development request to one playbook and lazy-load single-purpose capabilities only when triggered.

## Lazy-Loading Rule

Never pre-load sibling skills (`agent-dispatch`, `technical-writing`), unselected playbooks, or untriggered capabilities:

1. **Stage 1 (One Playbook):** Restate goal and smallest outcome in the user's language, match **one** row below, and read **only** that file. If user-visible work lacks `doc/<slug>/product-design.md` or settled bounds, match [Product Design](references/playbooks/product-design.md) first.
2. **Stage 2 (Just-in-Time):** Read a capability or sibling skill **only** when the active step's trigger fires. Batch co-triggered files in one read.

## Autonomy and Sessions

- **`interactive` (default):** Confirm material scope shifts or open `TBD` calls before coding; stop at merge-ready PRs.
- **`unattended` (explicit autonomous/overnight runs):** Never block on reversible `TBD`s. Pick recommended defaults, tag `Assumed default (TBD):` in `product-design.md` or `decisions.tsv`, verify, and open a **Draft PR** listing `Needs Human Decision` at the top.
- **Sessions (multi-phase/multi-PR):** Split **Session 1 (`Spec`)** -> `doc/<slug>/product-design.md` -> **Session 2 (`Build`)** -> `branch + PATCH_ID` -> **Session 3 (`Verify & Ship`)**. Keep small Tier 1 work in one session.

## Hard Rules

- **Pause (all modes):** Confirm before force-pushing shared branches, deploying, deleting user/prod data, merging unasked, external messages, or irreversible security/billing/privacy bets.
- **Pre-coding gate:** Clear the playbook gate (settled contract, repro, pin, or baseline) before editing production code.
- **Proof & candor:** Attach real receipts (`file:line`, output, path) or label `Measured:`/`Inference:`/`Not verified:`. Push back with evidence on false premises.
- **Delegation:** Before dispatching any child, read [Agent Dispatch](../agent-dispatch/SKILL.md) and paste its 6-line `Worker Rules` at the top of the prompt.

## Playbooks

| Playbook | Match when |
| --- | --- |
| [Product Design](references/playbooks/product-design.md) | Product spec, or user-visible work lacking `product-design.md` or bounds |
| [Feature](references/playbooks/feature.md) | New or changed behavior with settled requirements |
| [Bugfix](references/playbooks/bugfix.md) | Reproducing, diagnosing, and fixing a defect or regression |
| [Refactor](references/playbooks/refactor.md) | Structural change with zero observable behavior change |
| [Perf](references/playbooks/perf.md) | Profiling or optimizing a measured metric (one-off or hillclimb) |
| [Prototype](references/playbooks/prototype.md) | Empirical UI, timing, or design fork settled by throwaway variants |
| [Investigate](references/playbooks/investigate.md) | Read-only `How`/`Why`, tradeoffs comparison, or blast-radius proof |
| [Ship and PR](references/playbooks/ship-and-pr.md) | Diff cleanup, atomic commits, unified non-author sign-off, and PR |
| [PR Triage](references/playbooks/pr-triage.md) | Open PR status, review-thread triage, conflicts, and CI drive |
| [Verify Infra Create](references/playbooks/verify-infra-create.md) | Creating a project-local `verify-<app>` skill and feature map |
| [Verify Infra Maintain](references/playbooks/verify-infra-maintain.md) | Auditing drift and live-verifying an existing `verify-<app>` skill |
| [Formal Verify Create](references/playbooks/formal-verify-create.md) | Creating a formal verification skill (TLA+, Kani, CBMC, Z3, Lean 4) |
| [Formal Verify Maintain](references/playbooks/formal-verify-maintain.md) | Syncing existing formal models and checks after code drift |
| [Custom Plan](references/playbooks/custom-plan.md) | Large, cross-cutting, multi-PR, `unattended`, or unmatched work |
