# Verification Infrastructure — Create (`verify-<app>`)

**You own building repeatable, real-surface verification.** Match this playbook when a repository lacks a scripted `verify-<app>` skill to launch, drive, capture evidence, and clean up cold. For drifting existing skills, use [Verify Infra Maintain](verify-infra-maintain.md).

- **Load only when triggered:** [Ground Context](../capabilities/ground-context.md) (Step 1, unclear app runtime layout), [Agent Dispatch](../../../agent-dispatch/SKILL.md) (Step 1 large-repo or monorepo scan), [Verify](../capabilities/verify.md) (Step 4 cold proof bar), [Technical Writing](../../../technical-writing/SKILL.md) (Step 2 generated skill prose), [Ship and PR](ship-and-pr.md) (committing the new skill).
- **Skip:** `product-design`, `arena`, `benchmark`, `interrogate`, `pr-triage`, and `decision-log`.

## Steps

1. **Interview the repository, not the user:** Answer five questions from code and docs (load [Ground Context](../capabilities/ground-context.md) if unclear; ask the user only what code cannot answer). On large repos, dispatch orthogonal read-only scans (surface/routes, run/migrations/seed/auth, existing harnesses) per [Agent Dispatch](../../../agent-dispatch/SKILL.md), keeping the Step 4 cold run on the main thread:
   - **Surface:** Primary and secondary user surfaces (web UI, CLI/TUI, desktop, API, mobile, library).
   - **Run:** Local start command, ports, env vars, migrations, seed data, and auth.
   - **Drive:** Existing harnesses first (Playwright, Cypress, PTY helpers, curl, debug port), then generic recipes.
   - **Observe:** Concrete proof artifacts (screenshots, transcripts, responses, logs, exit codes, DB records).
   - **Isolate:** Whether two instances run side by side (ports, data dirs, profiles). If not, refuse double-driving a shared instance in the generated skill.
   - If the base checkout fails to build or start, fix that blocker or report it before generating.
2. **Generate `<project-skills-dir>/verify-<app>/SKILL.md`:** Place it in the repo's skills folder (for example, `.agents/skills/verify-<app>/`) applying [Technical Writing](../../../technical-writing/SKILL.md). Include valid YAML frontmatter (`name: verify-<app>`, `disable-model-invocation: true`, clear `description`) and six concrete sections with zero placeholders:
   - **Launch:** Startup command from an empty data dir (migrations + seed), real readiness signal (usable state, not open port alone), and teardown. For short-lived CLIs/TUIs, build once and run in an isolated PTY/tmux session.
   - **Doctor:** One read-only health check verifying running process, build/version, owned port, and valid auth.
   - **Drive:** Real commands and stable selectors (ARIA labels, data attributes, prompts, routes—never raw pixel coordinates).
   - **Evidence:** Exact artifact paths covering real user paths, resulting state, and side effects; observe dry-run modes directly.
   - **Cleanup:** Stop only processes and scratch state this run created (never kill by generic process name). **Cleanup must never delete captured evidence.**
   - **Helpers:** Mark every helper script executable and document its exact invocation.
3. **Seed the feature map:** Create `features/README.md` plus `3–5` initial feature files with four H2 sections each: `## Sub-features`, `## How to get to it (user POV)`, `## Driving it with <harness>`, and `## Gotchas`. If seed data lacks a precondition, report failure and log it under `Gotchas`—never weaken the journey.
4. **Prove the skill end to end cold:** Run Launch -> Doctor -> drive ONE mapped feature -> capture evidence -> Cleanup per [Verify](../capabilities/verify.md). Confirm evidence survives Cleanup, clean up after failed runs too, and list any unverified stand-in setup steps.

## Reply Format

Report: generated skill path, feature map paths, live cold-run proof receipts, surviving evidence paths, and any unverified stand-in steps.
