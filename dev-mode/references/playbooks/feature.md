# Feature Playbook

**You own the design, author verification, and final diff (Session 2 — Build).**

Match this playbook when adding or changing behavior with settled requirements (or transitioned from [Product Design](product-design.md)).

- **Load only when triggered:** [Product Design](product-design.md) (Step 1, mid-trace scope/bound gaps), [Ground Context](../capabilities/ground-context.md) (Step 2, unclear subsystem or legacy rules), [Arena](../capabilities/arena.md) (Step 3, contested one-way-door design or user-requested multi-model proposals), [Prototype](prototype.md) (Step 3, empirical fork), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 4–6, Tier 2/3 disjoint delegation or local-only non-author sign-off), [Verify](../capabilities/verify.md) (Step 6), [Interrogate](../capabilities/interrogate.md) (Step 7, high-risk/contested design), [Ship and PR](ship-and-pr.md) (Step 7).
- **Skip:** `benchmark`, `decision-log`, `blast-radius`, `pr-triage`, and `technical-writing` (until PR drafting).

## Steps

1. **Load the upstream contract:**
   - Read `doc/<slug>/product-design.md` or the agreed brief when present. Treat `SC<n>` as done predicates and `F<n>-AC<m>` / `F<n>-E<m>` (normal, both-sides boundary, rejection) as required verification cases.
   - If tracing exposes unsettled user-visible bounds, run [Product Design](product-design.md) (`interactive`: confirm `TBD`s; `unattended`: record `Assumed default (TBD):` and continue).
2. **Trace the affected subsystem:** Read affected code paths, callers, state ownership, and boundaries directly, or load [Ground Context](../capabilities/ground-context.md) for wide/legacy areas.
3. **Settle data shape and boundaries before logic:**
   - Define core types, state machines, or registries first so illegal states cannot exist; validate untrusted input at system edges and keep core logic pure.
   - For cross-boundary changes, trace all callers and compare `2` genuinely distinct shapes in chat (pick single state ownership; never write a standalone tech-design doc unless asked). Escalate contested one-way doors or multi-model requests to [Arena](../capabilities/arena.md).
   - For empirical forks (layout, timing, library behavior), settle them with [Prototype](prototype.md) instead of text debate.
4. **Write the 4-item throughput checkpoint (Tier 2/3 only):** Before delegating disjoint Tier 2/3 slices, record the throughput checkpoint from [Agent Dispatch](../../../agent-dispatch/SKILL.md) in your task tracker. Skip for direct Tier 1 or tightly coupled vertical slices.
5. **Implement in small verifiable units:**
   - Keep Tier 1 and tightly coupled vertical slices direct. Dispatch disjoint Tier 2 slices in isolated `worktree` checkouts per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
   - Verify each small unit before starting the next. When replacing an internal primitive, migrate every caller and delete the old path in one wave.
6. **Run author verification on the matching surface:**
   - Follow [Verify](../capabilities/verify.md) on the real artifact (including `visual-parity` pixel diff for pixel-exact UI and the Two-Mutation Filter for new tests).
   - Prove every applicable `SC<n>` and `F<n>-E<m>` example (including both-sides boundaries and rejection cases).
   - **No duplicate non-author dispatch:** Do not dispatch a separate non-author verifier here if transitioning to [Ship and PR](ship-and-pr.md); Session 3 runs one unified sign-off per `PATCH_ID`. Dispatch non-author verification here only for local-only Tier 2/3 work with no PR.
7. **Review high-risk designs and hand off (Session 2 -> Session 3):**
   - For high-risk or contested designs (public APIs, schemas, auth/billing, concurrency, `≥ 3` core modules), run [Interrogate](../capabilities/interrogate.md).
   - Organize clean, ordered, green commits and hand off (`branch`, `PATCH_ID`, `product-design.md`, and receipts) to [Ship and PR](ship-and-pr.md) (in a fresh Session 3 for large features).

## Reply Format

Report: what changed for the user, core data shape chosen and why, throughput checkpoint (if Tier 2/3), `SC<n>`/`F<n>-E<m>` verification receipts, and any open or assumed `TBD` product calls.
