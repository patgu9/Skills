# Verification Infrastructure — Maintain (Drift Audit)

**You own keeping an existing `verify-<app>` skill truthful against the live app.** Edit **only** the verification skill's own directory (`SKILL.md`, `features/`, owned harness scripts). Never edit product code during maintenance; report real app regressions separately.

Pick one outcome: `clean` (full coverage, no PR), `changed` (one PR of proven skill/map/harness fixes), or `blocked` (state exact blocker).

- **Load only when triggered:** [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 2 parallel source-audit wave), [Verify](../capabilities/verify.md) (Step 4 live pass), [Technical Writing](../../../technical-writing/SKILL.md) (Step 5 updated skill/PR prose), [Ship and PR](ship-and-pr.md) (Step 5 `changed` PR only).
- **Skip:** `product-design`, `arena`, `benchmark`, `interrogate`, `pr-triage`, and `decision-log`.

## Steps

1. **Locate skill and audit index hygiene:** Find the project-local `verify-*` skill (if absent, route to [Verify Infra Create](verify-infra-create.md); if multiple exist, ask which in `interactive` mode or audit all sequentially in `unattended` mode). Reconcile `features/README.md` against actual files under `features/`.
2. **Run bounded read-only source wave:** Dispatch bounded read-only source-audit workers per [Agent Dispatch](../../../agent-dispatch/SKILL.md) (batching adjacent `features/` files beyond the wave cap). Each worker explains current behavior from source, flags doc drift with `file:line`, and returns one live-verification recipe without editing files or driving the app.
3. **Reconcile drift and unmapped surfaces:** Merge overlapping recipes into minimal app states, spot-verify cited drift, and sweep recent repo churn for unmapped user-facing surfaces (require concrete source paths).
4. **Run the mandatory live pass on the main thread:** Drive every mapped feature following the skill's launch model even when source looks clean:
   - Run **Doctor** before the first drive, on every fresh session, and after any failed drive; reset wedged UI state instead of hoping.
   - Confirm captured evidence survives every Cleanup run.
   - Clean up residue after failed attempts before continuing.
   - Mark unreachable features `verified-unreachable` only with the exact missing prerequisite (auth, OS, external state) and attempted route; undocumented prerequisites count as drift.
5. **Triage and deliver:** Fix confirmed doc drift and harness gaps, re-driving every harness fix live before shipping. Log broken app behavior as a product regression outside this PR. For `changed`, open one PR through [Ship and PR](ship-and-pr.md); for `clean` or `blocked`, open no PR and report coverage honestly.

## Reply Format

Report: outcome (`clean`/`changed`/`blocked`), features covered vs. `verified-unreachable`, live receipts and surviving evidence paths, product regressions found, and PR URL (if `changed`).
