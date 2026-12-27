# 03 Issue pool and dispatcher

The pool is one global ordered queue of accepted issues across all repositories; the dispatcher opens one lane per task in that order and guarantees that no two running tasks touch the same files.

## Responsibility

- **Owns:** queue order, priority aging, lane allocation, file claims, and the lane plan file; the Kanban is rendered from state files ([part 19](19-visualizations.md)).
- **Does not own:** setting priority (classifier), splitting work into tasks (planner).

## Inputs

Issues with type and priority; each issue's remaining budget; owner decisions pending; tasks with declared files from the planner; plan quota left in each window and the reserve; free CPU, memory and disk on each node ([part 20](20-nodes-and-council.md)); time each item has waited.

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
| D1 | The repository is below its lane limit (starts at 1; behaviour 7), an allowed plan window has quota for the task's tier, there is room for the whole run, with the build on a node that may build it and the verification on a trusted node, which may be the same one ([part 20](20-nodes-and-council.md)), and the task's declared files are unclaimed | In one transaction, reserve the issue's and the window's allowance ([part 11](11-ledger.md)) and the run's slots, open a new lane for the task and claim its files; if any of these fails, reserve nothing |

## Behaviour

1. The ledger holds queue, claims and lanes; the board and lane plan file are written from it after every change.
2. The Kanban is static and read-only. People change priority with a GitHub label or a chat command; the change is checked against policy and recorded with who made it.
3. Claims are recorded per path or glob; generated and lock files are claimed by the task that changes their source.
4. **Claims cover meaning, not only files.** Besides its paths, each task claims the shared areas it touches, derived from the repository profile's domain rules ([part 18](18-repository-profile-and-context.md)): public interfaces, schemas and migrations, generated outputs, dependency manifests and lock files, configuration and deployment files, shared runtime behaviour, and test infrastructure. Two claims conflict when at least one task writes; reading the same thing is fine.
5. **Unknown means conflict.** A declared path or glob that cannot be resolved against the base, or a touched area the domain rules cannot classify, becomes a wildcard claim that conflicts with every other lane in that repository, so the task runs alone.
6. Before review, the task's actual diff is compared with its claims; an undeclared change is a scope veto (D4), never a silent widening.
7. **Lane limit.** Each repository starts with one lane. Once a day, over a rolling 4 weeks with at least 20 dispatched tasks, the limit rises by one when ready tasks whose declared files overlap no running task waited a median of more than 1 day and under 20% of ready tasks overlapped on declared files; the same rule takes 2 to 3 and onwards. It drops by one when integration failures plus forced re-reviews exceed 10% of the window's merges; a drop wins over a rise, and after any change the next one needs a full new window. Changes are automatic, need no owner grant, are recorded as `lane.limit_changed` and reported in the digest. Plan quota, host capacity and file claims still apply, and more lanes never bypass an owner gate.

## Outputs

`pool.enqueued`, `pool.aged`, `pool.dequeued`, `lane.assigned`, `lane.released`, `claim.granted`, `claim.blocked`, `pool.preempted`, `lane.limit_changed`.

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

Lane rule per repository (start 1; window 4 weeks; at least 20 tasks; add when independent ready tasks wait a median over 1 day and under 20% overlap; drop when integration failures plus forced re-reviews exceed 10% of merges); pending owner decisions limit (5); slot shares and the headroom each node keeps ([part 20](20-nodes-and-council.md)); aging interval (72 hours) and ceiling (P1); preemption (off).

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
| PL10 | Repository at 1 lane; over 4 weeks, 26 tasks dispatched, independent ready tasks waited a median of 30 hours, 12% overlapped | Limit rises to 2 with no owner grant; the digest says so |
| PL11 | Same wait, but only 15 tasks dispatched, or 25% overlapped | Limit stays at 1 |
| PL12 | Repository at 3 lanes; 2 integration failures and 1 forced re-review over 20 merges (15%) | Limit drops to 2 |
| PL13 | One node has room only for the build; another, trusted to verify, has room only for the verification | Dispatched; both shares are reserved together, or neither |

## Decisions

- One global pool across repositories.
- Each repository starts with one lane; the lane rule (behaviour 7) adds or drops one at a time from ledger measurements, with no owner grant. Plan quota, host capacity and file claims still limit lanes.
- P0 preemption is off by default.
