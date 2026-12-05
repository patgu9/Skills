# Adversarial Review — Interrogate (On-Demand)

- **Load when:** A change touches public APIs, wire/DB schemas, auth/billing/data-loss paths, concurrency/state machines, `≥ 3` core modules, or a contested PR.
- **Skip when:** Running low-risk local edits guarded by direct tests.

Adversaries try to break the change. **Only findings proven by an executable run survive.** Report findings without silently applying fixes unless asked.

## Procedure

1. **State intent:** Restate the goal from the request, commits, `product-design.md` (if present), and PR description.
2. **Fan out isolated adversaries:**
   - Commit the diff to `HEAD`, then dispatch `1–3` adversarial `review` delegates per [Agent Dispatch](../../../agent-dispatch/SKILL.md) in `isolation: "worktree"`. Use the 3-vendor panel for multi-model review.
   - Send this brief: *"Break this change. Prove every finding with an executable command, failing test, or repro script against real code. Report title, exact command, observed output, and expected output per intent. Omit style preferences, speculative risks, and unrun claims. Zero findings is valid."*
3. **Rerun and filter:**
   - Rerun every reported command yourself against the real tree.
   - Keep a finding only if your rerun reproduces the failure and violates stated intent. Merge duplicate root causes.
   - Drop unverified claims and record dropped counts with brief reasons.

## Output Format

Return **Intent**, **Verified Findings** (command, output, violated intent, discoverer—or `"No verified findings"`), and **Dropped** (count and reason per reviewer).
