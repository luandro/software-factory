# 03 Issue pool and dispatcher

The pool is one global ordered queue of accepted issues across all repositories; the dispatcher opens one lane per task in that order and guarantees that no two running tasks touch the same files.

## Responsibility

- **Owns:** queue order, priority aging, lane allocation, file claims, and the lane plan file; the Kanban is rendered from state files ([part 19](19-visualizations.md)).
- **Does not own:** setting priority (classifier), splitting work into tasks (planner).

## Inputs

Issues with type and priority; each issue's remaining budget; owner decisions pending; tasks with declared files from the planner; plan quota left in each window and the reserve; host CPU and memory; time each item has waited.

## Ordering rules

These are sort keys for the queue, applied together; they are not a router and pick no action.

| Id | Rule |
| --- | --- |
| Q1 | Higher priority first: P0, P1, P2, P3. |
| Q2 | Within a priority, older first. |
| Q3 | Aging: a waiting item rises one level every 72 hours, never above P1. Aging never raises frontier rights: only evidence-based P0 and P1 use the reserve. |
| Q4 | Preemption is off: a P0 waits only for quota or host capacity, which the reserve keeps available. It can be turned on in the policy file. |
| Q5 | Work already in a lane always finishes its current step before pausing. |

## Dispatch rules

First match wins, walked in the order below each time the dispatcher runs ([part 12](12-policy-file.md)): releases and scope problems first, then the issue's budget and the owner's backlog, then dependencies and overlaps, and only then a new lane.

| Id | If | Then |
| --- | --- | --- |
| D5 | A lane finishes or is paused | Release its claims in the same transaction |
| D4 | A task's build touches files outside its claim | Scope judge vetoes in build ([part 07](07-build-loop-and-checks.md)); claim is not widened silently |
| D6 | The issue's budget is used up, and it is not P0, a security incident, or an evidence-based P1 within its one grace extension ([part 14](14-maestro.md)) | Park the issue and ask once for a budget increase; consider the next eligible item |
| D7 | 5 or more distinct owner decisions are unresolved across all repositories (undelivered asks included), the item will need the owner, and it is not an evidence-based P0 or P1 or a security incident | Defer it before it spends anything; consider the next eligible item; it resumes by itself below 5 |
| D3 | A task depends on another (planner order) | Wait until the dependency is approved in review |
| D2 | The next task's files overlap a running task | Skip it; take the next eligible one; the skipped task keeps its place |
| D1 | The repository is below its lane limit ([part 12](12-policy-file.md); 1 until parallel lanes are earned), an allowed plan window has quota for the task's tier, the host has capacity (about 2 CPU and 4 GB per sandbox), and the task's declared files are unclaimed | Reserve the issue's and the window's allowance ([part 11](11-ledger.md)), open a new lane for the task and claim its files |

## Behaviour

1. The ledger holds queue, claims and lanes; the board and lane plan file are written from it after every change.
2. The Kanban is static and read-only. People change priority with a GitHub label or a chat command; the change is checked against policy and recorded with who made it.
3. Claims are recorded per path or glob; generated and lock files are claimed by the task that changes their source.
4. **Claims cover meaning, not only files.** Besides its paths, each task claims the shared areas it touches, derived from the repository profile's domain rules ([part 18](18-repository-profile-and-context.md)): public interfaces, schemas and migrations, generated outputs, dependency manifests and lock files, configuration and deployment files, shared runtime behaviour, and test infrastructure. Two claims conflict when at least one task writes; reading the same thing is fine.
5. **Unknown means conflict.** A declared path or glob that cannot be resolved against the base, or a touched area the domain rules cannot classify, becomes a wildcard claim that conflicts with every other lane in that repository, so the task runs alone.
6. Before review, the task's actual diff is compared with its claims; an undeclared change is a scope veto (D4), never a silent widening.

## Outputs

`pool.enqueued`, `pool.aged`, `pool.dequeued`, `lane.assigned`, `lane.released`, `claim.granted`, `claim.blocked`, `pool.preempted`.

## Who does the work

Rules only.

## People

Never asked. People may reorder with labels or chat commands; the change is recorded as theirs.

## Never

- Run two tasks with overlapping claims.
- Let aging unlock the frontier reserve.
- Treat the board as state: if board and ledger disagree, the ledger wins and the board is rewritten.

## Failure and recovery

On restart, claims and lanes are rebuilt from the ledger; any lane whose worker is gone is resumed from its checkpoint by Maestro. A claim held past the stuck limit is a Maestro event.

## Dials

Lane limit per repository (1 until parallel lanes are earned); pending owner decisions limit (5); sandbox size (2 CPU, 4 GB); host headroom kept free; aging interval (72 hours) and ceiling (P1); preemption (off).

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| PL1 | P1 arrives behind two P3 items | P1 dispatched first |
| PL2 | Task C shares src/export/ with running task A | C waits; another eligible task runs |
| PL3 | P3 waits 150 hours | Becomes P2 after 72, P1 after 144, no frontier rights |
| PL4 | A person adds the label priority: high | Recorded as their priority change; Kanban shows it on the next render |
| PL5 | Factory restarts with two lanes busy | Claims rebuilt; both lanes resume from checkpoints |
| PL6 | Two tasks touch different files but both edit package.json dependencies | Conflict on the dependency manifest; second task waits |
| PL7 | A task declares a glob that matches nothing on base | Wildcard claim; the task runs alone in its repository |
| PL8 | Two lanes of one evidence-based P1 reach the end of its budget at the same moment | One reservation succeeds; the other parks; only one grace extension is recorded and nothing is spent twice |
| PL9 | 5 owner asks pending, one not yet delivered; next is a maintenance change to a protected path, a type with an autopilot ceiling | Deferred before spending (D7), because M2 needs the owner; admitted automatically when pending falls to 4 |

## Decisions

- One global pool across repositories.
- One lane per repository until parallel lanes are earned at milestone M4; then one lane per task with no fixed cap, limited by plan quota, host capacity and file claims.
- P0 preemption is off by default.
