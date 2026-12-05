# Arena — Multi-Model Design and Synthesis (On-Demand)

- **Load when:** The user asks for `arena` or multi-model proposals, or a contested one-way-door design admits multiple strong shapes.
- **Skip when:** A two-shape sketch in chat settles the design cleanly.

Run `N` parallel candidates on one brief, judge them blindly from another vendor, pick the cleanest base, and hand-graft winning ideas. Resolve the 3-vendor panel, dispatch seats, and handle worktree handoffs or unavailable models per [Agent Dispatch](../../../agent-dispatch/SKILL.md).

## Six-Phase Arena Workflow

1. **Phase A — Frame:**
   - State the exact deliverable (data shapes, signatures, boundaries, tradeoffs—or working code).
   - Write `3–6` private, gradeable rubric criteria. Withhold the rubric from candidates.
   - Resolve 3-vendor seats and options per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
2. **Phase B — Fan Out:**
   - Dispatch seats in parallel (read-only `design` proposal or `worktree` code bakeoff).
   - Send every seat the **exact same brief**: the 6-line `Worker Rules`, operator goal, file paths, artifact shape, and rejected-alternatives prompt. Omit other candidates, rubric, and model names.
   - If a seat drops out, record it and continue when `≥ 2` candidates finish.
3. **Phase C — Cross-Vendor Judge:**
   - Dispatch one read-only `review` judge from a vendor family distinct from the parent thread.
   - Anonymize candidates as `Candidate A`, `Candidate B`, and `Candidate C` with all vendor names stripped.
   - Pass the anonymized outputs and Phase A rubric; require per-criterion scores, weaknesses, and one recommended base.
4. **Phase D — Pick a Base:**
   - Score every candidate yourself against the rubric and compare with the judge. Re-read both rationales on disagreement.
   - Favor single state ownership, unrepresentable illegal states, clean boundaries, and lowest maintainer load.
5. **Phase E — Graft by Hand:**
   - Port `1–2` genuinely stronger ideas from losing candidates by hand on the main thread. Never paste fragments mechanically.
   - Adopt consensus without grafting if candidates converged. Reframe Phase A if they diverged from vague requirements.
6. **Phase F — Verify and Present:**
   - For code bakeoffs, verify the synthesized result per [Verify](verify.md).
   - For design bakeoffs in `interactive` mode, present the synthesis in chat for inspection before coding. In `unattended` mode, proceed directly to [Feature](../playbooks/feature.md) on reversible designs and record the synthesis note in `decisions.tsv` or the PR body; pause only for irreversible public one-way doors.

## Synthesis Note Output

Include: **Panel resolved** (`provider / model / option`, dropouts), **Rubric and judge verdict** (judge model, anonymized scores, disagreements), **Selected base and grafts** (winner, grafted ideas with source seat, rejected ideas), and **Verification or next step**.
