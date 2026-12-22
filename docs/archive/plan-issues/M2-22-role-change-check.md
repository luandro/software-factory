# M2-22 Required check on role changes
Labels: milestone:M2, part:13, size:S

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Role definitions, rules 2 (tested, then merged), 5 (new variant) and 6 (rollback).

## Goal

This PR makes the eval suite a required check on every PR that changes a role or a skill it pins. Once the role has a suite, the PR cannot merge until smoke and the suite pass on its head for every active variant, as rule 2 says; until then the old version keeps working. A result counts only for the exact role version, suite version, entry versions and comparison entry it ran with, so when any of them changes, or an entry that passed is demoted, the factory withdraws a status it already published and reruns the suite. After the merge it checks once more before it uses the new version, as rule 2 says. An entry demoted in the meantime never gets its stage back through the merge.

A rollback is the one exception. When the PR restores, by hash, a role version that already held production and changes no other role, the check passes without a new run. The only suite change it may hold is removing the cases of variants the restored version does not have. If the suite has changed since, it reruns at once after the merge.

## Acceptance fixtures

- `MR11`: The PR cannot merge until smoke and the suite pass on its head; until then the old version builds
- `MR14`: Suite not passed; the PR cannot merge
- `MR19`: The PR cannot merge
- `MR23`: The revert merges at once; the suite reruns at once, even with the evaluation allowance used up; the demoted entry stays demoted
- `MR25`: The passed status is withdrawn, so the PR cannot merge; the suite runs again
- `MR31`: The revert also removes exactly those cases; the set loads and the old role version is in use

## Dependencies

M2-20

## Declared files

All in `transistir/factory-runtime`.

- `crates/registry/src/role_check.rs`: the check, its withdrawal when an input changes, the check after the merge and the rollback exception
- `crates/control-plane/src/role_check.rs`: run the check on the factory host for a role PR, publish it as a required status and withdraw it
- `crates/conformance/tests/part13_registry.rs`: the fixture tests

## Out of scope

- The runner and the passing rule: M2-20.
- Factory-proposed role changes: E5-02.

## Size

S: under 150 changed lines. One check on the existing runner and six fixture tests.
