# Feature Tech Design Contract

## Workflow Interface and Configuration

Read `<project-root>/AGENTS.md` under `## Workflow Conventions` for project overrides:

| Setting | Default | Rule |
| --- | --- | --- |
| `docs_root` | `doc` | Root folder for Git-tracked workflow documents under `<project-root>` |
| `engineering_docs_lang` | `en` | Prose language for `<docs_root>/active/<slug>/` files; user overrides take precedence |

Write prose in the resolved language using [Technical Writing](../../technical-writing/SKILL.md). Keep slugs, filenames, template headings, table headers, field labels, state literals (`DRAFT`, `IN_REVIEW`, `APPROVED`, `ARCHIVED`, `SUPERSEDED`, `OPEN`, `RESOLVED`, `EXCLUDED`), and IDs (`S<k>`, `C<k>`, `TQ<n>`, `TR<n>`) in ASCII. Keep metadata keys (`Status`, `Version`, `Approval`, `Date`, `Stage`, `Product Design`, `Architecture Ref`, `Architecture Delta`, `Verification Contract`, `Supporting Records`, `Shipped Date`, `Shipped Commit`) in ASCII.

### Workflow Boundaries

- **`product-design` (upstream):** Require `Status: APPROVED` on active `<docs_root>/active/<slug>/product-design.md` for Track 2.
  - **Track 1-Lite exception:** Accept compact `product-design.md` at `Status: IN_REVIEW` (zero unresolved blocking `Q<n>` and zero approval-blocking `R<n>`). Draft `tech-design.md` and `features.json` to `Status: IN_REVIEW` on `feat/<slug>`. Skip `tech-design-review.md` if a clean self-review finds zero blockers, then request one combined human approval for both exact versions. After combined approval, set `Status: APPROVED`, record the same `Approval:` evidence in both docs, and commit the baseline on `feat/<slug>`. If any slice rates `Medium` or `High` or adds an Architecture Delta, escalate to Track 2: rename `feat/<slug>` to `plan/<slug>` (or move drafts onto `plan/<slug>` and delete empty `feat/<slug>`), reset `product-design.md` to `DRAFT` to backfill **Approaches Considered** (`≥ 2` options) and Track 2 `product-design-review.md`, and obtain standalone `product-design.md` `APPROVED` commit plus `architecture-design` before resuming planning.
  - **High-risk defect / technical-change exemption:** For zero-product-change high-risk bugfixes (such as Track 0 Gate 2 escalations) or pure technical changes, omit `product-design.md`. Set `Product Design: None (zero product-rule change)` in `tech-design.md` and `spec_refs.product_design: "none"`, `spec_refs.product_design_version: null` in `features.json`. Trace `S<k>` and `C<k>` to defect reproduction or technical invariants, and still require `architecture-design` (if Architecture Delta exists), human `APPROVED`, and dual verification. If any user-visible rule changes, block and route to `product-design`.
  - Map every `F<n>-AC<m>` and `F<n>-E<m>` (or defect-repro / technical invariant) to `S<k>` and `C<k>`, and route product conflicts back without silent edits.
- **`architecture-design` (upstream):** Read `<docs_root>/architecture/architecture.md`. If an Architecture Delta exists, run `architecture-design` first. Only when the user explicitly skips system architecture on a greenfield project, log a minimal architecture boundary note in `tech-design.md` and set `spec_refs.architecture_ref: "none"` and `"architecture_version": null` in `features.json`.
- **`e2e-suite` (test harness):** Follow the post-integration `e2e-suite` handoff rules in [Slicing and verification](slicing-and-verification.md#shift-left-testability-and-featuresjson).
- **`implement-slice` / `change-review` / `qa-verify` / `compound` (downstream):** Downstream skills build test-driven slices, verify gates against commit SHAs, promote durable truths into `<docs_root>/architecture/`, and archive finished contracts into `<docs_root>/archive/<slug>/`.

## Saving and File Layout

Save active task files inside `<project-root>/<docs_root>/active/<release-or-task-slug>/`:

| File | Purpose | Template |
| --- | --- | --- |
| `tech-design.md` | Delta-only plan: interface and schema deltas, slices `S<k>`, risk tiers, rollback, verification harness | [Tech design template](../assets/tech-design-template.md) |
| `features.json` | Machine-readable verification contract (`F<n>-AC/E` → `C<k>`) and dual verify gates | [Features schema](../assets/features-schema-template.json) |
| `tech-design-questions.md` | Open or resolved `TQ<n>` records and `Baseline History` | [Questions template](../assets/questions-template.md) |
| `tech-design-review.md` | Review attempts (`Attempt <n>`) and `TR<n>` findings | [Review template](../assets/review-template.md) |

Create `tech-design-questions.md` on the first `TQ<n>` or `Baseline History` entry. Create `tech-design-review.md` when Track 2 review begins, or in Track 1-Lite only if review finds blocking defects.

## `features.json` Ownership Contract

Initialize `features.json` strictly from [features-schema-template.json](../assets/features-schema-template.json).

- **Writable fields (`feature-tech-design`):** Populate `task_slug`, `spec_refs`, and immutable case fields. On initial planning, initialize all runtime fields and gates from the template; on mid-build `v<n+1>` cascades, initialize only newly added cases from the template.
- **Forbidden actions:** Never pre-set any pass bit or `"passed"` status, and never overwrite existing downstream runtime or gate fields on unchanged cases during mid-build cascades.
- **Downstream ownership:** Downstream skills (`implement-slice`, `change-review`, and `qa-verify`) own runtime case statuses and verification gates. `feature-tech-design` must not pre-populate or overwrite those downstream fields.

## Anti-Rot and Content Boundaries

- Keep `tech-design.md` at **≤ 200 lines**.
- Cite `F<n>`, `F<n>-AC<m>`, and `F<n>-E<m>` by ID only.
- Omit product prose, existing code structures, unchanged APIs, dependency tables, and volatile counts.
- Keep `S<k>`, `C<k>`, `TQ<n>`, and `TR<n>` IDs stable. Never reuse deleted IDs.

## Versions, Approval, and Level 2 Build Sync

- Start at `Version: v1`. Increment `v<n>` on substantive changes that require fresh human approval, resetting `Status: DRAFT` and `Approval: Pending`.
- Log the previous baseline under `Baseline History` in `tech-design-questions.md` with its Git commit SHA.
- Keep `Approval: Pending` when `Status` is `DRAFT` or `IN_REVIEW`. Set `Approval: <version> | <YYYY-MM-DD> | <human approver> | <evidence reference>` and `Status: APPROVED` only after explicit user confirmation.
- **Git branch and plan handoff:** Never edit docs on protected branches (`main`, `master`, `develop`, `release/*`), and never push or merge without explicit user approval.
  - **Track 2 (plan-first merge):** Work on `plan/<slug>` and commit approved `tech-design.md` and `features.json` (`docs(plan): approve tech-design v<n> for <slug>`). After user approval, merge `plan/<slug>` non-squash (`--no-ff` or fast-forward) before `implement-slice` branches `feat/<slug>`. If a merged plan is cancelled before Build, branch `chore/cancel-<slug>`, set `Status: SUPERSEDED (Cancelled — <reason>)` on `tech-design.md` (and `product-design.md` if present), set `Supporting Records:` to `Pruned on archival (retained in Git history)`, confirm Git tracking and delete supporting logs, move contracts (`tech-design.md`, `features.json`, and `product-design.md` if present) to `<docs_root>/archive/<slug>/`, update `architecture.md` `## Delivery Phases` if present, and delete the empty active folder (route any merged `PLANNED` `INV-<n>` or `ADR-NNN` retirement to `architecture-design`).
  - **Track 1-Lite (single branch):** Work on `feat/<slug>`, and commit the combined approved specs (`docs(plan): approve spec for <slug>`) so `implement-slice` starts on a clean `feat/<slug>`.
  - **Mid-build cascades (`v<n+1>`):** When risk-raising `L2`, `L3`, or `L4` triggers `feature-tech-design` during Build, stay on the active task branch `feat/<slug>`. Update `tech-design.md` and `features.json` (preserving existing downstream runtime and gate fields), get explicit human approval, and commit on `feat/<slug>`. Then hand back to `implement-slice` to build any code or test delta and refresh `verification.md` (`Verified Commit`, sensors, rollback proof, and sync manifest) before `change-review`—even when existing code already matches the revised spec.
- **Level 2 Build Sync:** For non-risk-raising interface, slice, `INV-<n>` `PLANNED → ENFORCED`, or E2E command updates, `implement-slice` updates `tech-design.md`, `features.json`, or `architecture.md` `INV-<n>` status on `feat/<slug>` before `Verified Commit`. Keep `Status: APPROVED` and log the sync in `verification.md`.
- If risk tier rises, case contracts change materially, or build triggers architecture delta or product drift, stop and run `feature-tech-design` (`v<n+1>`), `architecture-design`, or `product-design` for fresh human approval.
