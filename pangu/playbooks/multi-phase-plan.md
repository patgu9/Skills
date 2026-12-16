# Multi-phase plan

Write a plan-only document for cross-module or multi-PR work. Never write production code during this playbook.

Skip this playbook for obvious 1-to-2-file changes and route to [architect](../../architect/SKILL.md) instead.

## Gather required context

- Apply the [product decision](../../product-design/SKILL.md#when-to-run-and-status-values) before planning. Carry the calling run's session mode and bounds into the plan.
- Settle open empirical forks through [prototype](prototype.md) before freezing the plan. If `prototype` returns `inconclusive` or `no executable fork`, hold the plan and ask or rescope.
- In interactive mode, ask only about product or preference calls no experiment can settle. In unattended mode, follow [product-design](../../product-design/SKILL.md#2-clarify-before-guessing).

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

## Return the plan and route execution

Report the plan path, `arena` status, dependencies, PRs requiring human review and remaining gaps. Stop here on a plan-only request. Honor existing execution authority within its bounds.

- For authorized continuous multi-PR execution, including local-only work, enter [unattended autopilot](autopilot.md#frame-the-run). Pass the plan and existing decision log path.
- For step-by-step execution, follow the [unit transition](autopilot.md#advance-one-unit) in interactive mode for the approved unit only. Run its implementation playbook and [Verify](../../verify/SKILL.md). Apply [Ship](../../ship/SKILL.md#entry-and-merge-gates) only for authorized actions.
