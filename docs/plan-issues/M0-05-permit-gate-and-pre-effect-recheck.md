# M0-05 Permit gate and pre-effect recheck
Labels: milestone:M0, part:17, size:M

## Part

[Part 17](../../spec/17-execution-environment.md), Execution environment: Permit gate. The intent it persists is the Effect intent in [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers the permit gate and the effects runner. The gate checks that a proposed action is the current decision, that its bindings are current and that quota and the owner fence allow it. It persists the intent and consumes any single-use grant in the same transaction, then issues a one-time permit. The runner rechecks that intent immediately before every external effect, from the first one, so a changed or expired candidate is never pushed, commented or merged.

Until live window readings exist, the gate reserves against two fixed allowances from the policy file, kept apart: the issue's budget for station work, and the evaluation allowance for smoke and other evaluation jobs ([part 13](../../spec/13-model-registry-and-provider-cron.md)).

## Acceptance fixtures

- `EX4`: Push denied at recheck
- `EX5`: Held until a protected-change grant; then fork only
- `MR30`: Reserved against the fixed evaluation allowance; no issue is charged

## Dependencies

M0-01, M0-03

## Declared files

All in `transistir/factory-runtime`.

- `crates/runtime/Cargo.toml`
- `crates/runtime/src/lib.rs`
- `crates/runtime/src/permit.rs`: the five gate steps, the one-time permit and the recheck before the effect
- `crates/effects/Cargo.toml`
- `crates/effects/src/lib.rs`
- `crates/effects/src/runner.rs`: write the intent, send the effect, record done, failed or unknown; never resend a held or unknown intent
- `crates/ledger/src/records.rs`: the Grant record with exact bindings, durable or single-use, and the Issue budget and Evaluation allowance records
- `crates/ledger/src/reservation.rs`: reserve, release or settle once against a fixed allowance
- `crates/conformance/tests/part17_environment.rs`: the fixture tests

## Out of scope

- The repository eligibility check and the factory fork: M0-06.
- The credential broker and the egress proxy: M0-07.
- Reservations against live plan windows: M2-01.
- Sandboxes for workers: M2-05.
- The scope judge and the protected-change hold on a candidate that edits CI or test configuration: M2-08.
- The first real effects, checkpoint pushes and fork PRs: M2-10.

## Size

M: under 400 changed lines. One gate module, one effects runner tested against a fake destination, one reservation table and three fixture tests.
