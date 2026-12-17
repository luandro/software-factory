# M2-22 Required check on role changes
Labels: milestone:M2, part:13, size:S

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Role definitions, rules 2 (tested, then merged), 5 (new variant) and 6 (rollback).

## Goal

This PR makes the eval suite a required check on every PR that changes a role or a skill it pins. Once the role has a suite, the PR cannot merge until smoke and the suite pass on its head for every active variant, as rule 2 says; until then the old version keeps working. A result counts only for the exact role version, suite version, entry versions and comparison entry it ran with, so the check reads the ledger again before it passes and reruns the suite if any of them changed. An entry demoted in the meantime never gets its stage back through the merge.

A rollback is the one exception. When the PR restores, by hash, a role version that already held production and changes no other role and no suite, the check passes without a new run. If the suite has changed since, it reruns at once after the merge.

## Acceptance fixtures

- `MR11`: The PR cannot merge until smoke and the suite pass on its head; until then the old version builds
- `MR14`: Suite not passed; the PR cannot merge
- `MR19`: The PR cannot merge
- `MR23`: The revert merges at once; the suite reruns; the demoted entry stays demoted
- `MR25`: The check no longer passes; the suite runs again

## Dependencies

M2-20

## Declared files

All in `transistir/factory-runtime`.

- `crates/registry/src/role_check.rs`: the check, the ledger recheck before it passes and the rollback exception
- `crates/control-plane/src/role_check.rs`: run the check on the factory host for a role PR and report it as a required status
- `crates/conformance/tests/part13_registry.rs`: the fixture tests

## Out of scope

- The runner and the passing rule: M2-20.
- Factory-proposed role changes: E5-02.

## Size

S: under 150 changed lines. One check on the existing runner and five fixture tests.
