# Feature Tech Design: $TITLE$

- Status: DRAFT
- Version: v1
- Approval: Pending
- Date: $YYYY-MM-DD$
- Stage: Plan
- Product Design: $[product-design.md](product-design.md) (v<n>), or None (zero product-rule change)$
- Architecture Ref: $[architecture.md](../../architecture/architecture.md) (v<n>), or None (minimal architecture boundary note below)$
- Architecture Delta: $None, or ADR-NNN links + updated INV-<n>$
- Verification Contract: [features.json](features.json)
- Supporting Records: $Relative links to tech-design-questions.md / tech-design-review.md, or Not started$

<!-- Target ≤ 200 lines. Cite F/AC/E by ID only; omit product prose, code restatements, and volatile counts. Remove placeholders and comments. -->

## Technical Approach and Scope Delta

$3–5 sentences: architecture fit, key technical choice, and untouched scope.$

- **Invariants Honored:** $Linked INV-<n> IDs and any new executable gate added.$
- **Explicit Technical Non-Goals:** $Refactors, migrations, or generalizations excluded.$

## Interface and Data Deltas

| Boundary / Entity | Exact Delta | Compatibility and Rollback |
| --- | --- | --- |
| `$interface, table, or event$` | $Added/changed fields, signatures, or state transition$ | $Backward-compatible / rollback command / feature flag$ |

## Vertical Slice Plan (`S<k>`)

| Slice | Traces To (`F/AC/E`) | File Boundary | Depends On | Parallel Worktree | Risk | TDD Mode | Rollback |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | `F1-AC1`, `F1-E1` | `$module/path$` | None | No | Medium | TDD | `git revert` |
| S2 | `F1-AC2`, `F1-E2` | `$module/path$` | S1 | Yes (disjoint from S3) | Low | TDD | `git revert` |

### Slice Execution Notes (Optional)

- **S1:** $Non-obvious sequencing, error boundaries, or narrow TDD exemption + alternative sensor; omit section if table suffices.$

## QA Harness and Testability Setup

- **Post-Integration `e2e-suite` Handoff:** $Bootstrap / Maintain / None — runs after S<k> integration and before change-review (never an S<k> build slice)$
- **Deterministic Sensors (Build & Lint):** `$lint, typecheck, structural check, and unit/integration commands$`
- **Live App Startup:** `$exact command to run live app/server/CLI$`
- **Fixture Seed and Reset:** `$exact commands to seed deterministic data and reset state$`
- **Global Non-Evidence Rules:** $Signals that never count as passing proof.$

## Risks and Open Decisions

$Material technical risks, rollback caveats, or unresolved `TBD (TQ<n>)` blockers; write None if zero remain.$
