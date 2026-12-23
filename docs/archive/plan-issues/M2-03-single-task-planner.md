# M2-03 Single-task planner and declared files
Labels: milestone:M2, part:06, size:S

## Part

[Part 06](../../spec/06-planner-router.md), Planner router: Decision rules (rows P1 and P5) and Behaviour. The WorkSpec and the task's acceptance subset are core records in [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers the single-task path of the planner. For a size S or M issue that fits one small testable change, rules alone produce one task with its declared files, its acceptance subset and the hash of the spec it came from; no planner model is called. The planner checks that every acceptance test belongs to exactly one task and splits a task that is too large. Declared files are what the pool claims and the scope judge later enforces.

## Acceptance fixtures

- `PN1`: P1, one task
- `PN4`: Plan rejected; planned again
- `PN5`: Split (P5)

## Dependencies

M0-02, M1-03

## Declared files

All in `transistir/factory-runtime`.

- `crates/rules/src/plan.rs`: the pure walk for single-task issues and the size check that splits
- `crates/control-plane/src/planner.rs`: build the task record and write `plan.created`
- `crates/control-plane/src/overlap.rs`: the deterministic file-overlap checker
- `crates/ledger/src/records.rs`: the WorkSpec record (the approved spec and its hashes)
- `crates/conformance/tests/part06_planner.rs`: the fixture tests

## Out of scope

- Multi-task plans, ordering and feature branches: E4-02 (`PN2`, `PN3`).
- The spec loop: E3-01. In M2 a reproduced bug's issue is its direct spec; this PR records it as the WorkSpec.
- Re-planning by Maestro: E5-04.

## Size

S: under 150 changed lines. One small table, one task record builder, the overlap check and three fixture tests.
