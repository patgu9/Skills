---
name: product-design
description: "Turn an idea or request into an example-driven product contract (doc/<slug>/product-design.md) with SC<n>, F<n>-AC<m>, and F<n>-E<m> IDs. Use /product-design or route from pangu."
disable-model-invocation: true
---

# Product design

Write a plain-language, example-driven product contract at `doc/<slug>/product-design.md` before planning, architecture, or implementation. Never create separate question or review files, and never inline a prototype or implementation details (file trees, DB schemas, struct layouts, internal APIs, or styling internals).

## When to run and status values

Before choosing a route, search `doc/*/product-design.md` for the affected screens, behaviors and interfaces. Check status, acceptance IDs and non-goals. Record one decision for the current scope. Explicit design requests and contract changes take priority over reuse.

- **REUSE** an accepted, committed contract when it already specifies all requested behavior. Cite the path, commit and covering IDs. Verify readiness and session eligibility below. Use this route for implementation of settled requirements, even for a new UI. A related page alone does not prove coverage.
- **RUN** when changing an existing contract, extending its screens or workflows, or crossing its non-goals. [Update only affected IDs](#update-an-existing-contract). Also run on an explicit request for design or revision.
- For uncovered work, **RUN** for any condition below. If no exemption fits, resolve the uncertainty before proceeding.

1. **Explicit request.** The user invokes `/product-design` or asks for a PRD, product spec, or product-direction exploration.
2. **Open product direction or v1 scope.** The user states a problem, idea, or greenfield/major user-facing goal—including building a new end-user app or platform shell modeled on a reference product (even when phrased as a direct "build X for me" request)—where *whether to build*, *which user journey to adopt*, *v1 boundaries*, or *success criteria* are genuinely open.
3. **Hard-to-reverse policy, multi-step UX, or public contract.** The change introduces or alters billing, quotas, pricing, SLAs, permissions/privacy/consent boundaries (such as microphone/screen capture, global hotkeys, cloud API data egress, or credential storage), multi-step interactive user journeys (e.g., 4+ states or user-facing recovery paths), or breaking/public external APIs with external consumers where wrong defaults are costly to reverse.
4. **New user behavior.** A new user-facing capability, control, interaction, default, recovery path or changed user workflow, including CLI and configuration behavior. A clear request or a reversible implementation still needs a product decision.

When condition 2 or 3 triggers in `interactive` mode on a direct build request, run at least one concise alignment round (1–3 focused decisions with recommended defaults covering v1 boundaries and permission/privacy/UX policy) before entering `architect`, unless the user explicitly opts out or runs [autopilot](../pangu/playbooks/autopilot.md).

**EXEMPT** only if none of conditions 1–4 applies and no contract changes. Cite the exact label and explain why it fits. Continue to [architect](../architect/SKILL.md).

- **Directed engineering feature.** Internal capability with a settled engineering goal and no change to user behavior.
- **Small, non-interactive, or already-covered change.** Maintenance such as a copy correction, performance improvement, pure refactor or restoration of specified behavior without a new product decision. Use `REUSE` for a feature covered by a committed contract.

**Lightweight RUN.** For a small, directed change triggered only by condition 4, or a similarly bounded update to an existing screen, use a short contract or update the existing one in place. Capture the user flow, defaults, failure and recovery, and one testable example per affected acceptance rule with a `Pre-ship` outcome. Keep stable IDs. For this path, skip the three-way comparison and unused template sections. Keep the [readiness, confirmation and commit steps](#save-gate-and-hand-off). Conditions 1–3 take precedence. Revisit the decision on [scope changes](../agent-dispatch/SKILL.md#feature-design-check).

| Status | Meaning and downstream rule |
| --- | --- |
| `Draft` | Open or pending empirical experiment. Never settled for `architect`. |
| `Agreed` | Confirmed by user in `interactive` mode. Accepted downstream. |
| `Assumed (unattended)` | Auto-passed in `unattended` mode with `Assumed default (TBD):` tags. Accepted during active unattended runs. In a later interactive session, review defaults under *Update an existing contract* and promote to `Agreed`. |
| Legacy approved | Prior explicit user approval recorded in git history. Accepted downstream (treat `SC<n>` rows without `Check window` as `Pre-ship` until classified). |

Load [reframe](../reframe/SKILL.md), [sharpen](../sharpen/SKILL.md), [in-your-own-words](../in-your-own-words/SKILL.md), [how](../how/SKILL.md), [why](../why/SKILL.md), or [recall](../recall/SKILL.md) on demand when problem terms or history are unclear.

## Core decision gates

Apply these three gates before drafting `F<n>` specs. See [discovery-methods.md](references/discovery-methods.md) for worked examples.

### 1. Pick product mode and session mode

Keep **product mode** separate from **session mode**:

- **Product mode (`Startup` or `Builder`).** Pick `Startup` for external users or internal team adoption: require observed pain, workaround, switching friction, and measurable outcome targets with guardrails. Mark unobserved scenarios hypothetical and log the missing observation as the riskiest assumption. Pick `Builder` for personal tools, demos, learning, or open-source exploration: accept personal utility or a working demo, and never demand market sizing, revenue models, or customer interviews.
- **Session mode (`interactive` or `unattended`).** Default to `interactive` unless the user requests unattended work or authorizes a [continuous autopilot run](../pangu/playbooks/autopilot.md#frame-the-run). Carry the run's mode into each phase. In `interactive` mode, direction alignment and final contract confirmation are explicit user checkpoints overriding `pangu`'s proceed-without-asking default. In `unattended` mode, auto-pass after saving and pause only for irreversible security, billing, privacy, or public-contract commitments.

### 2. Clarify before guessing

Exhaust repo docs, code, git history, and prior turns via read-only lookup before asking anything.

For complex UI, settle the task flow before offering layout or control options. Ask about gaps one decision at a time. Which task belongs on each page? Where can users only see status, and where can they edit it? What is active now, what is saved for next time, and when does an override end? Walk through a first-time user's shortest successful path and recovery from a likely mistake. Turn both paths into acceptance examples.

For each proposed default, describe a real end-user task, what the user will observe, the tradeoff if the value is too high or too low (or either option is chosen), and how the user can recover. Include this in the question and contract, or in the unattended assumption. For example, a speaker pauses mid-sentence. A short cutoff can send an incomplete message. A long cutoff delays replies. Explain whether the speaker can cancel or retry. Ask about the desired outcome. Leave engineering-only tuning to measurements and tests.

- **Interactive mode.** Ask 1 focused question by default (at most 3 independent questions per turn), with **one decision per question** (never bundle orthogonal choices into one option set). Give realistic options, state discovered repo constraints and tradeoffs (license gates, safety/build invariants, scope jumps) on **every** option rather than only on the recommended one, and mark one recommended default with reason. Probe ambiguous boundaries with concrete counterexamples. Apply confirmed answers directly, keep skipped or unknown values as `TBD` (never treat silence or recommendations as confirmation), and reopen dependent items if a prior decision reverses (logging superseded choices in [decision-log](../decision-log/SKILL.md) when active). If the user picks an option that breaks hard repo invariants or expands v1 into a multi-phase build, **push back before drafting `F<n>` rules** with the concrete constraint and a phased or feasibility-`prototype` alternative rather than burying a caveat after writing the spec.
- **Unattended mode.** Pick the recommended default for every reversible open item, tag it `Assumed default (TBD): <value>, <reason>` under **Assumptions and limits**, and log it in [decision-log](../decision-log/SKILL.md) when active.
- **Never invent policy.** Never bake unconfirmed business limits, timeouts, capacities, SLAs, or metrics into `F<n>-AC<m>`, `F<n>-E<m>`, or `SC<n>` as settled rules. In `interactive` mode, either confirm policy bounds before drafting, or mark every proposed value inline as `Proposed default (TBD):` and mirror **every** marked item in **Assumptions and limits** and your confirmation reply (treating each `Proposed default (TBD):` as a blocking functional `TBD` until confirmed or cut). In `unattended` mode, tag them `Assumed default (TBD):`. Never assume or invent telemetry pipelines the repo does not have: verify existing instrumentation first and mark unconfirmed `Post-launch` baselines, targets, guardrails, or missing telemetry as `TBD`.

### 3. Compare three approaches and confirm direction

When delivery affects adoption, compare what users must download, install, update and remove. Include a viable native or bundled option alongside a separate runtime when available. Treat performance or quality advantages as hypotheses until [the exact candidate is measured](../pangu/playbooks/prototype.md#observe-real-outputs).

Compare three realistic options in discussion before drafting `F<n>` rules (reject strawmen): **1. Status quo**, **2. Minimal-change**, and **3. Cleanest standard**. Compare them on user journey, value, effort (`S`, `M`, `L`, `XL`), and risk (`Low`, `Medium`, `High`). Confirm direction and v1 scope in `interactive` mode (or pick and log the recommended option in `unattended` mode). Stop without drafting specs if **Status quo** wins. Omit the comparison table and rejected approaches from `product-design.md`, keeping only the chosen approach under **Recommendation** (use **Value over alternatives** only for external alternatives and the status quo).

## Draft the product contract

Follow [Task branch isolation](../pangu/SKILL.md#task-branch-isolation) before writing `doc/<slug>/product-design.md` to disk (never create or leave untracked drafts on trunk). Draft `doc/<slug>/product-design.md` from [the design doc template](assets/design-doc-template.md), removing all HTML comments and unused optional fields:

- Set `- Status:` to `Draft`, `Agreed`, or `Assumed (unattended)`.
- For a shared library or developer tool, treat the caller as the user and include a usage example or README snippet.
- Keep **Glossary** minimal with only unavoidable domain terms.
- Anchor **Problem statement** in a concrete event (actor, trigger, obstacle, workaround, consequence), never restating a proposed feature as the problem. Distinguish direct observation, reported experience, stated intent, `Inference:`, and hypothetical claims under **Evidence**.
- State v1 inclusions, removals, deferrals, removed or deferred IDs, and non-goals under **Scope**.
- Write **How it works** as numbered steps from trigger to observable result, including failure and recovery paths and linked `SC<n>` and `F<n>` IDs.
- Record resolved choices, unresolved `TBD`s, `Proposed default (TBD):` (`interactive` draft) or `Assumed default (TBD):` (`unattended`) entries, and the riskiest assumption plus validation plan under **Assumptions and limits**. Keep transient next-step instructions in your handoff reply, not in the file.
- Tag every `SC<n>` row's **Check window** as `Pre-ship` or `Post-launch`. Use `Pre-ship` for demos, task checks, instrumentation hooks, and local latency or error guardrails checked by [verify](../verify/SKILL.md). Use `Post-launch` for live release metrics: in `Startup` mode specify numerator, denominator, baseline, target, units, population, window, method, and guardrails (or `TBD` for any unknown value or missing telemetry pipeline). In `Builder` mode prefer `Pre-ship` checks.

### Specify features by example

- Assign stable IDs (`SC<n>`, `F<n>`, `F<n>-AC<m>`, `F<n>-E<m>`). Never reuse a deleted ID.
- Declare each promised verification path in the contract using the [Verify manifest's ID formats and Required channels column](../verify/SKILL.md#feature-verification-manifest). Give each path its own observable pass condition.
- Write each **User story** as `To <outcome>, as a <role>, I want to <capability>`, tracing every `F<n>` to an `SC<n>` or explicit constraint.
- State each `F<n>-AC<m>` rule with units and exact inclusive or exclusive bounds (`>`, `>=`, `<=`), putting exceptions in separate clauses.
- Cover every `F<n>-AC<m>` with concrete `F<n>-E<m>` examples for normal cases, recovery, and both sides of every boundary (accepted boundary value and rejected next value with unchanged state).
- Pick one example format per feature without duplication, keeping explicit `F<n>-E<m>` and `F<n>-AC<m>` IDs (5-column table, Decision Table, or inline `Given`, `When`, `Then` blocks). Add a state transition table when a state machine has 4 or more states.
- For non-deterministic AI outputs, specify representative inputs, unacceptable outputs, and observable user fallbacks without inventing unmeasured accuracy targets.

## Save, gate, and hand off

Do not run a cross-vendor document audit on `product-design.md`.

Apply readiness, confirmation and routing per phase. In a mixed contract, map IDs to phases. Keep the overall status and record each phase decision on its own line.

```md
- Status: Agreed
- Phase status: P1 = Agreed
- Phase status: P2 = Draft
```

Set `product_design.phase` to the exact phase ID for the [feature design check](../agent-dispatch/SKILL.md#feature-design-check). Both statuses must allow work in the current session. Global `Agreed` alone cannot approve a phase. P1 may proceed while P2 runs a throwaway experiment if P1 can be built and verified independently. Hold dependent work. To promote P2, [update the contract](#update-an-existing-contract) with the evidence and decision.

1. **Edit prose.** Clean with [technical-writing](../technical-writing/SKILL.md) and [unslop](../unslop/SKILL.md), keeping template headings, IDs, exact bounds, citations, `Inference:`, `TBD`, `Proposed default (TBD):`, and `Assumed default (TBD):` intact.
2. **Run the readiness gate.**
   - Non-blocking `TBD`s (such as unknown `Post-launch` baselines) may pass downstream.
   - Blocking functional `TBD`s (missing bounds, limits, state rules, `Proposed default (TBD):` items, or public contracts in `F<n>-AC<m>`, `F<n>-E<m>`, or `Pre-ship` `SC<n>`) must be resolved or cut from v1 (`interactive`) or given `Assumed default (TBD):` defaults (`unattended`).
   - If an empirical experiment is needed, keep the affected scope `Draft`, skip step 3 and route to [prototype](../pangu/playbooks/prototype.md) in step 5. After `inconclusive` or `no executable fork`, keep that scope `Draft` and stop to rescope.
3. **Confirm or auto-pass.** Once readiness passes, set the relevant contract or phase status to `Agreed` after user confirmation (`interactive`), or auto-pass as `Assumed (unattended)` (`unattended`). When pausing at `Draft` to request confirmation in `interactive` mode, commit the `Draft` on the task branch per [Task branch isolation](../pangu/SKILL.md#task-branch-isolation) so trunk stays clean, list every `Proposed default (TBD):` item for confirmation, and state the planned **Next route** using step 5 below (do not default to `architect` when multi-phase scope or an empirical fork applies).
4. **Save and commit.** Save `doc/<slug>/product-design.md` and commit the finalized status to the task branch `HEAD` before any worktree worker or downstream stage starts (reply inline only for a standalone discussion that will not enter implementation).
5. **Route by readiness then caller** (never hand off directly to coding):
   - **Status quo or dropped scope.** Log the non-build decision ([decision-log](../decision-log/SKILL.md) when active) and stop.
   - **Empirical experiment needed.** Keep `Draft` and route to [prototype](../pangu/playbooks/prototype.md) with caller `product-design` and active session mode.
   - **Standalone or design-only request.** Present the handoff summary and stop.
   - **Autopilot run (any PR count).** Return directly to [autopilot](../pangu/playbooks/autopilot.md)'s *Plan and log decisions* step (never route to `multi-phase-plan`).
   - **Multi-phase or multi-PR interactive scope.** Route to [multi-phase-plan](../pangu/playbooks/multi-phase-plan.md) for `doc/<slug>/plan.md` before per-PR `architect` runs.
   - **Single-PR or local implementation.** Hand off to [architect](../architect/SKILL.md).

End with a 5-item handoff summary:

- **Contract:** path or `inline`, commit SHA, `- Status:` and each phase's decision and next gate when phases differ
- **Modes:** product mode and session mode
- **Active IDs:** `F<n>`, `Pre-ship` `SC<n>`, and `Post-launch` `SC<n>`
- **Open assumptions:** non-blocking `TBD`s, `Assumed default (TBD):` entries to carry to [ship](../ship/SKILL.md), and `decisions.tsv` path
- **Next route:** `stop`, `prototype then return`, `autopilot`, `multi-phase-plan`, or `architect`, plus the first step

## Update an existing contract

When requirements change, a later interactive session promotes `Assumed (unattended)` to `Agreed`, or downstream work surfaces a contract gap:

1. Edit `doc/<slug>/product-design.md` in place (git tracks history). Reopen only affected IDs, never reusing removed IDs, and log removed or deferred IDs under **Scope**.
2. Clean edited prose with [technical-writing](../technical-writing/SKILL.md) and [unslop](../unslop/SKILL.md), and log superseded defaults in [decision-log](../decision-log/SKILL.md) when active.
3. Re-run steps 2 through 4 of *Save, gate, and hand off* (readiness gate, confirmation, commit to `HEAD`).
4. Once accepted, re-run [architect](../architect/SKILL.md) on reopened IDs and update `doc/<slug>/plan.md` when present. Pass the [feature design check](../agent-dispatch/SKILL.md#feature-design-check) before dispatch and edits. Start with Red tests under [tdd](../tdd/SKILL.md) before editing production code.

## Working references

| Reference | When to read |
| --- | --- |
| [Discovery and specification methods](references/discovery-methods.md) | Worked examples for problem framing, `SC<n>` tables, 3-approach comparison, counterexamples, and all example formats |
| [Design doc template](assets/design-doc-template.md) | Creating `doc/<slug>/product-design.md` |
