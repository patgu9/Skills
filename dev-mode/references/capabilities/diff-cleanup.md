# Diff, Comment, and Prose Cleanup (On-Demand)

- **Load when:** Cleaning a diff before commit or opening a PR in [Ship and PR](../playbooks/ship-and-pr.md).
- **Skip when:** Running throwaway prototypes or read-only investigations.

Run `node <dev-mode-abs-path>/scripts/ship-preflight.mjs` directly (`--base <base>` or `--staged`). On non-trivial diffs, fold comment and slop audits into the non-author verification or `review` pass per [Agent Dispatch](../../../agent-dispatch/SKILL.md); never spawn a lint-only subagent.

## Procedure

1. **Strip AI slop (`deslop`):** Delete narrating comments, unsupported defensive guards, dead compatibility shims, unused imports, and out-of-scope formatting edits.
2. **Apply the `MUST KILL` comment rule:** Inspect every added comment and suppression:
   - **Allowlist only:** Keep license headers, public API docs, external-constraint links code cannot express, and unavoidable third-party workarounds.
   - **Fix `MUST KILL` quirks:** Tag comments apologizing for awkward owned code as `MUST KILL`, reshape the code, and delete the comment.
   - **Encode constraints:** Replace `"do not remove"` or `"must stay in sync"` comments with a type, test, or lint rule, then delete the comment.
   - **Audit suppressions:** Remove any added suppression (`@ts-ignore`, `eslint-disable`, `noqa`, `allow(...)`) that hides a real correctness or safety defect.
3. **Tighten PR prose (`unslop`):** Cap PR text at `≤ 40` non-empty lines across the ordered sections in [Ship and PR](../playbooks/ship-and-pr.md). Strip filler and mark every claim with runnable proof, `Inference:`, or `Not verified:`.
