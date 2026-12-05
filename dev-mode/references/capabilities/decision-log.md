# Decision Log (On-Demand)

- **Load when:** Running multi-phase work, performance hillclimbs, or `unattended` runs audited afterward.
- **Skip when:** Running everyday single-PR features, quick bug fixes, or short investigations.

Keep one append-only TSV trail so a human reviewer can audit every major decision in minutes.

## File Format and Location

Use single-line tab-separated rows. Strip embedded tabs and newlines, and prefix any cell starting with `=`, `+`, `-`, or `@` with a single quote (`'`) to prevent spreadsheet formula injection:

```tsv
ts	phase	decision	why	evidence	result
```

| Column | Required content |
| --- | --- |
| `ts` | ISO-8601 UTC timestamp |
| `phase` | Active phase, workstream, or `start` when resuming in a new session |
| `decision` | Chosen, built, assumed (`TBD` default), or reverted action in one sentence |
| `why` | Plain-language reason without jargon tags |
| `evidence` | Concrete pointer: commit SHA, PR number, `file:line`, log, or artifact path |
| `result` | Observable state: `tests green`, `reverted`, `delta -32%`, `inconclusive`, or `open` |

- **Default path:** Local and gitignored (`decisions.tsv` or `.tmp/<slug>-decisions.tsv`). Commit only when reviewers need the history to trust a large PR.

## Logging and Pre-Handoff Audit

1. **Log decision points only:** Record forks, `unattended` assumed defaults, completed verifiable units, reverts with trigger, blockers, and hillclimb iterations.
2. **Append-only:** Never edit or delete prior rows; append a superseding row if earlier data was wrong.
3. **Mark new sessions:** On session resume, read the log tail and append a `start` row naming the prior timestamp range and new session scope.
4. **Self-audit pointers:** Before completion, verify every row maps to a real action and every `evidence` pointer resolves.
5. **Independent trail review (high-stakes or `unattended` runs):** Dispatch a read-only `review` auditor per [Agent Dispatch](../../../agent-dispatch/SKILL.md) to flag weak evidence, skipped gates, or symptom-patching. End your final reply with an `Attention` section naming the auditor and flagged rows (or `"No flags"`).
