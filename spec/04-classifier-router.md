# 04 Classifier router

The classifier gives every issue a type, which sets how much automation is allowed, and a priority, which sets when it runs and what it may spend. Both come from rules wherever facts allow.

## Responsibility

- **Owns:** type, priority, whether the priority is evidence-based, and the initial obligations (for example "security review required").
- **Does not own:** queue order (pool) or any decision about how to build.

## When it runs

As soon as an issue enters the pool, before it is ordered. Rules take seconds, so a new issue is never ordered without a priority. It runs again when a person changes a label or new evidence arrives; a re-run may only raise priority unless a person lowers it.

## Inputs

Source and labels; stack traces; Sentry counts (users affected per hour, events, first-seen release); paths touched by the suspected cause; the repository profile's protected paths; human labels.

## Decision rules

Type and priority are separate tables; both are walked.

| Id | If | Then |
| --- | --- | --- |
| C1 | Breach or leaked secret | Security incident, P0 (emergency), page a person ([part 16](16-security-track.md)) |
| C2 | Sentry: 20 or more users affected per hour | P1 (users affected now), evidence-based |
| C3 | Stack trace or reproducible broken behaviour | Type bug |
| C4 | Found by the maintenance cron | Type maintenance, P3 (whenever capacity is spare) |
| C5 | A person asks for new behaviour | Type feature, P2 (normal) |
| C6 | No rule matches | A cheap model proposes type and priority with reasons; rule minimums still apply; never evidence-based |
| C7 | Dependency patch with a fixed version available | Type dependency, P2; P1 if the advisory is high severity |
| C8 | Suspected cause touches a protected path | Add obligation: specialist review |

**Priority meanings shown to people:** P0 emergency (outage or breach), P1 users affected now, P2 normal, P3 whenever capacity is spare.

## Behaviour

1. Gather missing facts with scripts (Sentry API, git blame of top frames).
2. Walk both tables; record each matching row.
3. If only C6 matches, ask a cheap model for a proposal with reasons; record it as `proposed_by: model`.
4. Human labels override type and may lower or raise priority. The owner's evidence-based label grants evidence-based status, so a real urgent issue Sentry cannot see (for example a user's email) can use the reserve. Every override is recorded with who did it.

## Outputs

`classify.done` with type, priority, `evidence_based`, matched rules and obligations added.

## Who does the work

Rules and scripts. A cheap model only for C6 proposals.

## People

Only C1 pages a person. Everything else is visible in the digest; a person can relabel at any time.

## Never

- Lower a priority a rule set, unless a person does it.
- Mark a model-proposed priority as evidence-based.
- Remove an obligation once added.

## Failure and recovery

Sentry or git unavailable: classify with what is known, mark facts as missing, and re-run when they arrive. A C6 model failure leaves the issue at P2 bug or feature by source, not evidence-based.

## Dials

Thresholds (20 users per hour); type rules; which types run on autopilot, shadow or manual per repository; protected paths.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| CL1 | 140 users per hour with a stack trace | Bug, P1, evidence-based (C2, C3) |
| CL2 | Cron finding | Maintenance, P3 (C4) |
| CL3 | Vague human request with no match | C6 proposal, not evidence-based |
| CL4 | Model proposes P1 for a vague request | Recorded as P1 proposal; frontier reserve still denied |
| CL5 | Person adds label priority: low to a C2 issue | Lowered, recorded as their decision |
| CL6 | Cause in src/auth | Obligation "specialist review" added |

## Decisions

- The owner may grant evidence-based status by label; it is recorded as the owner's decision and draws on the reserve.
- P1 threshold for guia-la: 20 affected users per hour.
