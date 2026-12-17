# Prototype

Run throwaway experiments under `.tmp/` to settle an empirical fork before writing production code. Keep this playbook separate from [product-design](../../product-design/SKILL.md).

`.tmp/` prototype code is the sole full exemption from [tdd](../../tdd/SKILL.md) and must never enter tracked production paths.

## Define the decision

Name the empirical fork (layout, interaction feel, timing, or behavior), the caller (`product-design`, `multi-phase-plan`, `feature`, or standalone), and the session mode (`interactive` or `unattended`). If no executable fork exists, return `no executable fork` using the caller-exit table below.

## Gather references when visual direction is open

Skip this step if direction is set or the fork is purely behavioral. Otherwise search prior art and summarize a short moodboard. Let the user pick directions in `interactive` mode, or pick the 2 or 3 strongest directions in `unattended` mode (logging the choice in `decisions.tsv` when active).

## Build isolated variants

Forbid edits to tracked files. Build 2 or 3 competing variants in disjoint `.tmp/` directories using the lightest stack possible (include one variation the user did not request when space allows):

1. Dispatch parallel workers via `delegate_task` (`role: "implementation"` or `"design"`, `isolation: "shared"`) under [agent-dispatch](../../agent-dispatch/SKILL.md). Assign disjoint `.tmp/<variant>` paths, forbid tracked edits, and state the `.tmp/` throwaway TDD exemption override per [the worker rules](../worker.md).
2. Put variants behind one labeled switcher or runnable comparison script.
3. Skip production frameworks, tests, and reusable abstractions.

## Observe real outputs

Observe every variant on the real channel and collect raw evidence:

- Parallel preparation is safe in disjoint paths. Reserve the machine for timed comparisons under [Batch coordination](../../agent-dispatch/SKILL.md#batch-coordination). Use the [benchmark checklist](../../benchmark-checklist/SKILL.md) and record intentional load separately from unrelated builds or tests.
- For complex UI, run the [first-use and recovery tasks](../../product-design/SKILL.md#2-clarify-before-guessing) from the same starting state. Record where users look, what they change and what takes effect now and after restart. Layout checks alone cannot settle the flow.
- For runtime choices, compare [delivery burden](../../product-design/SKILL.md#3-compare-three-approaches-and-confirm-direction), output quality, download and installed size, and latency at the target concurrency on the same inputs and hardware. Record versions, configuration, inputs, commands and raw results so others can repeat the run. Test the exact proposed build, including any hybrid. Component timings cannot prove the combined result.
- Use T3 `preview_*` tools for screenshots when browser work is requested.
- Use `html_preview` then `html_render` for visual layout comparisons.
- Record raw timings and logs for runtime or script checks.

## Report and route by caller

Route only the phase under test. Follow [phase readiness and promotion](../../product-design/SKILL.md#save-gate-and-hand-off) for mixed contracts. A settled experiment supplies evidence, never approval to implement.

Present each variant's `.tmp/` path, evidence and tradeoffs. Report `settled` with a recommendation only when the evidence resolves the decision. Otherwise report `inconclusive` with the missing proof or `no executable fork`. Never copy throwaway code into production.

| Caller | When `settled` | When `inconclusive` or `no executable fork` |
| --- | --- | --- |
| `product-design` or any caller testing a `Draft` phase or contract | Return evidence and direction to [product-design](../../product-design/SKILL.md#update-an-existing-contract) for a decision. | Keep the affected scope `Draft` and stop or rescope (never loop back here). |
| `multi-phase-plan` | Return evidence and direction to [multi-phase-plan](multi-phase-plan.md) to write `doc/<slug>/plan.md` without coding. | Return outcome to [multi-phase-plan](multi-phase-plan.md) to hold and rescope without freezing an unsettled fork. |
| Standalone prototype | Present comparison and stop for user direction. | Report finding and stop. |
| Implementation caller (`feature` or `pangu` with settled bounds) | Hand chosen direction to [architect](../../architect/SKILL.md) and [feature](feature.md) for TDD implementation. | Report blocker or route to [architect](../../architect/SKILL.md) if no fork blocks design. |
