# Feature Tech Design Review

Review `tech-design.md`, `features.json`, and supporting files before setting `Status: IN_REVIEW`. When available, use an independent reviewer (fresh child session or separate model). Otherwise self-review and state the reason. Only the user grants `APPROVED`.

## Final Review Checks

Route product conflicts to `product-design` and architecture deltas to `architecture-design`. Verify three areas:

- **Contract and slicing compliance:** Confirm `tech-design.md` and `features.json` obey [tech-design-contract.md](tech-design-contract.md) and [slicing-and-verification.md](slicing-and-verification.md) (traceability, gates, budget, slices, risk, testability, and language).
- **Schema and unpassed gates:** Validate `features.json` against [features-schema-template.json](../assets/features-schema-template.json). On initial planning, confirm every pass and gate field stays unpassed (`"pending"`, `false`, `null`). On mid-build `v<n+1>` cascades, confirm newly added cases start unpassed and existing downstream fields stay untouched.
- **Structure and hygiene:** Confirm template headings, metadata keys, stable IDs, and relative links validate. Confirm zero template placeholders or HTML comments remain.

## Review Loop (Max 3 Attempts per Version)

Reset the 3-attempt counter to `0 / 3` whenever a substantive revision increments `Version`. In Track 1-Lite, if one self-review pass finds zero blockers, skip creating `tech-design-review.md` and report the review result in the combined approval request. Otherwise log grouped defects as stable `TR<n>` findings in `tech-design-review.md`. Stop immediately when any condition holds:

- **Pass:** Only when zero blocking `TR<n>` and zero unresolved blocking `TQ<n>` remain, set `Status: IN_REVIEW`.
- **Cap reached (Attempt 3 complete):** Keep `Status: DRAFT` and report remaining findings to the user. Rethink the plan. Never auto-pass.
- **Escalation or stall:** If a finding needs a user decision (`TQ<n>`), architecture delta (`architecture-design`), or product change (`product-design`), pause and report. If a finding repeats unchanged after a fix pass, pause and report.

On Attempts 2–3, re-review only changed sections and open `TR<n>`. Only after confirming the saved edit, mark `TR<n>` `RESOLVED`.
