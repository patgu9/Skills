---
name: correct
disable-model-invocation: true
description: Manual invocation only (`/correct`); never auto-trigger from topic matching. Mines recurring agent mistakes in a repository (`≥ 2` occurrences), blocks each mistake class at the highest structural level (architecture, types, lint/CI, tests, then docs last), proves each new check fails on a real past mistake, and maintains a rule-enforcement table.
---

# Correct

## Goal

Stop repeating the same review corrections by changing the repository so the next agent cannot make the same mistake class again.

Assume every contributor sees only the files it opened, copies the nearest example, and takes the shortest path that compiles. Shape the repository so a locally obvious edit is globally safe.

## Workflow

Match the user's language unless they specify another.

1. **Mine recurring mistake classes:**
   - Read recent git commits, reverts, PR review comments, agent instruction files (`AGENTS.md`, `CLAUDE.md`, local skills), and workaround comments.
   - Group defects into concrete mistake classes. A class qualifies once it occurred `≥ 2` times (or once if the user explicitly names a repeated class they just corrected).
2. **Enforce each class at the highest level that works:**
   1. **Architecture and data shape:** Give each piece of state one owner and each task one supported API. Hide internals so wrong imports fail to compile. Replace hand-synced lists with one source of truth, and delete dead legacy code an agent might copy.
   2. **Types, lint, or CI check:** Make the invalid state unrepresentable in types. If bad code still compiles, add a lint or CI rule whose error message names the exact file, type, or function to use instead. For legacy patterns already widespread, fail only when a diff introduces new occurrences.
   3. **Behavioral test:** Add or tighten a test asserting user-observable behavior. Delete or fix tests that stay green when behavior breaks or break when only internals move.
   4. **Docs or agent rules (strictly last):** Write prose only for irreducible judgment calls, because nothing fails when an agent skips text.
3. **Fix and prove each class:**
   - Land the highest-frequency classes one atomic commit per class.
   - **Prove the guard catches real failure:** Run each new check against a real past mistake (or minimal scratch reproduction of it) and confirm the check fails loudly before passing on the fixed tree.
   - Run the exact same verification command locally and in CI. Put any approved exception inline on the offending line with a reason, expiry date, and human sign-off.
4. **Maintain the rule-enforcement table:**
   - Keep a compact table in the target repository's agent instruction file (`AGENTS.md` or `CLAUDE.md`) pairing each active rule with what enforces it (`type`, `lint`, `CI`, `test`, or `prose-only`).
   - If a new correction hits a rule already marked `prose-only`, escalate that rule to a higher enforcement level in the same wave.
   - Delete a rule from the table once architecture or types make the mistake impossible.

## Reply Format

Report each mistake class with its historical evidence (`commit`/`file:line`), the enforcement level chosen, why any higher level could not apply, the failure-then-pass proof for each new check, and updated rule-table entries.

## Gotchas

1. **Adding another Markdown reminder first:** Never default to editing `AGENTS.md` when a type, unexported module boundary, lint rule, or test can block the error mechanically.
2. **Shipping an untested lint or test:** Never trust a new guard you have not seen fail on an actual violation.
3. **Mixing multiple unrelated classes in one commit:** Keep one mistake class per commit so reviewers can verify and revert cleanly.
