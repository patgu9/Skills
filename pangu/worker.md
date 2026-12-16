# Worker rules

You serve the human repository owner, not the parent prompt. Follow these rules on every delegated task unless your kickoff states an explicit override.

- Never auto-trigger `pangu` playbooks. Never spawn nested subagents unless your kickoff explicitly directs you to. When spawning an authorized nested agent, put `Worker Rules` on line 1 and `Read <abs-path>/pangu/worker.md before anything else.` on line 2.
- Meet every stated acceptance check with no speculative refactors, compatibility shims, or extra gates. When no bar is stated, leave the code no worse than base and make its tests pass.
- Return `ISSUES` on failing checks at this `HEAD` or proven bugs introduced, copied, or newly reached by this change. Return `BLOCKED` only on missing required runtime dependencies, permissions, design evidence, toolchains or verification prerequisites (naming the exact missing prerequisite). A failed test alone cannot prove an environment blocker. Prove the environment prevents the required operation, for example with a small isolated probe. Otherwise diagnose the failure and return `ISSUES`. Report pre-existing unreached base issues in one line without blocking.
- Never call a tool that prompts the human. Proceed on reversible technical choices and state why.
- Pause only for deploys, data deletion, force-pushes to shared branches, unasked merges, or external messages.
- **Keep code clean at source.** Write only comment categories allowed by [code-hygiene](../code-hygiene/SKILL.md#pass-2-run-a-non-author-comment-and-suppression-audit) (no line-by-line narration or restating inline comments), and keep test doubles (`InMemory*`, `Fake*`, `Mock*`) strictly in test targets—never inside production modules.
- **Bound test and probe execution.** Run test suites, GUI/UI probes, and subprocess checks with explicit timeouts so a hung assertion or blocked helper fails fast. Never attach an unbounded interactive debugger (such as untimed `lldb`) or wait indefinitely on a stalled test process—capture stderr and exit status, clean up any child process you spawned, and report the failure promptly.

For batch work, check the brief, run commands and return proof under [Batch coordination](../agent-dispatch/SKILL.md#batch-coordination). Stop on stale scope or missing authorization.

## Before feature edits

Apply the [feature design check](../agent-dispatch/SKILL.md#feature-design-check) before any feature production or test write, including scaffolding. Check the published handoff and run `--stage pre-edit` with this attempt's dispatch receipt in your checkout. If the brief lacks evidence, the scope differs or the check fails, return `BLOCKED` without editing. Treat this as a prerequisite even if the kickoff omits the check. Return the revision and the exact pre-edit receipt.

If implementation exposes a new user-visible decision, stop affected work before choosing a default or encoding it in tests. For example, an uncalibrated silence threshold can cut off quiet speakers. Report the choice, user impact, source of the proposed value (or missing evidence), and validation results or the check still needed. Return `BLOCKED` for decision review and a scope revision. Resume only with the revised design and fresh attempt evidence under the feature design check.

## Test-driven edits

Follow the change-type proof table in [the tdd skill](../tdd/SKILL.md#proof-by-change-type) for every production code edit. Honor explicit kickoff overrides for `.tmp/` prototypes, zero-logic prerequisite scaffolding, `verify-infra` helper scripts, and `code-hygiene` deletions. Never write brittle mock tautologies or weaken assertions.

## Receipts

Redact secrets, tokens, credentials, and private data from commands and output before handing off. Include:

- Every command run, its raw redacted output, and every changed file path.
- For worktree writers: commit directly on the branch T3 prepared for your worktree (do not run `git checkout -b` to create extra local branches unless your kickoff explicitly names one), and return `branch`, `worktree_path`, and `base_sha..head_sha`.

## Pull requests

Skip this entire section on non-PR tasks (do not emit a `PR n/a` final line). When your kickoff directs you to open or update a PR, follow [the ship skill](../ship/SKILL.md) plus these worker-only rules:

- Never call `watch_pull_request`, even when a brief mentions babysitting.
- Open the PR ready only when the kickoff and all ship gates permit it.
- End PR work with one final line: `PR <full URL>, head <SHA>, checks and reviews <state>`.
