# M2-01 CodexBar quota reader and reservations
Labels: milestone:M2, part:13, size:S

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Freshness (plan-window quota) and Plans, quota and onboarding. Reserve before spend is Behaviour 7 of [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers the CodexBar quota reader and ledger-backed reservations, and replaces `runtime_state.py`. Every 5 minutes the reader runs the CodexBar command-line tool and records each window's remaining share and reset time; it never reads credential fields. Before any call or attempt that spends quota, the ledger reserves the allowance (the issue's, or the evaluation allowance for an evaluation job) and the window's share in one transaction, so parallel lanes cannot spend the same allowance twice. An old reading is trusted less in the steps part 13 gives under Freshness, and after the last step the window counts as empty.

## Acceptance fixtures

- `MR6`: The window counts as empty

## Dependencies

M0-05, M1-05

## Declared files

All in `transistir/factory-runtime`.

- `crates/adapters/src/codexbar.rs`: run the CodexBar CLI every 5 minutes and parse its JSON
- `crates/registry/src/quota.rs`: window readings and their freshness, the 30% reserve and the soak from 80%
- `crates/ledger/src/reservation.rs`: extend the M0-05 reservations to the plan window, in the same transaction
- `crates/conformance/tests/part13_registry.rs`: the `MR6` test

## Out of scope

- The issue budget running out and its one grace extension: M2-13 (`MA8`, `PL8`).
- Archiving `runtime_state.py` once its callers have moved: the handover in M2-16.

## Size

S: under 150 changed lines. One thin CLI reader, one freshness table and one transaction, with a single fixture.
