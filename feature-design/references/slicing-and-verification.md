# Slicing, Risk, and Verification Planning

Apply these rules with the [tech design contract](tech-design-contract.md) before finalizing `tech-design.md` and `features.json`.

## Architecture Delta and Product Conflict Gates

Run both gates before slicing:

- **Architecture Delta gate:** Compare required changes against `<docs_root>/architecture/architecture.md`. If existing boundaries hold, record `Architecture Delta: None`.
- **Architecture stop gate:** If any boundary, dependency direction, data ownership, or `INV-<n>` changes, stop and run `architecture-design` first. Land an architecture decision record (`ADR-NNN`) and updated `architecture.md` before slicing.
- **Phase split gate:** If scope is too coupled for single-pass delivery, propose a phase split through `architecture-design` and `product-design`.
- **Product conflict gate:** If any `F<n>-AC<m>` or `F<n>-E<m>` is infeasible, ambiguous, or lacks edge policy, block and route to `product-design`.

## Vertical Slices (`S<k>`) and Parallel Safety

- Settle shared interfaces, schema deltas, and state transitions before splitting slices.
- Define each `S<k>` in [tech-design-template.md](../assets/tech-design-template.md) with `F/AC/E` IDs, file boundary, prerequisites, `Parallel worktree` flag, risk tier, test-driven mode, and rollback.
- Only when a slice shares zero unmerged schema, contract, or file write boundaries with concurrent slices, mark `Parallel worktree: Yes`. Otherwise mark `No (serial after S<j>)`.
- Scope parallel slices to disjoint code and test files. The coordinator owns shared `progress.md` and `features.json` updates.
- Always run task-wide `change-review` and `qa-verify` after all slices integrate. If a task is too large for single-pass delivery, split it into ordered phases through `architecture-design` and `product-design` instead of partial mid-task checkpoints.
- Default to test-driven development (`Red → Green → Refactor`). Only for pure visual styling, static docs, or declarative config, allow `Exempt`. For every `Exempt` slice, name the exact alternative sensor.

## Risk Classification Matrix

Rate each slice and `features.json` case from actual change content. If a slice touches any High-Risk path, rate it `High` or split that path into a separate slice:

| Risk Tier | Criteria | Planning Impact |
| --- | --- | --- |
| **Low** | Pure docs, isolated pure utilities, low-coupling test helpers, or reversible non-core UI polish touching zero high-blast-radius paths | Eligible for Track 1-Lite combined approval when every slice rates `Low` |
| **Medium** | Standard business logic, state transitions, internal endpoints, or cross-module wiring outside high-blast-radius paths | Escalates to Track 2 full planning and live verification |
| **High** | Migrations or persistent schemas, auth/secrets/permissions, core state machines, public wire contracts, CI/release scripts, large deletions, or any path in `architecture.md` **High-Blast-Radius Paths** | Escalates to Track 2 with an explicit rollback path and mandatory rollback verification |

## Shift-Left Testability and `features.json`

- **100% ID coverage:** Map every `F<n>-AC<m>` and `F<n>-E<m>` (or every defect-repro and technical invariant under `product_design: "none"`) to at least one `C<k>`.
- **Verification type and proof ownership:** Choose the narrowest truthful `verification_type` for each `C<k>` using the table below:

| Type | Eligible Behavior | Primary Proof & QA Sign-Off |
| --- | --- | --- |
| `static` | Pure docs, declarative config, or non-runtime assets with zero runtime code changes | Deterministic schema, lint, or build sensor audited by `change-review` (eligible for `qa_status: "skipped"` when every case is `static` and `git diff` proves zero runtime changes) |
| `unit` | Pure, self-contained logic (parsers, formatters, pure rules) with zero mocked external boundaries | Real unmocked unit test audited by `change-review` Gate 3/4 and re-run (or exercised through its live caller) by `qa-verify` at baseline |
| `integration` | Real service, database, filesystem, or CLI boundary interactions | Real local boundary run with persistent side-effect readback run by `qa-verify` at baseline |
| `e2e` | End-to-end user-facing journeys on the built application | Live built app driven through public UI, CLI, or HTTP surface by `qa-verify` after `e2e-suite` prep |
| `manual` | Visual judgment, external devices, or third-party flows local QA cannot automate | Explicit human observation against stated pass criteria on the baseline commit (`awaiting_manual` until confirmed) |

- **Mandatory `non_evidence`:** List at least one weak signal per `C<k>` that never counts as proof (for example, `"typecheck or build passing alone"` or `"unit test mocking persistence"`). Never assign `verification_type: "unit"` to behavior whose `non_evidence` disqualifies unit tests.
- **Verification harness and E2E handoff:** Reuse any existing `e2e-suite` verification skill or harness first. Never schedule `e2e-suite` asset creation as an `S<k>` build slice. Schedule required production-code testability hooks (readiness signals, seed flags, or selectors) as a normal `S<k>` slice, and declare the `e2e-suite` bootstrap or maintenance pass as a post-integration handoff under `## QA Harness and Testability Setup`. Include build, lint, live app startup, fixture seed, and state reset commands.
- **Executable `INV-<n>` gates:** For any new mechanically enforceable `INV-<n>` gate, assign a dedicated slice task instead of adding prose to `AGENTS.md`.
