# Ship and PR Playbook

**You own clean, independently verified PR delivery (Session 3 — Verify & Ship).** Use this playbook at the end of coding playbooks or when cleaning commits and opening a PR. For triaging open PR comments or CI failures, use [PR Triage](pr-triage.md).

- **Load only when triggered:** [Diff Cleanup](../capabilities/diff-cleanup.md) (Step 1), [Verify](../capabilities/verify.md) (Step 5 non-author proof bar), [Technical Writing](../../../technical-writing/SKILL.md) (Step 4 commit and PR prose), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 5 unified non-author sign-off).
- **Skip:** `product-design`, `arena`, `benchmark`, `pr-triage`, and `decision-log`.

## Part A: Clean Diff, Atomic Commits, and PR Briefing

1. **Run preflight and cleanup:** Run `node <dev-mode-abs-path>/scripts/ship-preflight.mjs` (`--base <base>` or `--staged`). Apply [Diff Cleanup](../capabilities/diff-cleanup.md) to strip AI slop, `MUST KILL` quirk comments, unsupported guards, and unsafe suppressions.
2. **Organize small, green commits:**
   - Work from a clean branch or worktree off the base branch without unrelated edits.
   - Group edits into small, logical, green commits (subtraction before reshape; failing repro test before fix). Stage explicit paths (`git add <files>`), never blind `git add -A`.
3. **Verify the committed tip:** Run real-surface tests on the actual committed `HEAD`, not an earlier dirty tree. Compute the patch fingerprint with `node <dev-mode-abs-path>/scripts/ship-preflight.mjs --base <base> --patch-id`.
4. **Write a crisp PR briefing (`≤ 40` lines):**
   - Apply [Technical Writing](../../../technical-writing/SKILL.md) to commit messages and the PR body.
   - **Title:** `type(scope): subject`, naming the key symbol or user-facing behavior.
   - **Body:** Include only non-empty `##` sections in exact order: `## Why`, `## What changed`, `## Scope`, `## Tradeoffs` (only contested alternatives), `## Blast Radius`, `## Verification` (exact commands, `SC<n>`/`F<n>-E<m>` coverage, observed output).
   - Strip filler and mark every claim with runnable proof, `Inference:`, or `Not verified:`. Move long logs or tables to a file or PR comment. Validate with `--pr-body <file>` when drafting to disk.
   - **`interactive`:** Open PR ready for review unless a draft was requested.
   - **`unattended`:** If any `Assumed default (TBD):` items remain, open a **Draft PR** and put a concise `Needs Human Decision` bullet list at the top of `## Scope`. Never merge unless explicitly authorized.

## Part B: Unified Non-Author Sign-Off and Stack Governance

Authors own self-verification, never merge sign-off. Green CI and bot approvals do not replace non-author verification.

1. **Run one unified non-author verification per `PATCH_ID`:**
   - If a prior non-author `PASS` verdict already exists for the current logic `PATCH_ID` (from `--patch-id`), **inherit it—never re-dispatch**. Still rerun CI on rebased SHAs.
   - Otherwise, dispatch non-author verification per [Agent Dispatch](../../../agent-dispatch/SKILL.md) using [Verify](../capabilities/verify.md) (folding `MUST KILL` and AI-slop diff audit into the same pass for non-trivial diffs) returning `PASS`, `PASS+NOTES`, or `FAIL` with receipts:
     - **Full panel (`2–3` verifiers):** Initial `code-ready` PRs, new user-visible behavior, or multi-module changes.
     - **Single verifier:** Localized bugfixes, conflict-resolved rebases, or follow-up fixes.
     - **Skip dispatch:** Pure documentation or prose-only changes with zero executable edits.
2. **Enforce two-signature gate relaxation:** Never disable a failing gate. Relaxing a budget, threshold, or allowlist requires empirical verifier proof plus explicit coordinator or human sign-off.
3. **Govern stacked merges strictly:** Truncate merge eligibility at the longest contiguous `PASS` prefix (`ceiling`) from the base of the stack. When authorized to merge, land bottom-up one PR at a time and read back remote trunk state after each merge.

## Reply Format

Report: PR URL (ready or Draft), `PATCH_ID` (`full` / `logic`), non-author verdict (`PASS`/`PASS+NOTES`/`FAIL` or inherited), `Needs Human Decision` items (if `unattended`), and verification receipts. Never merge unasked.
