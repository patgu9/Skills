---
name: architect
description: "Settle core data structures, types, function signatures, testable boundaries, and module layout before you write code. Stay involved during implementation and redesign when workarounds repeat. Run this mandatory gate after product-design, before every feature, and for cross-boundary bug fixes or refactors. Use /architect or route here from pangu."
disable-model-invocation: true
---

# Architect

Settle data structures, types, signatures, testable boundaries, and module layout before workers edit code. The main thread owns every architecture decision, prerequisite review, and design-fit check.

## When this gate applies

- After [the product-design skill](../product-design/SKILL.md) (or per PR after [multi-phase-plan](../pangu/playbooks/multi-phase-plan.md) for multi-PR scope), before implementation starts.
- Before every [feature](../pangu/playbooks/feature.md), including directed engineering features that skip `product-design`.
- Before any `bug-fix`, `refactoring`, or `perf-forensics` change that crosses a module boundary.
- Whenever a change alters shared state or needs a testable seam for [the tdd skill](../tdd/SKILL.md).

## Rebuild unclear context first

- Run [the how skill](../how/SKILL.md) when current module behavior is unclear.
- Run [the why skill](../why/SKILL.md) to verify past design rationale.
- Run [the recall skill](../recall/SKILL.md) when prior project decisions are missing from context.

## Design types and boundaries

Delegate broad read-only tracing under [the agent-dispatch skill](../agent-dispatch/SKILL.md). Short, zero-mutation throwaway API/SDK/hardware probes (1–2 lightweight inline `swift -`, `python -c`, or `/tmp` checks that never touch tracked files or git state) are allowed here to verify platform or wire constraints before locking signatures, without invoking the full multi-variant [prototype](../pangu/playbooks/prototype.md) playbook. Once exploration expands into multi-sample quality evaluation, prompt tuning, or multi-variant A/B testing, route through [prototype](../pangu/playbooks/prototype.md) (or send a concise status reply naming the experiment bounds) rather than running a long silent probe chain before the first user reply. Complete these steps in the main thread:

1. Trace every affected module, caller, external boundary, and dominant access pattern, and run a fast read-only environment check before locking signatures or dispatching workers (verify required local hardware/drivers/permissions, lint toolchains, and filesystem traits such as iCloud/FileProvider extended attributes that affect packaging or codesigning). When `doc/<slug>/product-design.md` exists, read its `- Status:`, `SC<n>`, `F<n>-AC<m>`, `F<n>-E<m>`, and **Assumptions and limits** first. Require a committed contract at `HEAD` with an accepted status and zero blocking functional `TBD` per [the product-design skill](../product-design/SKILL.md). Treat legacy `SC<n>` rows without a `Check window` column as `Pre-ship` until classified.
2. Define core domain types and data structures before logic. Use state machines, discriminated unions, lookup tables, typed models, reducers, or indexes where access patterns require them.
3. Isolate pure domain logic from input and output adapters so [tdd](../tdd/SKILL.md) tests avoid brittle mocks.
4. For shared libraries or reusable modules, sketch real call sites before fixing public signatures. Keep transport and framework types out of public signatures.
5. **Evaluate the `arena` gate before picking a shape.** Check [arena's trigger criteria and exemptions](../arena/SKILL.md#when-to-run-and-exemptions) *before* committing to a winning architecture in the main thread:
   - If any hard trigger applies and no valid exemption holds, stop before picking a winner and run a **Read-only design run** of [the arena skill](../arena/SKILL.md) (passing your Step 1–4 grounding files, constraints, and the rules below as the Phase 1 brief). Adopt its synthesized base and grafts as the settled shape.
   - Otherwise explicitly record `arena: EXEMPT (<exact matched skip rule>)`, sketch two distinct candidate shapes with concrete types, signatures, and module boundaries, check both against the rules below, and pick the shape with one owner per state value, one path per operation, and the fewest details exposed to callers.

## Type, boundary, and concurrency checks

Check every candidate shape against these rules:

- Encode invariants in types rather than conditionals, and share core types across modules.
- Keep boring local code plain. Reject any abstraction that adds indirection without removing branches or invalid states.
- Wrap distinct domain concepts that share a base type, and validate once at creation.
- Handle every union variant exhaustively.
- Derive code types from authoritative schemas rather than hand-writing parallel copies.
- Parse and narrow untrusted external data once at the boundary adapter.
- Trust internal domain types without redundant re-validation or nil checks.
- Keep domain logic pure and adapters thin.
- Isolate any state that concurrent actors can modify.

## Present the settled architecture

End the upfront gate **before dispatching the first implementation worker** (never deferring the `arena` gate decision, candidate comparison, test seam, or file scope to the final closeout, and never collapsing it into a brief summary alongside dispatch) with a short handoff containing:

- `arena` gate decision: `arena: RAN (<chosen base & synthesis summary>)` or `arena: EXEMPT (<exact matched skip rule from arena/SKILL.md>)`.
- Settled data structures, concrete types, and function signatures.
- Comparison of candidate shapes and why you picked the final shape (citing the `arena` synthesis note and rejected candidates when `arena: RAN`, or comparing both main-thread candidate shapes when `arena: EXEMPT`). Whenever the chosen design diverges from an architecture already documented in repo `README`s or ADRs (for example, replacing a planned FFI binding with a helper subprocess), include the documented baseline as one of the candidates, explain the tradeoff, and include the doc update in file scope.
- Chosen module boundary and test seam for [the tdd skill](../tdd/SKILL.md).
- Every file in scope.
- Active `Assumed default (TBD):` entries from `doc/<slug>/product-design.md` and `decisions.tsv` (when active) to carry through `tdd`, `verify`, and [ship](../ship/SKILL.md), or `None`.
- When `product-design` was skipped on a feature with user-facing surface (CLI flags, env vars, JSON keys, or default/fallback policies): list that settled surface inline, explicitly tag unconfirmed choices—such as default-pipeline or behavior switches, CLI/env naming, blank-input/fallback rules, timeout thresholds, or debug-log redaction policies—as `Assumed default (TBD): <value>, <reason>` (do not report `None` when unconfirmed defaults were chosen), and name **1 to 3 falsifiable Pre-ship outcome checks** proving the user's core goal on the real channel (not merely initialization smoke tests) for [verify](../verify/SKILL.md) Step 3.

## Sequence foundations and hand off

For a behavior-preserving refactor, hand off the **design-only** decision first so [the refactoring playbook](../pangu/playbooks/refactoring.md) commits its behavior pin on the unchanged tree before any code edit runs.

For features and non-refactor changes:

1. **Prerequisite scaffolding.** When **multiple parallel workers** will share new types, stubs, or helpers—or span a cross-language/cross-process boundary (such as IPC, JSON wire lines, or FFI) or a new native app shell—lock the shared wire schema, identifier-matching semantics, error codes, packaging/signing manifest, and OS-shell baseline (standard edit/app menus, permission and data-egress copy) in the handoff, and delegate `architect`-scoped dead-code removal, shared types, interface/schema contracts or test fixtures, compile-only starter stubs, test helpers, and CI checks to a prerequisite `implementation` or `test` worktree worker under [the agent-dispatch skill](../agent-dispatch/SKILL.md). Include zero behavior logic, avoid lint-banned placeholders (such as `todo!()` under `-D warnings`), and state the scaffolding override per [the worker rules](../pangu/worker.md) so existing suites stay green. Review and integrate those single-purpose commits to `HEAD` before parallel workers start.
2. **Single-owner sequential slices.** When one `implementation` worker owns a sequential slice, skip the separate prerequisite worker round-trip and let that worker commit compile-only zero-logic scaffolding as its first commit (`scaffold -> red -> green`) inside its worktree when needed for strongly-typed compilation.
3. Hand off signatures, test seam, file scope, and Pre-ship outcome checks (when `product-design` was skipped) to the calling playbook (`feature`, `bug-fix`, `refactoring`, or `perf-forensics`). Require [tdd](../tdd/SKILL.md) and [verify](../verify/SKILL.md) before [ship](../ship/SKILL.md).

## Stay involved during implementation

Pause and redesign types or boundaries instead of patching symptoms when any of these signs appears:

- A feature adds another branch to an existing conditional chain.
- A second boolean flag must stay synchronized with a first flag.
- Implementation requires repeated workarounds across a module boundary.

When architecture or implementation exposes a contradiction, infeasible bound, or missing external contract case in `doc/<slug>/product-design.md`, do not invent behavior. Route back to [the product-design skill](../product-design/SKILL.md) to update and commit the contract first, then update types and Red tests under [the tdd skill](../tdd/SKILL.md).
