# Blast-Radius Proof (On-Demand)

- **Load when:** Answering `"what could this change break?"` or auditing hidden downstream impact.
- **Skip when:** Change has no callers, schemas, or shared runtime boundaries.

Listing callers with `grep` is not a blast-radius audit. Find breakage static search misses, then **prove the single load-bearing safety fact by running code.**

## Procedure

1. **Read past the diff:** Inspect added, changed, and deleted symbols plus subtle behavioral shifts.
2. **Audit `grep` blind spots:** Inspect pinned library internals, async timing (microtasks, teardown, retries), wire/DB schemas, cross-language consumers, feature flags, and multi-hop callers. When `≥ 2` blind-spot dimensions span a large repo, dispatch orthogonal read-only lanes per [Agent Dispatch](../../../agent-dispatch/SKILL.md).
3. **Isolate the safety fact:** Identify the one concrete invariant keeping the change safe (for example, `"this call only evicts expired entries"`). Skip speculative lists.
4. **Climb the evidence ladder:** Push each safety fact as high as is cheap and state the level reached:
   1. Claimed only (unacceptable alone).
   2. Cited real `file:line` or library source.
   3. Traced failure path step by step to show impossibility.
   4. Ran a script or test against actual code that fails loudly if wrong.
   5. Reproduced against the live running application.

## Output Format

Return **What changed**, **Core safety fact** (ladder level and runnable proof, or `Not verified:`), **Confirmed risks** (`file:line`, likelihood, impact, repro), **Cleared areas**, and **Cheapest regression check**.
