# M2-19 Weakened-test check
Labels: milestone:M2, part:07, size:S

## Part

Proposed for [part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks: Decision rules: checks. Owner adopted it on 2026-12-14 (industry learnings review, proposal 13); it needs a fixture in part 07 through a spec PR.

## Goal

This PR delivers a deterministic check that blocks a candidate when it weakens an existing test, unless the approved WorkSpec names that test as one to change. Weakening means: an assertion removed; an expected value loosened (exact match to partial match, `toEqual` to `toBeTruthy`, a wider range); a test or case deleted or skipped (`.skip`, `.only`, `xit`, `todo`); a snapshot updated with no WorkSpec reason; a timeout or retry count raised. The verifier compares each edited test file with the base commit and counts assertions per test on both sides. A model may only phrase the finding, never decide it. The finding names the test, the base line and the candidate line.

Why: in Anthropic's migration of its Messages API to Rust, agents changed tests along with the code, and an audit found more than 100 weakened assertions ([source](https://www.anthropic.com/research/migrating-api-to-rust)).

## Acceptance fixtures

- needs fixture: a candidate that removes or loosens an assertion in an existing test is rejected unless the WorkSpec names that test.
- needs fixture: an added `.skip` on an existing test is rejected.

## Dependencies

M2-06, M2-07

## Declared files

All in `transistir/factory-runtime`.

- `crates/verifier/src/weakening.rs`: compare edited test files with base and list weakened tests
- `crates/verifier/src/gate.rs`: a weakened test makes the gate report RED
- `crates/conformance/tests/part07_build.rs`: the tests for the new fixtures

## Out of scope

- Turning a human correction into a new check: E3-05.
- Measuring test strength on main: part 07 test strength rules.

## Size

S: under 200 changed lines. One verifier module and two fixture tests.
