# M2-07 Independent verifier and proof reports
Labels: milestone:M2, part:07, size:M

## Part

[Part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks: Decision rules: checks, Behaviour 4 and 5, and Evidence formats. The verifier's own boundaries are the Verifier bullet of [part 17](../../spec/17-execution-environment.md).

## Goal

This PR delivers the independent verifier. It runs the pinned verification plan on the exact candidate in its own sandbox, with the candidate read-only and dependencies installed offline; it never trusts files from the candidate. For every candidate it writes a gate report (GREEN, RED or MISCONFIGURED) and, for bugs, a proof report that runs the reproducing test on base and on candidate. The builder never sees these results before it submits, because nothing certifies its own work.

## Acceptance fixtures

- `BU6`: G2 fails; attempt rejected
- `BU9`: Verifier uses the pinned plan; evidence not comparable; not accepted
- `BU10`: Gate report MISCONFIGURED; not a pass
- `BU11`: Proof report UNPROVEN; G1 not met

## Dependencies

M2-05, M2-06

## Declared files

All in `transistir/factory-runtime`.

- `crates/verifier/Cargo.toml` and `crates/verifier/src/lib.rs`: run the pinned plan on the exact candidate in the verifier sandbox
- `crates/verifier/src/plan.rs`: the verification plan, pinned before the candidate runs and reused after it
- `crates/verifier/src/gate.rs`: the gate report and the test list rule
- `crates/verifier/src/proof.rs`: the proof report: PROVEN, FAILED, UNPROVEN or MISCONFIGURED
- `crates/verifier/src/manifest.rs`: the evidence manifest, hashed and bound to the exact candidate; unsafe artifacts are quarantined
- `crates/ledger/src/records.rs`: the Evidence manifest record
- `crates/conformance/tests/part07_build.rs`: the fixture tests

## Out of scope

- The scope judge, the third check: M2-08.
- CI rounds on the fork and what happens when they run out: M2-09 and M2-12.
- Running the checks again on the newest main before a merge: E4-03.
- Retiring `judge/work-done-check.py`: the handover in M2-16.
- The simulated user's bundle: M2-18.

## Size

M: under 400 changed lines. One crate with four report modules and four fixture tests.
