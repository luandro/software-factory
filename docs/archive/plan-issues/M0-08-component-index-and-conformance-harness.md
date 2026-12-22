# M0-08 Component index and conformance harness
Labels: milestone:M0, part:11, size:S

## Part

[Part 11](../../spec/11-ledger.md), Ledger, as seen from outside: the index names the ledger's contract and state paths. The index and its CI check are specified in [spec/milestones.md](../../spec/milestones.md), under Migrating existing modules.

## Goal

This PR delivers two pieces of scaffolding. In `software-factory`, it adds the descriptive `index.json` of components and contracts, with a CI check against the files it names. In `transistir/factory-runtime`, it delivers the conformance harness that maps every fixture id to an automated test and reports the ids that have none. The M0 gate reads that report: a milestone cannot pass while one of its fixtures is red or missing.

## Acceptance fixtures

- needs fixture: the CI check fails when a file named in `index.json` is missing.
- needs fixture: the conformance report lists a fixture that has no test, and the M0 gate does not pass on it.

## Dependencies

M0-01, M0-03

## Declared files

In `software-factory`:

- `index.json`: components, contracts, state paths, commands and migration status; it describes and never configures
- `scripts/check_index.py`: the CI check against the files `index.json` names
- `scripts/tests/test_check_index.py`
- `.github/workflows/index-check.yml`: run the check in CI

In `transistir/factory-runtime`:

- `crates/conformance/src/lib.rs`: the fixture registry, one entry per fixture id
- `crates/conformance/src/report.rs`: per milestone, green, red or needs fixture
- `.github/workflows/conformance.yml`: run the harness in CI

## Out of scope

- The fixture tests themselves: each M0 issue adds its own, from M0-01 on.
- Replaying whole recorded ledgers through `next_action`: a QA step in the delivery loop.

## Size

S: under 150 changed lines. One JSON file, one small check script with its test, two short workflows and the fixture registry.
