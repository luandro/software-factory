# 04 Classifier router

The classifier gives every issue a type, which sets how much automation is allowed, a priority, which sets when it runs and what it may spend, and a size, which picks the flow it takes. All three come from rules wherever facts allow.

## Responsibility

- **Owns:** type, priority, size (S, M or L), whether the priority is evidence-based, and the initial obligations (for example "security review required").
- **Does not own:** queue order (pool) or any decision about how to build.

## When it runs

As soon as an issue enters the pool, before it is ordered. Rules take seconds, so a new issue is never ordered without a priority. It runs again when a person changes a label or new evidence arrives; a re-run may only raise priority unless a person lowers it.

## Inputs

Source and labels; stack traces; Sentry counts (users affected per hour, events, first-seen release); paths touched by the suspected cause; the repository profile's protected paths and module map; clairic's extracted fields (component, error class, affected files, each with a confidence); clef's answers to narrow questions (size, risk, touches a protected area), each with a probability; human labels.

## Decision rules

The table is walked as described in [part 12](12-policy-file.md): once for type and once for priority, and for each the first row that sets it wins. A row that sets both (C1, C4, C5, C7) counts for both. Rows are listed in walking order: C7 comes before C4 so a dependency patch found by the maintenance cron is typed as a dependency, and the catch-all C6 comes last, so it covers only whichever of type or priority no other row set. Obligation rows (C8, and the page in C1) add to the issue's sticky set whenever they match, whatever row decides type and priority. Size is a third walk, over the size table below.

| Id | If | Then |
| --- | --- | --- |
| C1 | Breach or leaked secret | Security incident, P0 (emergency), page a person ([part 16](16-security-track.md)) |
| C2 | Sentry: 20 or more users affected per hour, and the error is reproduced or the owner's label confirms it | P1 (users affected now), evidence-based |
| C3 | Stack trace or reproducible broken behaviour | Type bug |
| C7 | Dependency patch with a fixed version available | Type dependency, P2; P1 if the advisory is high severity |
| C4 | Found by the maintenance cron | Type maintenance, P3 (whenever capacity is spare) |
| C5 | A person asks for new behaviour | Type feature, P2 (normal) |
| C8 | Suspected cause touches a protected path | Add obligation: specialist review |
| C6 | No other row sets the type or the priority | Apply the C6 mapping (part 04) to the model's proposal; never evidence-based |

**C6 mapping.** When C6 applies, a cheap model proposes the missing type or priority with a probability and its reasons. The proposal is a fact, not the decision; this rule decides, and the ledger records C6 with the proposal and its probability:

1. If the proposal's probability is at or above the confidence floor (0.7) and it is not P0, the proposed value is taken. P0 comes only from C1, the security track ([part 16](16-security-track.md), SE1) or a person.
2. Otherwise the cautious default is taken: type feature for an item a person wrote, bug for a machine item; priority P2. The owner gets one question in the next digest to confirm or relabel.
3. Rule minimums still apply, and a C6 priority is never evidence-based, so it never unlocks the urgent reserve.

**Priority meanings shown to people:** P0 emergency (outage or breach), P1 users affected now, P2 normal, P3 whenever capacity is spare.

## Size rules

Size picks the flow (spec.md, Tiered flows): small work gets a direct spec and the cheapest qualified route, medium adds dependencies and owner approval for features, large is split by a senior. Size is an output of this router, decided by rules from facts; clef's size answer is one of those facts, never the decision.

| Size | Criteria |
| --- | --- |
| **S** Small | All of: one module; estimated diff of at most 150 changed lines; no protected path, public API, schema or data migration, or new dependency |
| **M** Medium | Any of: 2 or 3 modules, a new dependency, an estimate over 150 changed lines; and no Large criterion |
| **L** Large | Any of: more than 3 modules, a protected path, public API, schema or data migration, or security-class work |

| Id | If | Then |
| --- | --- | --- |
| SZ1 | Any Large criterion holds | Size L |
| SZ2 | Any Medium criterion holds | Size M |
| SZ3 | Neither of the rows above matched: one module, within 150 changed lines, nothing protected, no new dependency | Size S |

The module counts (1 and 3) and the confidence floor (0.7) are starting defaults in the policy file's `[size]` section, tuned by the owner. Small's line limit is `small_max_lines` (150). It does not follow the autopilot diff limit, which is higher behind a release gate ([part 09](09-merge-router-and-queue.md#release-gate)).

Facts come from clairic (affected files, mapped to modules through the repository profile), clef (estimated size, touches a protected area) and scripts (protected-path match). **Low confidence is a missing fact:** a fact that is missing, or whose clef probability is below the confidence floor (0.7 by default), is read with its more cautious value (more modules, more lines, protected touched). So uncertainty moves an issue up a size, never down. A person may relabel the size; the change is recorded as theirs. The planner may also find a task larger than its size and split it ([part 06](06-planner-router.md), P5).

**Where size is used.** Size picks the flow in spec.md's Tiered flows, through these rows and inputs:

- Spec loop ([part 05](05-spec-loop.md)): size sets the tier that writes the spec; for L a senior-tier model also proposes how to split the scope.
- Planner ([part 06](06-planner-router.md)): size S is one task in one lane (P1); for L the plan is drafted by a senior-tier model and the rows still decide.
- Build ([part 07](07-build-loop-and-checks.md)): size L starts at the frontier tier (B4).
- Review ([part 08](08-review-loop.md)): size sets the general reviewer's starting rung (R1).

Merge does not read size; it reads type, protected paths and the actual diff.

## Behaviour

1. Gather missing facts with scripts (Sentry API, git blame of top frames).
2. Walk the classification table once for type and once for priority, then the size table; record the deciding row for each output and every obligation added.
3. If C6 applies, ask a cheap model for a proposal with a probability and reasons, record it as `proposed_by: model`, and decide with the C6 mapping.
4. Human labels override type and size and may lower or raise priority. The owner's evidence-based label grants evidence-based status, so a real urgent issue Sentry cannot see (for example a user's email) can use the reserve. Every override is recorded with who did it.

## Outputs

`classify.done` with type, priority, size, `evidence_based`, the deciding row for each, and obligations added.

## Who does the work

Rules and scripts decide. clairic and clef gather facts with a confidence or probability; they never choose the type, priority, size or risk. A cheap model writes C6 proposals, which rule minimums still bound.

## People

Only C1 and the security track (SE1, SE5 in part 16) page a person. Everything else is visible in the digest; a person can relabel at any time.

## Never

- Lower a priority a rule set, unless a person does it.
- Mark a model-proposed priority as evidence-based.
- Remove an obligation once added.

## Failure and recovery

Sentry or git unavailable: classify with what is known, mark facts as missing, and re-run when they arrive. A C6 model failure leaves the issue at P2 bug or feature by source, not evidence-based.

## Dials

Thresholds (20 users per hour); type rules; size thresholds (modules, changed lines) and the confidence floor (0.7); which types run on autopilot, shadow or manual per repository; protected paths.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| CL1 | 140 users per hour with a stack trace, reproduced | Bug, P1, evidence-based (C2, C3) |
| CL12 | 140 users per hour, not reproduced and no owner label | Bug by C3; priority by C6, not evidence-based; the owner is asked at once |
| CL2 | Cron finding | Maintenance, P3 (C4) |
| CL3 | Vague human request with no match | C6 proposal, not evidence-based |
| CL4 | Model proposes P1 at 0.8 for a vague request | P1 by C6, not evidence-based; frontier reserve still denied |
| CL5 | Person adds label priority: low to a C2 issue | Lowered, recorded as their decision |
| CL6 | Cause in src/auth | Obligation "specialist review" added |
| CL7 | One-file bug, about 20 lines, nothing protected, clef says small at 0.9 | Size S (SZ3) |
| CL8 | Same bug, clef says small at 0.55 | Lines read as over 150: size M (SZ2) |
| CL9 | Feature touching src/auth | Size L (SZ1) |
| CL10 | Model proposes bug, P1 at 0.5 for a machine item | Cautious default by C6: bug, P2; owner asked in the digest |
| CL11 | Model proposes P0 at 0.95 | Not taken; cautious default P2 by C6; owner asked |

## Decisions

- The owner may grant evidence-based status by label; it is recorded as the owner's decision and draws on the reserve.
- P1 threshold for guia-la: 20 affected users per hour.
- The classifier owns size: the size table above is the only place the S, M and L criteria are defined. The numbers they use live in the policy file's `[size]` section ([part 12](12-policy-file.md)); index.html shows a copy generated from this file.
