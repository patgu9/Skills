# Ground Context — Mechanics and History (On-Demand)

- **Load when:** Existing runtime flow, ownership, boundaries, legacy rules, or regression history are unclear.
- **Skip when:** Work is greenfield or touches a small familiar area read directly.

Start from the rawest source material (code, git commits, PRs, profiles, logs), not summaries. Run mechanics (`How`) and history (`Why`) in parallel when both apply.

## 1. Current Mechanics (`How`)

1. Read enough entry points directly to trace what the target touches.
2. If the target area is ambiguous, state your scope interpretation explicitly so the user can redirect.
3. For wide subsystems, dispatch a read-only exploration pass per [Agent Dispatch](../../../agent-dispatch/SKILL.md) with this brief:
   > Write an architectural guide for a senior engineer unfamiliar with this area. Cover runtime flow, placement, state ownership, and boundaries using read-only codebase access and `file:line` citations.
4. For [Product Design](../playbooks/product-design.md), carry only user-visible behavior and feasibility. Omit file trees, schemas, struct layouts, and internal APIs.

## 2. Historical Rationale (`Why`)

1. Answer from primary records, never current code alone. Inspect git commits, PR discussions, ADRs, postmortems, and issue threads.
2. Dispatch wide commit-range or scattered history scans per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
3. Cite exact commit SHAs, PRs, ADRs, or docs for design rationale, regressions, and data-backed thresholds.
4. Prefix your own deductions with `Inference:`. List missing rationale, unrecorded thresholds, or silent constraints as explicit record gaps.

## 3. Plain Synthesis Rules

1. Keep every citation, `Inference:` label, and explicit record gap intact in handoffs. Those markers are findings, not style.
2. Explain complex flows in plain user terms without meta-labels (`TL;DR`, `How`, `Why`) or tool-call narration.
