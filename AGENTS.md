# Repository rules

Run this check locally after every skill or playbook edit (CI wiring is pending while no `.github/workflows/` exists):

```bash
python3 scripts/check_skills.py
```

## Rule enforcement table

Pair every rule with what enforces it. When a correction repeats an unenforced rule, promote it to the highest working level via [correct/SKILL.md](correct/SKILL.md) in the same change. Drop a rule once Level 1 architecture makes the mistake impossible.

| Rule | Enforced by | Level |
| --- | --- | --- |
| Every relative Markdown link and `#heading` anchor must resolve to an existing file and heading | `python3 scripts/check_skills.py --rule links` | 2 (Lint) |
| Every `*/SKILL.md` must have valid YAML frontmatter, double-quoted `description:`, allowed keys, and `name == <parent-dir>` | `python3 scripts/check_skills.py --rule frontmatter` | 2 (Lint) |
| Only `pangu/SKILL.md` may auto-trigger; every other `*/SKILL.md` must set `disable-model-invocation: true` | `python3 scripts/check_skills.py --rule auto-trigger` | 2 (Lint) |
| Every playbook in `pangu/playbooks/*.md` must be listed under `### Playbooks (pick one)` in `pangu/SKILL.md` | `python3 scripts/check_skills.py --rule catalog` | 2 (Lint) |
| Each code-editing playbook must link to task branch isolation and include the verification audit link under `## Report the outcome` | `python3 scripts/check_skills.py --rule playbook-gates` | 2 (Lint) |
| Feature Gates 1–5 stay ordered. Each gate links to its owner, and the architect, worker and verifier link to the dispatch check | `python3 scripts/check_skills.py --rule playbook-gates` and `python3 -B -m unittest discover -s scripts -p 'test_playbook_gates.py'` | 2 / 3 |
| Keep one [Batch coordination](agent-dispatch/SKILL.md#batch-coordination) heading and direct links from Pangu, worker, autopilot, handoff, architect, verify, decision-log, ship and TDD | `python3 scripts/check_skills.py --rule batch-links` and `python3 -B -m unittest discover -s scripts -p 'test_batch_links.py'` | 2 / 3 |
| Batch work shares claims, rejects stale revisions and overlapping writes, serializes heavy commands and keeps open assumptions in draft | [Batch coordination](agent-dispatch/SKILL.md#batch-coordination) and `python3 -B -m unittest discover -s scripts -p 'test_batch*.py'`. Agents must invoke the scripts and audit external receipt references. | 2 / 3 / 4 |
| A feature writer needs current product, architecture and throughput evidence before dispatch and edits | [Feature design check](agent-dispatch/SKILL.md#feature-design-check) and `python3 -B -m unittest discover -s scripts -p 'test_design_gate.py'`. Agents assess scope and run the checker. T3 does not enforce invocation here. | 2 / 3 / 4 |
| Every `git rebase --no-update-refs --onto` command in skills or playbooks must pass `--no-update-refs` so `rebase.updateRefs=true` cannot rewrite trunk | `python3 scripts/check_skills.py --rule rebase-safety` | 2 (Lint) |
| Keep each cross-cutting workflow policy in one anchored owner file and link to it from playbooks instead of restating it inline | Single-owner structure (`judgment call` for short router summaries) | 1 / 4 |
