# Prototype Playbook

**You own the empirical decision, not shippable code.** Build throwaway variants cheaply to settle a fork; production code belongs to [Feature](feature.md). Skip tests, abstractions, and production frameworks.

- **Load only when triggered:** [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 3, only if fanning out parallel variants).
- **Skip:** `product-design`, `verify`, `benchmark`, `diff-cleanup`, `interrogate`, `ship-and-pr`, `decision-log`, and `technical-writing`.

## Steps

1. **Scope the single decision:** Name the exact fork (layout, interaction feel, latency/timing, library capability, or algorithm behavior). If no real fork exists, route directly to [Feature](feature.md).
2. **Propose variants:** Include at least one strong variant the user did not explicitly name. Summarize `2–3` prior-art directions briefly only when the design space is wide open.
3. **Build in an isolated scratch directory:**
   - Keep all files outside tracked production code (`.tmp/proto-<slug>/` or system temp). When fanning out parallel variants per [Agent Dispatch](../../../agent-dispatch/SKILL.md), isolate each worker in `.tmp/proto-<slug>/v1/`, `v2/`, `v3/` and forbid tracked edits.
   - Use the lightest runnable stack (plain HTML/CSS/JS for UI; smallest standalone script exercising the real dependency for behavioral or timing forks).
4. **Add one side-by-side switcher:** Put `2–3` variants behind one toggle (buttons, hotkey, or CLI flag) with clear labels so differences show immediately.
5. **Observe on the real surface:** Run every variant on the same inputs or interactions and capture screenshots, logs, outputs, or timings.
6. **Recommend and hand off:** Present variants, observed evidence, concrete tradeoffs, clear recommendation, and confirm the code is throwaway. Transition the winning direction to [Product Design](product-design.md) or [Feature](feature.md) (automatically in `unattended` mode).

## Reply Format

Report: decision scoped, variants built, observed receipts (screenshots, logs, or timings), tradeoffs table, recommendation, scratch path, and throwaway confirmation.
