# M1-04 Issue pool and priority aging
Labels: milestone:M1, part:03, size:M

## Part

[Part 03](../../spec/03-issue-pool-and-dispatcher.md), Issue pool and dispatcher: Ordering rules, Dispatch rules and Behaviour 1 to 6. The label read-back is Behaviour 4 of [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers the pool and the dispatcher: one global ordered queue of accepted issues, priority aging, lane allocation and file claims. The queue is sorted by the five ordering keys, and the dispatcher walks its table each time it runs. No two running tasks ever touch the same files: a claim covers paths and, through the profile's domain rules, shared areas; anything unknown becomes a wildcard claim. The ledger holds queue, claims and lanes, and the lane plan file is written from it.

## Acceptance fixtures

From [part 03](../../spec/03-issue-pool-and-dispatcher.md):

- `PL1`: P1 dispatched first
- `PL2`: C waits; another eligible task runs
- `PL3`: Becomes P2 after 72, P1 after 144, no frontier rights
- `PL4`: Recorded as their priority change; Kanban shows it on the next render
- `PL6`: Conflict on the dependency manifest; second task waits
- `PL7`: Wildcard claim; the task runs alone in its repository

From [part 11](../../spec/11-ledger.md):

- `LG2`: Recorded as an input event; state files re-exported

## Dependencies

M0-04, M1-03

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- `crates/rules/src/dispatch.rs`: the pure dispatch walk and the ordering keys
- `crates/control-plane/src/pool.rs`: the queue, the aging tick, lane allocation and the `pool.*`, `lane.*` and `claim.*` events
- `crates/control-plane/src/claims.rs`: path and glob claims, shared areas from the profile's domain rules, wildcard claims
- `crates/effects/src/github.rs`: write labels and the lane plan file; read a person's label change back as an input event
- `crates/ledger/src/records.rs`: the Claim and lane record
- Settings repository, `policy/factory.toml`: the aging interval and ceiling, the limit on pending owner decisions
- `crates/conformance/tests/part03_pool.rs`: the fixture tests

## Out of scope

- The lane rule that adds or drops lanes from 4 weeks of measurements: E4-01 (`PL9` to `PL12`).
- Restart with lanes busy: M2-12 covers `PL5`; the budget race is `PL8` in M2-13.
- The static Kanban page: M1-06. The `LG2` and `PL4` tests here check the input event and the export that follows it, not the page.
- Opening a lane for a real build: M2-09.

## Size

M: under 400 changed lines. One sort, one dispatch walk, one claims module and seven fixture tests.
