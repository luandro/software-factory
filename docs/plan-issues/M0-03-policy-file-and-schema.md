# M0-03 Policy file and schema
Labels: milestone:M0, part:12, size:M

## Part

[Part 12](../../spec/12-policy-file.md), Policy file: Where it lives and how it changes, Default dials, Schema sketch, Rule rows, Configuration contract and Data rules.

## Goal

This PR delivers `policy/factory.toml`, its JSON Schema and the Rust loader that validates every version before the factory loads it. Each merged version gets a number, and every decision records the version it used. A version that fails the schema, or that carries a router row without a fixture, is refused and the old version stays. The defaults live in the factory repository and each target's entry in its own `.factory/policy.toml` (M0-10); both are protected paths read from the default branch, so no candidate can change them. The loader also enforces the configuration contract: unknown keys and unknown schema versions are refused, protected paths only add, and the `[sandbox]` limits are loaded for the profile check.

## Acceptance fixtures

- `PO1`: After merge, next maintenance merge asks a person
- `PO2`: Refused
- `PO3`: No effect on factory policy
- `PO4`: Task picks up the stricter rule at its next decision
- `PO5`: Refused; the message names the key and the file
- `PO8`: Refused; the old set stays

## Dependencies

M0-01

## Declared files

All in `transistir/factory-runtime`.

- `policy/factory.toml`: the first version, with the default dials
- `policy/factory.schema.json`
- `crates/policy/Cargo.toml`
- `crates/policy/src/lib.rs`: load, validate, refuse a bad version and keep the old one
- `crates/policy/src/validate.rs`: the JSON Schema check and the dial ranges
- `crates/policy/src/rules.rs`: the rule-row loader; every row must have a fixture
- `crates/policy/src/expression.rs`: the small, side-effect-free condition language the rows use
- `crates/ledger/src/event.rs`: every event and decision records the policy version
- `crates/conformance/tests/part12_policy.rs`: the fixture tests

## Out of scope

- Repository profiles, which hold repository facts: M0-04.
- The routers that walk the rule rows: M1-02 (triage) is the first.
- Automation grants and the merge router: M4 (E4-03) and M5 (E5-01).

## Size

M: under 400 changed lines. One TOML file, one schema, a loader with three small modules and six fixture tests.
