# M2-08 Scope judge and protected-change hold
Labels: milestone:M2, part:07, size:S

## Part

[Part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks: the scope check and Never. The hold uses a grant, a core record in [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers the scope judge and the protected-change hold. The judge compares the candidate's diff with the task's declared files and with what the spec asked; the file check is deterministic, and a cheap model only phrases the finding. An undeclared change is a veto that sends the extra changes back to the builder. A candidate that edits CI, verifier or test configuration is judged under the base's rules and held until a protected-change grant exists; then it goes to the fork only.

## Acceptance fixtures

- `BU5`: Scope veto (G3)
- `BU7`: Judged under base rules; held for protected-change grant

## Dependencies

M0-05, M0-09, M2-03

## Declared files

All in `transistir/factory-runtime`.

- `crates/verifier/src/scope.rs`: the deterministic check of the diff against the declared files, and the `scope.veto` event
- `crates/adapters/src/judge.rs`: the cheap model that phrases a scope finding
- `roles/scope-judge/role.toml` and `roles/scope-judge/prompt.md`
- `crates/runtime/src/permit.rs`: the protected-change hold on the push of such a candidate
- `crates/ledger/src/records.rs`: the protected-change grant, as a Grant with exact bindings
- `crates/conformance/tests/part07_build.rs`: the fixture tests

## Out of scope

- Gate and proof reports: M2-07.
- The build router, which retries after a veto and climbs on real failures: M2-09.
- Independent review of the diff: E3-02.

## Size

S: under 150 changed lines. One deterministic check, one hold on the existing permit gate and two fixture tests.
