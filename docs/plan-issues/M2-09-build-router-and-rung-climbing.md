# M2-09 Build router and rung climbing
Labels: milestone:M2, part:07, size:M

## Part

[Part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks: Decision rules: who builds, Behaviour and Failure and recovery.

## Goal

This PR delivers the build router and the lane's build loop. The router walks its table to decide who builds each attempt: a script for mechanical changes, the frontier tier first for urgent evidence-based work with reserve left, for weak tests, for risky areas or for size L, and otherwise the cheapest qualified model. It climbs one rung only when the same check failed twice for real; a provider fault goes to Maestro. This is where the cheapest model that clears the bar is picked, so quota goes to eligible work.

## Acceptance fixtures

- `BU1`: Frontier first (B2)
- `BU2`: Free model first (B3)
- `BU3`: Next rung (B5)
- `BU4`: Maestro event, no rung change

## Dependencies

M2-01, M2-02, M2-07, M2-08

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- `crates/rules/src/build.rs`: the pure walk that picks the builder for an attempt
- `crates/control-plane/src/build.rs`: the lane's build loop, from sandbox start to verified candidate, and the `build.*`, `verify.*` and `ci.round` events
- `crates/registry/src/route.rs`: the cheapest qualified entry for the chosen rung
- `crates/ledger/src/records.rs`: the Attempt record (rung, model and harness versions, checkpoint, result, tokens, plan-window share)
- Settings repository, `policy/factory.toml`: the ladder per task type and the frontier reserve share
- `crates/conformance/tests/part07_build.rs`: the fixture tests

## Out of scope

- Checkpoints and the fork PR push: M2-10.
- Retries and reroutes after a provider fault: M2-12 handles them as Maestro events.
- Changing the approach after repeated failure: E5-04.

## Size

M: under 400 changed lines. One table walk, one loop module and four fixture tests; the sandbox, the adapters and the verifier already exist.
