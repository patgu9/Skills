# Multi-phase plan

Write a plan-only document for cross-module or multi-PR work. Never write production code during this playbook.

Skip this playbook for obvious 1-to-2-file changes and route to [architect](../../architect/SKILL.md) instead.

## Gather required context

- Apply the [product decision](../../product-design/SKILL.md#when-to-run-and-status-values) before planning. Apply the [feature design check](../../agent-dispatch/SKILL.md#feature-design-check) to each feature unit before edits.
- Settle open empirical forks through [prototype](prototype.md) before freezing the plan. If `prototype` returns `inconclusive` or `no executable fork`, hold the plan and ask or rescope.
- Ask the user only about product or preference calls no experiment can settle.

## Settle top-level architecture

Before splitting work into PRs or freezing `doc/<slug>/plan.md`, evaluate the cross-PR top-level architecture against [arena](../../arena/SKILL.md#when-to-run-and-exemptions):

- If any hard trigger applies and no valid exemption holds, run a **Read-only design run** of [arena](../../arena/SKILL.md) to settle the top-level module decomposition, shared contracts, and ownership boundaries *before* assigning PR slices.
- Otherwise explicitly record `arena: EXEMPT (<exact matched skip rule>)`.
- Once the top-level architecture is settled via `arena`, downstream per-PR [architect](../../architect/SKILL.md) runs refine local types and test seams under that settled shape and are exempt from re-running `arena` unless a PR reopens the top-level architecture or introduces a new hard-trigger boundary.

## Write `doc/<slug>/plan.md`

Follow [Task branch isolation](../SKILL.md#task-branch-isolation) before writing `doc/<slug>/plan.md` (commit the plan on the task branch so trunk stays clean). Keep each PR to one verifiable change with its own evidence.

Include in the top summary:

- Goal.
- Top-level architecture decision and `arena` gate status (`arena: RAN (<chosen base & synthesis summary>)` or `arena: EXEMPT (<exact matched skip rule>)`).
- PR IDs in merge order.
- Dependency graph (PRs branching independently off trunk versus stacked PRs).

Add one section per PR with checkboxes for:

- Dependencies and exact files modified.
- Core architecture shape and observable result (noting each PR still completes [architect](../../architect/SKILL.md) before coding, inheriting any settled top-level `arena` decision unless reopening it).
- Mandatory TDD tests under [tdd](../../tdd/SKILL.md).
- Live verification scenario on the real channel with an explicit pass predicate.
- When performance matters: metric, probe, trunk baseline measured first, and failing threshold.

Require every applicable TDD, live verification, and performance box to pass before a PR counts as verified. Mark every user-interaction PR for human review before merge.

## Return the plan and stop

Reply with the plan file path, `arena` gate status, dependency summary, PRs marked for human review, and what stays unproven. Stop without executing until the user explicitly approves.

After approval, choose one route:

- For authorized multi-PR autonomous runs, route to [autopilot](autopilot.md) with explicit publication authority.
- For step-by-step execution, run each PR in order through [architect](../../architect/SKILL.md), its implementation playbook, [verify](../../verify/SKILL.md), and [ship](../../ship/SKILL.md) when publication or delivery is requested.
