# Skills Repository Guide

This repository contains standalone, composable Agent Skills for solo product development in T3 Code. Keep this file as a concise map (≤ 100 lines); place detailed contracts inside each skill's own `references/` folder.

## Repository Map

- `technical-writing/`: Writing standard for all skills and generated docs (Google Technical Writing + 80% ASD-STE100).
- `init/`: Initialize or refresh target-repo `AGENTS.md` (`≤ 50` lines) with workflow conventions, three-track routing, skill triggers, and guardrails.
- `product-design/`: Think stage (`product-design.md`, `SC<n>`, `F<n>`, `F<n>-AC<m>`, `F<n>-E<m>`, multi-version deltas, phase splitting).
- `architecture-design/`: Durable system architecture (`doc/architecture/architecture.md`, `adr/ADR-NNN-*.md`, `INV-<n>`, phase splitting).
- `feature-tech-design/`: Per-feature incremental plan (`tech-design.md`, slices `S<k>`, `features.json`, testability setup).
- `implement-slice/`: Build stage with test-driven development (`progress.md`, `verification.md`, spec-sync manifest).
- `change-review/`: Independent white-box code review (`code-review.md`, drift blocking, pre-release subtraction sweep).
- `qa-verify/`: Independent black-box runtime verification (`qa-report.md`, `BUG<n>`, `features.json` sign-off).
- `e2e-suite/`: Generate and maintain live-proven E2E/acceptance test scripts, harness lifecycle helpers (`launch`/`doctor`/`seed`/`cleanup`), and user-facing feature maps (edits only test/harness/map assets).
- `bugfix/`: Fast track for low-risk fixes (`doc/fixes/YYYY-MM-DD-<slug>.md`, red-green regression test, escalation gates).
- `compound/`: Post-ship closeout and learning loop (rule distillation handoffs, living architecture updates, log pruning, contract archival).

## Workflow Conventions (Suite Baseline)

Every workflow skill must embed its own interface contract in `references/` so the skill works standalone and matches these shared defaults:

- **Three-track routing:** Route low-risk fixes and copy/config edits to **Track 0 (`bugfix`)**; route small single-module `Low`-risk features (1–2h, zero architecture delta) to **Track 1-Lite** (compact `product-design.md` + `tech-design.md` + `features.json` with one combined self-review and user approval committed on `feat/<slug>`, TDD, single-pass `change-review`, `qa-verify` if runtime behavior changed, merge, and `compound`); route `Medium`/`High`-risk, multi-module, or release work to **Track 2** (Think → Arch → Plan on `plan/<slug>` merged non-squash before Build on `feat/<slug>` → E2E prep → Dual Verify → merge → Compound; zero-product-change high-risk defects or technical changes may enter Track 2 at `feature-tech-design` with `product_design: "none"`).
- **Planning branches and baseline commits:** Never edit docs on protected branches (`main`, `master`, `develop`, `release/*`). Put Track 2 planning (including 0-to-1 architecture and phase splits) on `plan/<slug>` and commit each `APPROVED` baseline and pre-split umbrella. Merge `plan/<slug>` with `--no-ff` or fast-forward (never squash) before branching `feat/<slug>`. Put Track 1-Lite planning on `feat/<slug>` and commit the combined approved baseline before `implement-slice` starts. If a merged Track 2 plan is cancelled before Build, archive it on `chore/cancel-<slug>` as `SUPERSEDED (Cancelled — <reason>)`.
- **Config source in target repos:** Read `<project-root>/AGENTS.md` under `## Workflow Conventions` for `docs_root` (default: `doc`), `product_design_lang` (default: `zh`), and `engineering_docs_lang` (default: `en`). Track `<docs_root>/` in Git.
- **ASCII identifiers and structure:** Keep directory slugs, filenames, metadata keys, template headings, table headers, field labels, state literals (`DRAFT`, `IN_REVIEW`, `APPROVED`, `ARCHIVED`, `SUPERSEDED`), and IDs (`SC`, `F`, `AC`, `E`, `Q`, `R`, `AQ`, `AR`, `ADR`, `INV`, `S`, `C`, `TQ`, `TR`, `CR`, `BUG`, `IDEC`) in ASCII.
- **Hot/cold document topology in target repos:**
  - `<docs_root>/architecture/`: Living system architecture, ADRs, and optional `pending-gates.md` (hot, concise, irreducible truths only).
  - `<docs_root>/active/<release-or-task-slug>/`: Only the current work in progress (hot, delta-only).
  - `<docs_root>/planned/<phase-slug>/`: Queued future phases split from an umbrella design (cold; skip during routine coding).
  - `<docs_root>/archive/<release-or-task-slug>/`: Completed contracts (`ARCHIVED`) and split umbrella docs (`SUPERSEDED`) (cold; skip during routine coding).
  - `<docs_root>/fixes/YYYY-MM-DD-<slug>.md`: Minimalist bugfix postmortems.
- **Compile rules into code, prune prose:** Never restate code structure, dependency tables, or dynamic counts in prose. Turn mechanically enforceable invariants into types, linters, structural scripts, or tests; keep only irreducible judgment calls in docs. Keep target-repo `AGENTS.md` tiny (≤ 50 lines).
- **Delta-only versions and phase splits:** Never copy-paste previous shipped versions into a new release doc; reference the archived baseline and write only deltas. When architecture splits a product design into phases, supersede and archive the umbrella doc, create one doc per phase preserving original IDs, place the active phase in `active/`, and queue later phases in `planned/`.
- **No silent doc-code drift:** Any build edit inside an active task that changes technical design, architecture, or product behavior must update the affected docs and `features.json` before review passes.
- **Test-driven development and slice integration:** Behavioral slices and bug fixes start with a verified failing test (Red) before production code (Green) and cleanup (Refactor). Build and commit one slice `S<k>` at a time; integrate `Parallel worktree: Yes` branches serially into `feat/<slug>` with coordinator-owned `progress.md` and `features.json` updates before task-wide verification.
- **Strict code-edit ownership:** Development skills (`implement-slice`, `bugfix`) own production, slice-unit-test, and build-config code edits and obey protected-branch and clean-tree Git rules. `e2e-suite` owns durable E2E/acceptance test files, harness helpers, and verification feature maps only (runs on the task branch after slice integration and before `change-review`/`qa-verify`; never edits production code, build records, or `features.json` gates). `change-review` and `qa-verify` stay strictly read-only on code, capture evidence (`CR<n>`, `BUG<n>`), update only their `features.json` gate fields, and hand code fixes back to `implement-slice` (or E2E/harness fixes to `e2e-suite` → `implement-slice` `verification.md` refresh).
- **Dual independent verify gates:** `change-review` (white-box) and `qa-verify` (black-box) run in fresh contexts outside the builder session and bind gate statuses in `features.json` to the verified baseline commit SHA. Pre-review build-record commits do not stale `Verified Commit`, and post-review pure sign-off commits (`code-review.md`, `qa-report.md`, gate/QA fields in `features.json`) do not stale sign-off; each gate caps remediation at 3 rounds and never auto-passes.
- **Ship-time closeout:** Before merge approval, surface `code-review.md` `## Blind Spots & Human Attention` (and render child-session `High`-risk walkthroughs); after explicit merge approval (merge commit, fast-forward, or squash—never rebase reviewed commits), record `Reviewed-Baseline`, `Pre-Merge-Head`, and `Pre-Merge-Tree` in merge/squash commit message trailers. Follow the `compound` contract—update living architecture (routing new ADRs to `architecture-design`), persist mechanical handoffs in `pending-gates.md` (closing queued prose and linked `PLANNED` `INV-<n>` atomically in the same branch/PR), prune completed logs, archive contracts, and require user confirmation plus `product-design` refresh before building a promoted phase.

## Skill Authoring Rules

Follow these hard rules whenever creating or editing a skill:

1. **Apply `technical-writing/SKILL.md` strictly:** Use imperative instructions (≤ 20 words), active descriptions (≤ 25 words), and 80% STE-100 vocabulary. Avoid banned verbs (`check`, `perform`, `execute`, `ensure`, `modify`, `alter`, `utilize`, `leverage`, `provide`, `supply`) and connectors (`via`, `prior to`, `in order to`, `while` for contrast, `since`/`as` for cause).
2. **Use hub-and-spoke layout:** Keep `SKILL.md` around 50–65 lines as a dispatch hub. Put rules in `references/`, templates in `assets/`, helper tools in `scripts/`, and UI metadata in `agents/openai.yaml`.
3. **Write trigger-oriented descriptions:** State exact trigger conditions and non-goals concisely in frontmatter `description` for model routing.
4. **Stay single-responsibility and self-contained:** Never merge unrelated workflow stages into one skill. Never link to external root docs that break when a skill folder is installed alone (except `../technical-writing/SKILL.md`).
5. **Concise rules over obvious tutorials:** Skip procedures the model already knows (such as basic coding, git, or generic test steps). State only core constraints, boundary contracts, non-obvious rules, and concrete agent failure modes (`## Gotchas`); keep `references/` tight.
6. **Human approval owns final gates:** Never treat silence, skipped questions, or agent recommendations as `APPROVED`.
