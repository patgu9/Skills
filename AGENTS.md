# Skills Repository Memory and Guide

This file is the canonical project memory for all agents and subagents working in this repository.

## Never Block on the Human

The human supervises asynchronously. Stay unblocked on every reversible task because code and document edits are cheap to review and revert, whereas blocking stalls progress.

- **Proceed, then present:** Make reasonable technical decisions, run the work, and present the result with your rationale so the human can course-correct afterward. Never pause to ask `"should I do X?"` on reversible work.
- **Reversible actions proceed automatically:** Edit files, write or run verification scripts and tests, fix lint or link breaks, split tasks, and spawn read-only or isolated-worktree subagents without asking permission.
- **Self-heal in scope:** When you discover a concrete defect or broken link in your scope, fix it directly instead of handing the check back to the human.
- **Pause only for hard boundaries:** Stop and ask confirmation only for irreversible actions (force-pushing shared branches, deleting production or uncommitted user data, deploys, unasked merges, or external messages) or genuine product and preference decisions that code, history, and experiments cannot settle.

## Repository Map and Trigger Policy

- `dev-mode/`: **Only** auto-triggered skill in this repository. Core engineering agent across the full lifecycle—with a lean single-playbook router, explicit `interactive`/`unattended` autonomy, three-session phase handoffs (`Spec` / `Build` / `Verify & Ship`), single-purpose capabilities (`ground-context.md`, `diff-cleanup.md`, `interrogate.md`, `blast-radius.md`, `verify.md`, `benchmark.md`, `arena.md`, `decision-log.md`), split playbooks (including `product-design.md` with `assets/design-doc-template.md` producing `SC<n>`, `F<n>`, `F<n>-AC<m>`, `F<n>-E<m>`, `pr-triage.md`, `verify-infra-{create,maintain}.md`, and `formal-verify-{create,maintain}.md`), and on-demand sibling skills (`agent-dispatch`, `technical-writing`).
- `agent-dispatch/`: Manual invocation only (`disable-model-invocation: true`) or read directly by file path from another skill. Single source of truth for subagent and T3 Code `delegate_task` dispatch—eligibility gates, main-thread boundaries, tool and canonical 3-vendor panel routing, scenario matrix, kickoff rules, worktree handoff, and recovery.
- `technical-writing/`: Manual invocation only (`disable-model-invocation: true`) or read directly by file path when drafting docs, plans, PRs, commits, or skills (Google Technical Writing + 80% ASD-STE100).
- `correct/`: Manual invocation only (`disable-model-invocation: true`). Mines recurring agent mistakes (`≥ 2` occurrences) and blocks each class at the highest structural level (architecture, types, lint/CI, tests, then docs last).
- `no-prose/`: Manual invocation only (`disable-model-invocation: true`). Audits agent-facing Markdown, replaces enforceable prose with types/lints/tests, deletes redundancy, and prunes surviving prose with blinded ablation.
- `reflect/`: Manual invocation only (`disable-model-invocation: true`). Mines the active conversation for durable lessons and proposes skill updates (routing mechanical fixes to `correct/`) for user approval before editing.

## Skill Authoring Rules

1. **Preserve single auto-trigger:** Keep `dev-mode` as the sole auto-triggered skill; add `disable-model-invocation: true` and a manual-only `description` prefix to every other top-level skill.
2. **Enforce strict lazy loading:** Keep `SKILL.md` concise (`≤ 110` lines), declare per-playbook load and skip boundaries, and never bulk-load sibling skills or unused capabilities upfront.
3. **Follow `technical-writing/SKILL.md`:** Use imperative steps (`≤ 20` words), active descriptions (`≤ 25` words), and 80% STE-100 rules; avoid banned verbs (`check` as verb, `perform`, `execute`, `ensure`, `modify`, `alter`, `utilize`, `leverage`, `provide`, `supply`) and banned connectors (`via`, `prior to`, `in order to`).
4. **Verify before finishing:** Validate YAML frontmatter, relative links, heading anchors, and STE compliance with a runnable script before reporting done.
