# 06 Planner router

The planner splits an approved spec into the smallest independently testable tasks, declares the files each will touch, and orders them so that parallel lanes can never collide. This is where the route splits into lanes.

## Responsibility

- **Owns:** the task list, each task's acceptance subset and declared files, dependencies, and whether the issue needs a feature branch.
- **Does not own:** lane assignment at run time (dispatcher, [part 03](03-issue-pool-and-dispatcher.md)), how each task is built.

## Inputs

The approved WorkSpec and its acceptance tests; the issue's size ([part 04](04-classifier-router.md)); the repository's module map and ownership; recent change history; lanes per repository.

## Decision rules

First match wins, walked in the order below for the proposed parts ([part 12](12-policy-file.md)): a single small change first, then oversized tasks, then changes that cannot ship in pieces, then shared files, and only then parallel lanes.

| Id | If | Then |
| --- | --- | --- |
| P1 | Size S, or the whole change fits one small, testable PR (under the diff limit, one module) | One task, one lane |
| P5 | A task's estimate exceeds the largest allowed task | Split again |
| P4 | The change cannot ship in pieces without breaking main | Feature branch: tasks merge into it, then one final combined check and merge to main |
| P3 | Parts share files or a contract | Order them: the later task waits until the earlier is approved in review |
| P2 | Several parts touch different files and contracts | One task per part, run in parallel lanes |

For size L the plan is drafted by a senior-tier model; the rows above still decide, so a large-by-risk change that fits one PR stays one task (P1).

## Behaviour

1. Derive tasks from the acceptance tests: each test belongs to exactly one task, so every task is checkable on its own.
2. Declare files per task (paths or globs), including tests and docs it will change.
3. Detect overlaps; apply P3 ordering or merge the overlapping parts into one task.
4. Prefer shipping straight to main in small PRs (P1, P2, P3). Use P4 only when partial shipping would break users; feature flags are not assumed.
5. Record the plan; the dispatcher writes the lane plan file and board cards from it.

Each task record holds: a stable task key and the plan version; its acceptance subset and the WorkSpec hash; declared files split into read, write, test, generated and dependency sets; the shared areas it touches; dependencies on other tasks; the base commit; and its size estimate. Schema, public-interface, migration, security and other risky work also carries a short plan with the alternatives considered, the invariants to keep, the rollback and what is out of scope. A single-task issue (P1) of size S or M gets its one task from rules alone, with no planner model call; a size L single-task issue still gets its plan drafted by the senior-tier model, as above.

## Outputs

`plan.created` with tasks, declared files, dependencies, branch strategy; `plan.revised` with the reason.

## Who does the work

Rules for single-task issues (P1) of size S or M. A frontier model plans multi-part work, because a bad plan wastes everything after it; for size L that is Astra 6.3 (`gpt-6.3-astra` in the Freehand harness, medium effort), the top-tier senior. A cheap script checks overlaps.

## People

Feature plans are shown to the owner for information, with no approval needed. If a plan would change the spec, the spec loop is re-entered and asks.

## Never

- Put overlapping declared files into parallel tasks.
- Change scope or acceptance criteria: the plan must cover the spec exactly.
- Leave an acceptance test without an owning task.

## Failure and recovery

A task that keeps failing may be re-planned by Maestro (ladder rung 5): split, reorder or merge tasks. Re-planning keeps completed and approved tasks unless the spec changed.

## Dials

Largest allowed task (by default the autopilot diff limit and one module, the same bounds as size S); whether feature branches are allowed (on); feature-flag preference (off); whether feature plans are shown (on).

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| PN1 | One-file bug fix | P1, one task |
| PN2 | Renderer, button, offline assets; assets share src/export/ with renderer | Three tasks; button parallel; assets after renderer |
| PN3 | Database migration plus code that needs it | P3 order, or P4 if code cannot run before the migration |
| PN4 | Proposed plan leaves one acceptance test unassigned | Plan rejected; planned again |
| PN5 | Task estimated at 600 lines | Split (P5) |

## Decisions

- Feature flags are not preferred; feature branches (P4) are used when a change cannot ship in pieces.
- Plans for features are shown to the owner as information only.
