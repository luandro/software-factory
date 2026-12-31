# 05 Spec loop

The spec loop turns an issue into an approved, testable spec (the WorkSpec) while asking people as little as possible: the code answers first, people answer only what is theirs, and a cold critic checks risky designs.

## Responsibility

- **Owns:** the WorkSpec (goal, scope, out of scope, acceptance tests, risks, decisions), the grill interview, critique, test design, and the ready-for-development state.
- **Does not own:** splitting into tasks (planner), writing code.

## Inputs

The issue and its evidence; the repository's code, docs and rule files; past decisions recorded in the ledger; the issue's type, priority, size and obligations; the repository profile.

## Decision rules

The router picks one activity at a time, in this fixed order. The first row that applies runs; then the table is walked again.

| Id | If | Then |
| --- | --- | --- |
| S1 | A product decision is open and only a person can make it | Ask the person (batched with S3 questions) |
| S2 | Behaviour or constraints are unclear but the code or docs could answer | A cheap read-only agent reads and records answers |
| S3 | Preferences are missing that the code cannot answer | Grill: ask only those questions, each with a recommendation |
| S4 | Reversible design with some uncertainty | EGM Lite: one frontier critic in a fresh session |
| S5 | High risk or irreversible (data migration, public API, security) | Full EGM (two independent critics) and the person's sign-off |
| S6 | Acceptance cannot be tested yet | Design the acceptance tests first; for bugs, a reproducing test |
| S7 | Everything is clear | Write the WorkSpec |

**Size.** Size ([part 04](04-classifier-router.md)) sets who writes the spec, not which rows apply: a mid-tier model for S and M, a senior-tier model for L, which also proposes how to split the scope for the planner. Every row above still applies at every size.

## Behaviour

1. **Ground first.** Every open question is first tried against the code, docs and past decisions (S2). In the PDF example, three of five questions were answered this way.
2. **Grill.** Remaining questions go to the person in one message: numbered, each with a recommendation and why. Answers become `decision.recorded` and are never asked again.
3. **Critique.** The critic sees only the draft WorkSpec and the repository, never the conversation, so it reads cold. Its findings are applied when the repository proves them; otherwise they become questions.
4. **Tests.** Acceptance criteria become executable tests or a pinned verification plan. Bugs need a test that fails on current main.
5. **Approval.** Policy decides who approves: autopilot and shadow types are approved by policy once S7 holds; features, whatever their level, and vulnerabilities need the person's approval.
6. **Binding.** The approved WorkSpec is hashed; any later edit invalidates the approval and everything built on it. The ledger holds the truth; a readable copy is written to `specs/<issue>.md` and lands with the first PR, for people and agents.

## The WorkSpec

| Field | Meaning |
| --- | --- |
| `work_spec_id`, `repo`, `issue` | Identity |
| `issue_revision` | Hash of the issue content the spec was written from ([part 01](01-intake-and-sources.md)) |
| `goal`, `scope`, `out_of_scope` | What changes and what does not |
| `done_when` | Acceptance criteria, each mapped to an executable test or a pinned verification step |
| `expected_paths` | Paths the change is expected to touch; the planner turns them into declared files |
| `risk`, `obligations` | Risk from the classifier's rules and every obligation the issue carries; never lower than the rules set |
| `migration_oracle` | For behaviour-preserving migrations: the check that proves behaviour did not change (characterization tests, golden outputs or differential runs), named before any code |
| `decisions` | Owner answers and defaults applied, each linked to its `decision.recorded` event |
| `spec_hash`, `acceptance_hash` | Hashes the approval binds to |
| `policy_version`, `approver` | The policy it was approved under, and by whom |

Missing `done_when`, a path that maps to no module, a migration without an oracle, or a stale issue revision or policy version blocks planning. An approval binds the spec hash, acceptance hash, issue revision and policy version. A change to any of them invalidates it; a re-plan under the same WorkSpec (new tasks, new base) does not.

**Critics.** A fresh session reduces anchoring but does not prove independence. A critic's harness must show it ran read-only and with only the draft and the repository in its context; if it cannot, the critique is recorded as same-context and does not count toward EGM.

## Outputs

`spec.ground` (answers found), `ask.sent`, `decision.recorded`, `critique.done`, `tests.designed`, `spec.approved` with approver and hash, `spec.invalidated`.

## Who does the work

Cheap read-only agent for grounding; mid model for interviewing and drafting; frontier model for critique; scripts for test scaffolding. For size L the senior-tier writer is Astra 6.3 (`gpt-6.3-astra`, medium effort), the top-tier senior.

## People

S1 and S3 questions; S5 sign-off; approval of manual-type specs. Always one batched message per issue per moment, with context and a recommendation.

## Never

- Guess a product decision or preference.
- Ask what the code or a past decision already answers.
- Start building a feature or a manual-type issue before its spec is approved.
- Let the critic see the conversation it is critiquing.

## Failure and recovery

No answer by the deadline: low-stakes questions take their stated default (recorded as default); blocking questions stay waiting and appear in each digest. More than 3 grill rounds on one issue is a Maestro event that summarizes for the person.

## Dials

Which types need human spec approval; risk triggers for EGM Lite and full EGM; maximum grill rounds (3); default deadline (48 hours).

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| SP1 | Bug with failing reproduction and obvious expectation | S7 directly, no questions |
| SP2 | Feature with 5 open questions, 3 answerable from code | 2 questions in one message |
| SP3 | Question answered last month for this repository | Reused, not asked |
| SP4 | Proposed spec changes a public API | Full EGM and sign-off required |
| SP5 | Approved spec edited afterwards | Approval invalidated; downstream work paused |
| SP6 | Low-stakes question unanswered after 48 hours | Default applied and recorded as default |
| SP7 | Migration spec with no oracle | Planning blocked until the oracle is named |
| SP8 | Plan revised under the same WorkSpec | Approval still valid |
| SP9 | WorkSpec drafted | Has a product part (what must be true for users) and a tech part (shape of the code); the owner approves the product part |
| SP10 | Design question the repository cannot settle | 2 or 3 model families propose and vote blind; the owner gets the winner and the votes, not an open question |

## Decisions

- Specs live in the ledger, with a copy in the repository at `specs/<issue>.md`.
- Only the owner approves specs for now; the product manager role can be granted spec approval in the policy file later.
- Each WorkSpec has a product part, which the owner reviews and the simulated user tests against, and a tech part, which reviewers check (owner, 2026-12-14).
- Before a design question the repository cannot settle reaches the owner, a council of 2 or 3 model families proposes answers and votes blind (owner, 2026-12-14).
