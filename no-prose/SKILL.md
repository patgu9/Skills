---
name: no-prose
disable-model-invocation: true
description: Manual invocation only (`/no-prose`); never auto-trigger from topic matching. Audits unstructured agent-facing Markdown (`AGENTS.md`, `CLAUDE.md`, rules, skills, architecture docs), converts mechanically enforceable claims into code, types, lints, or tests, deletes redundant text, and prunes surviving prose using blinded ablation.
---

# No Prose

## Goal

Cut bloated agent-facing Markdown by replacing enforceable instructions with executable checks and deleting prose that fails to improve real outcomes.

Scope defaults to the repository root, or to the directories and files the caller names.

## Workflow

Match the user's language unless they specify another.

### 1. Inventory and Classify Claims

1. List every unstructured agent-facing file in scope (`AGENTS.md`, `CLAUDE.md`, rules, skills, and architecture or process docs). For multi-file audits, record each file's byte size and total bytes before edits.
2. Classify each individual claim—not just whole files—into one of three buckets:
   - **Redundant:** Restates code, types, package scripts, or rules an existing compiler or linter already enforces.
   - **Mechanically enforceable:** Can become a type, typed API boundary, lint rule naming the replacement, or automated test.
   - **Irreducible judgment call:** Operational, product, or policy guidance no automated check can enforce.

### 2. Encode First and Delete Dead Prose

1. Delete every **redundant** claim outright.
2. Convert **mechanically enforceable** claims into types, lints, or tests (following the enforcement ladder in [Correct](../correct/SKILL.md)). Verify each new check fails on a real violation, then delete the replaced prose completely—never leave duplicate prose beside the check.
3. Keep operational, security, and runtime guardrails until real enforcing code exists and passes verification; never delete a safety rule based on an unbuilt sketch.
4. Shrink always-on root files (`AGENTS.md`, `CLAUDE.md`) to concise irreducible survivors. Move task-specific judgment calls out of root files into on-demand skills or path-scoped rules.

If zero questionable prose remains after Step 2, or the caller requested an audit of one short file whose survivors are concise unencodable guardrails, stop here and report results concisely without ablation ceremony.

### 3. Blinded Ablation on Surviving Prose (When Justifying Remaining Text)

Run blinded ablation when substantial non-enforceable prose survives and needs proof of value:

1. Pick `1–2` representative real repository tasks with deterministic probe tests and a `3–6` criterion subjective rubric (withheld from candidates).
2. Pre-register the prune rule before running (for example, drop the larger text set unless its median beats the smaller set by `≥ 2` points with zero probe regressions).
3. Run `3` fresh isolated replicates per condition on clean checkouts differing only in the text under test (dispatch isolated `test` workers per [Agent Dispatch](../agent-dispatch/SKILL.md) using sanitized organic prompts containing zero words like `eval`/`rubric`/`ablation`/`candidate` and no model-name leaks):
   - **Condition A:** Full current instructions and skills.
   - **Condition B:** Domain-only instructions.
   - **Condition C:** Minimal root instructions with zero extra skills or docs.
4. Audit run transcripts for actual file reads (separating files opened from files merely listed in prompt metadata) and flag any contamination or cross-branch reads.
5. Grade blinded diffs and built artifacts using automated probe tests plus an independent cross-vendor judge per [Agent Dispatch](../agent-dispatch/SKILL.md) (swapping A/B order on pairwise checks to cancel position bias).

### 4. Prune and Encode Failures

1. Delete every doc, section, or skill that misses the pre-registered prune bar—never rationalize keeping text that failed ablation.
2. Convert any recurring failure mode observed across replicates into a type, lint, or test instead of writing new prose.

## Reply Format

Report: before/after byte sizes (for multi-file runs), deleted redundant claims, newly encoded checks with failure-then-pass proofs, and (when Step 3 ran) Condition A/B/C medians, spreads, probe pass rates, unopened docs, and pruned files.

## Gotchas

1. **Deleting safety rules before enforcement lands:** Never remove a security or operational guardrail until its replacement check runs and catches a real violation.
2. **Leaking evaluation cues during ablation:** Any mention of `eval`, `rubric`, `ablation`, or sibling runs triggers observer-effect drift and invalidates the result.
3. **Keeping duplicate prose after adding a lint:** Leaving the old rule beside the new lint reintroduces drift and wastes context.
