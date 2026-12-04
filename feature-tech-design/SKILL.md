---
name: feature-tech-design
description: 'Use to write an incremental technical plan (`tech-design.md`) and `features.json` from an approved (or Track 1-Lite `IN_REVIEW`) product design, a zero-product-change high-risk fix or technical change (`product_design: "none"`), or a mid-build `v<n+1>` cascade. Skip for product discovery (`product-design`), system architecture (`architecture-design`), standalone low-risk bug fixes (`bugfix`), or code implementation (`implement-slice`).'
---

# Feature Tech Design

## Goal

Turn approved active `product-design.md` and living `architecture.md` into a delta-only plan (`tech-design.md`) and verification contract (`features.json`) under `<docs_root>/active/<release-or-task-slug>/`.

## Core Constraints & Decision Gates

1. **Follow conventions and prerequisites ([Tech design contract](references/tech-design-contract.md#workflow-interface-and-configuration)):**
   - Read `## Workflow Conventions` in `<project-root>/AGENTS.md` for `docs_root` and `engineering_docs_lang`. Write prose in the resolved language using [Technical Writing](../technical-writing/SKILL.md). Keep metadata keys, states, and IDs in ASCII.
   - Require `Status: APPROVED` on active `product-design.md` for Track 2 (or `Status: IN_REVIEW` in `Low`-risk Track 1-Lite; or `Product Design: None` for zero-product-change high-risk defects or technical changes). Read `architecture.md` (if present), existing `e2e-suite` harnesses, and relevant code first; skip `archive/` and `planned/` unless tracing a declared baseline.
2. **Run architecture and product gates first ([Slicing and verification](references/slicing-and-verification.md#architecture-delta-and-product-conflict-gates)):**
   - If the feature changes dependency direction, data ownership, shared contracts, or `INV-<n>`, run `architecture-design` first. If scope spans too many coupled subsystems, propose a phase split through `architecture-design` and `product-design`.
   - Never override `F<n>-AC<m>` silently. If a requirement conflicts or lacks policy, block and route to `product-design`.
3. **Keep `tech-design.md` thin and delta-only ([Tech design contract](references/tech-design-contract.md#anti-rot-and-content-boundaries)):**
   - Follow [tech-design-template.md](assets/tech-design-template.md) and keep `tech-design.md` at **≤ 200 lines**. Cite `F<n>`, `F<n>-AC<m>`, and `F<n>-E<m>` by ID only. Omit product prose, code restatements, and volatile counts.
   - Create `tech-design-questions.md` on the first `TQ<n>` or `Baseline History` entry. Create `tech-design-review.md` when review begins. Ask 1–3 focused questions before locking high-cost tradeoffs.
4. **Compile slices (`S<k>`), verification harness, and `features.json` ([Slicing and verification](references/slicing-and-verification.md)):**
   - Settle shared interfaces and schema deltas first. Define file boundaries, dependencies, parallel safety, risk tier, test-driven mode, and rollback per `S<k>`. Reuse `e2e-suite` harnesses first. If none exist, list runnable commands to start the app, seed fixtures, and reset state.
   - Compile `features.json` from [features-schema-template.json](assets/features-schema-template.json) covering every `F<n>-AC<m>` and `F<n>-E<m>` (or defect-repro and technical invariant under `product_design: "none"`). On initial planning, keep all status and gate fields unpassed (`"pending"`, `false`, `null`); on mid-build `v<n+1>` cascades, initialize only new cases unpassed and preserve existing downstream fields. Require explicit `non_evidence` per `C<k>`.
5. **Run review, approval, and Level 2 build sync ([Tech design review](references/tech-design-review.md)):**
   - Run up to 3 review attempts per `Version` (`TR<n>`). Never auto-pass at Attempt 3. Only when zero blockers and zero unresolved blocking `TQ<n>` remain, set `Status: IN_REVIEW` (Track 1-Lite skips `tech-design-review.md` if a clean self-review finds zero blockers).
   - Only after explicit user confirmation, set `Status: APPROVED`. Commit approved Track 2 plans on `plan/<slug>` and merge non-squash before Build, commit combined Track 1-Lite approval on `feat/<slug>`, or commit mid-build `v<n+1>` cascades on `feat/<slug>` (never edit protected branches).
   - During build, non-risk-raising Level 2 syncs are updated by `implement-slice` on `feat/<slug>` before `Verified Commit`; risk-raising `L2`, `L3`, and `L4` cascades return here for `v<n+1>` approval.

## Working References

Use these references for detailed contracts, slicing rules, review gates, and templates:

| Reference | When to read |
| --- | --- |
| [Tech design contract](references/tech-design-contract.md) | Config defaults, active-task layout, `features.json` ownership, anti-rot rules, and Level 2 build sync |
| [Slicing and verification](references/slicing-and-verification.md) | Architecture and product gates, vertical slices, risk matrix, test-driven exemptions, and testability |
| [Tech design review](references/tech-design-review.md) | Final review checks and 3-attempt stop protocol |
| Templates | [tech-design](assets/tech-design-template.md), [features.json](assets/features-schema-template.json), [questions](assets/questions-template.md), [review](assets/review-template.md) |

## Gotchas

1. **Parallel worktrees colliding on shared contracts:** Marking concurrent slices `Parallel worktree: Yes` before shared schemas or interfaces land.
2. **Hiding high-blast-radius edits in `Low` slices:** Mixing migrations, secrets, public contracts, or `architecture.md` high-blast-radius paths into a `Low` slice instead of rating it `High` or splitting it out.
3. **Weak proof or unrunnable verification setup:** Letting mocked-database unit tests count as end-to-end persistence proof, or omitting startup, seed, and reset commands.
4. **Pre-passing `features.json` or dropping `F<n>-E<m>`:** Setting any verification bit to `true` or omitting boundary and rejection cases.
