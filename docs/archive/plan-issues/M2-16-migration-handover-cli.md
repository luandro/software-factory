# M2-16 Migration handover CLI
Labels: milestone:M2, part:11, size:S

## Part

[Part 11](../../spec/11-ledger.md), Ledger (one writer), and the `factory migrate` verb in [part 15](../../spec/15-human-channel.md), Command line. The steps are in [spec/milestones.md](../../spec/milestones.md), under Migrating existing modules.

## Goal

This PR delivers `factory migrate <capability> <shadow|active|rollback>`. It moves one responsibility at a time between the Python in `transistir/factory-runtime` and `transistir/skills` and the Rust control plane. In shadow the new path runs beside the old one and its decisions are compared; `active` hands over at one explicit checkpoint; `rollback` restores both the data and the ownership, not only a flag. At every checkpoint exactly one writer owns the responsibility.

## Acceptance fixtures

- needs fixture: after `active`, only the new path writes and the old one is refused.
- needs fixture: after `rollback`, the old path writes again and its data is back.

## Dependencies

M0-01, M1-04, M2-01

## Declared files

All in `transistir/factory-runtime`.

- `crates/factory-cli/src/cmd/migrate.rs`: the verb and its three modes
- `crates/ledger/src/handover.rs`: record the checkpoint per capability and enforce the single active writer
- `crates/control-plane/src/shadow.rs`: run a capability in shadow and compare its decisions with the old path
- `COMPAT.md`: which path is active for each capability, for the Hermes callers
- `crates/conformance/tests/part11_ledger.rs`: the tests for the new fixtures

## Out of scope

- Archiving an old Python or shell path: that follows each capability's checkpoint, once every consumer is on the new path.
- Callers in `transistir/skills` that write to the old state files: remaining question 4 in the plan.
- A new fixture id: it needs a spec PR.

## Size

S: under 150 changed lines. One verb, one checkpoint record, one shadow comparison and two tests.
