# Product Design: {{TITLE}}

- Mode: {{Startup | Builder}}
- Status: Draft | Agreed
- Date: {{YYYY-MM-DD}}

<!-- Match the user's language. Write simply, coherently, and concisely in plain human language—no unnecessary jargon or internal workflow terms. Remove optional fields and comments on save. -->

## Glossary

| Term | Definition |
| --- | --- |
| {{Only unavoidable domain term or abbreviation used below}} | {{One plain sentence explaining what it means here—no jargon}} |

## Problem & Goal

{{Explain in plain words who runs into the problem, what triggers it, what fails today, how they work around it, and why fixing it beats doing nothing or existing alternatives.}}

- **Context & Evidence (optional):** {{Key current behavior, cited historical records, labeled `Inference:` items, and what the record does not answer—written plainly.}}
- **Constraints (optional):** {{Time, resource, platform, or business limits.}}

## Solution Design

**Solution:** {{Explain the chosen approach in plain words: what changes for the user, why it solves the goal, key tradeoffs, and any complexity kept on purpose (or mark Pending if unresolved).}}

**How It Works:** {{Number the end-to-end steps in plain language: trigger, actor, action, system response, handoffs, failure and recovery paths, and observable outcome. Link SC<n> and F<n> IDs.}}

**Scope & Non-Goals:**
- **In scope (v1):** {{Initial audience, smallest coherent outcome, and included F<n> IDs}}
- **Removed or simplified (optional):** {{Existing behavior deleted, merged, or replaced by smart defaults}}
- **Out of scope:** {{Explicit deferrals with brief reasons}}

**Assumptions and Limits:** {{Current premises, material assumptions, limits, and open TBD product decisions with validation steps or recommended defaults (or None).}}

**Next Action:** {{One concrete action and its observable result (for example: build a throwaway prototype for X, validate assumption Y, or start implementation).}}

### Success Criteria

| ID | Desired Outcome and Pass Condition | Measurement Context and Method |
| --- | --- | --- |
| SC1 | {{External proof: Builder observable demo or task completion; Startup metric (numerator/denominator), baseline, target, and units (mark unknowns TBD)}} | {{Eligible population, time window, verification method, and guardrails}} |

## Requirements

<!-- Repeat Features with stable IDs. Follow [Specify Features by Example](../references/playbooks/product-design.md#specify-features-by-example) for User Story order, rule coverage, boundaries, exceptions, and examples. -->

### Feature 1 — {{Capability Name}}

#### User Story

> To {{achieve a specific value or behavioral outcome}},
> as a {{specific role}},
> I want to {{use or do a specific capability}}.

- **Related Success Criteria:** {{Defined SC IDs.}}
- **Boundaries and Dependencies (optional):** {{Limits or prerequisites for this Feature.}}

#### Rules

- **F1-AC1:** {{State the condition, actor, and required behavior in plain words. State exceptions separately. Give units and inclusive/exclusive bounds where relevant.}}

#### Key Examples

<!-- Default to the 5-column table below. Switch to a Decision Table for multi-factor rule matrices or inline Given/When/Then for multi-step stateful flows; keep F<n>-E<m> IDs and never duplicate one example across formats. -->

| Example | Related Rule | Given: Context / Input | When: Action / Event | Then: Expected Outcome |
| --- | --- | --- | --- | --- |
| F1-E1: {{Scenario name}} | F1-AC1 | {{Concrete, realistic data and state}} | {{User or business action}} | {{Observable outcome}} |
| F1-E2: {{Boundary (pass)}} | F1-AC1 | {{Facts at the accepted limit (for example, 9 -> 10)}} | {{User or business action}} | {{Accepted observable outcome}} |
| F1-E3: {{Boundary or rejection}} | F1-AC1 | {{Facts over the limit or invalid (for example, 10 -> 11)}} | {{User or business action}} | {{Rejected outcome and what stays unchanged}} |
