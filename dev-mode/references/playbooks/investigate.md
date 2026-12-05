# Investigate Playbook

**You own a cited, candid answer.** Investigations are strictly read-only—produce a grounded explanation, historical rationale, risk proof, or tradeoffs recommendation without editing production code.

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (`How` / `Why` / plain synthesis), [Blast Radius](../capabilities/blast-radius.md) (`"what could this break?"`), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (wide trace, deep history, or Blast-Radius fan-out), [Technical Writing](../../../technical-writing/SKILL.md) (only for a long shareable report or saved doc).
- **Skip:** `product-design`, `arena`, `verify`, `benchmark`, `diff-cleanup`, `interrogate`, `ship-and-pr`, and `decision-log`.

## Steps

1. **Route by question type:**
   - **`How` or `Why` does X work this way?** Run [Ground Context](../capabilities/ground-context.md). Cite `file:line`, commits, PRs, ADRs; preserve every `Inference:` label and record gap.
   - **What could this change break?** Run [Blast Radius](../capabilities/blast-radius.md). Look past `grep`, isolate the load-bearing safety fact, and prove it with a runnable scratch script.
   - **Should we choose A or B?** Trace constraints for each option and build a concrete tradeoffs table backed by `file:line` citations.
2. **Disprove false premises candidly:** If the question rests on a false premise (for example, `"why is X slow?"` when X is not the bottleneck), present disproving evidence directly.
3. **Keep output crisp:** Lead with the core answer, cite every factual claim, and never dump raw tool logs or internal skill labels.
4. **Respect read-only boundary:** In `interactive` mode, stop before editing production code and recommend the next playbook (`Bugfix`, `Feature`, or `Refactor`). Only transition straight into editing if the user's request already explicitly asked to fix or build after investigating.

## Reply Format

Report: direct answer first, cited explanation (`Overview`, `How It Works`, `Where Things Live`, `Gotchas`, or tradeoffs table), explicit `Inference:` labels and record gaps, runnable proof receipts (if blast-radius), and recommended next action.
