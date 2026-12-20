# M1-02 Triage router
Labels: milestone:M1, part:02, size:S

## Part

[Part 02](../../spec/02-triage-router.md), Triage router: Decision rules and Behaviour. Rows are walked as [part 12](../../spec/12-policy-file.md) describes under Rule rows.

## Goal

This PR delivers the triage router, the first real router on the M0-02 base. It runs deterministic checks first, launches one cheap read-only investigation when no row matches yet, then walks the table again with the new facts. Only evidence-backed machine items become issues; items written by people skip triage. The verdict and its rule id are written to the ledger as `triage.done`.

Failure fingerprints (owner, 2026-12-14): every machine-reported failure (Sentry, CI, verifier, and later the simulated user) gets a deterministic fingerprint from where it fails, the first point of difference and its size, never its text. Failures with a known fingerprint attach to that kind's existing work item and owner; only a new fingerprint starts triage. The fingerprint is stored on `triage.done`.

## Acceptance fixtures

- `TG1`: TR3, issue with release and file attached
- `TG2`: TR1, evidence added, no new issue
- `TG3`: TR2, note on the incident
- `TG4`: TR4, needs-evidence issue
- `TG5`: TR5, dropped and logged
- `TG6`: TR0, no investigation
- needs fixture: two failures with the same fingerprint create one work item, and a new fingerprint starts triage.

## Dependencies

M0-02, M0-09, M1-01

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- `crates/rules/src/triage.rs`: the pure walk over the triage table
- `crates/control-plane/src/triage.rs`: deterministic checks, one investigation, the second walk and the `triage.*` events
- `crates/adapters/src/investigator.rs`: the cheap read-only investigator, limited to 10 minutes and a small token budget; it records facts only
- `crates/adapters/src/sentry.rs`: notes are written to the Sentry issue only
- Settings repository, `policy/factory.toml`: the known-noise list and the duplicate window
- `crates/conformance/tests/part02_triage.rs`: the fixture tests

## Out of scope

- Type, priority and size: M1-03.
- Queue order and dispatch: M1-04.
- Routing security items to the security track: M2-14 for SE1, SE3 and SE5, and E3-04 for the private vulnerability track.

## Size

S: under 150 changed lines. One small table, one station module and six fixture tests, plus the investigator adapter.
