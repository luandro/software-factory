# M0-02 Snapshot and decision replay
Labels: milestone:M0, part:11, size:S

## Part

[Part 11](../../spec/11-ledger.md), Ledger: Behaviour 5 (Snapshots) and the Decision record. The decision contract is in [spec.md](../../spec.md), How decisions are made.

## Goal

This PR delivers the snapshot that `next_action` reads and the Decision record it writes. A snapshot is built in one read transaction and hashed; the decision stores that hash, the rule id, the chosen action and the reason. That lets the factory rebuild any past decision from the ledger and compare it with what was recorded. The routers from M1 on build on this base.

History is for people (owner, 2026-12-14): a worker gets only its task snapshot. No worker tool, prompt or context pack reads past runs, decisions or transcripts from the ledger, so old untrusted text cannot steer later work. Ledger fields are marked as written by an agent or by the system, so the weekly retro bundle for the owner can show which fields to trust.

## Acceptance fixtures

- `LG4`: Same action and rule id
- needs fixture: a worker's context holds only its snapshot; a request for ledger history from a worker is refused.

## Dependencies

M0-01

## Declared files

All in `transistir/factory-runtime`.

- `crates/ledger/src/snapshot.rs`: build a consistent snapshot at one sequence and hash it
- `crates/ledger/src/decision.rs`: the Decision record (rule id, inputs snapshot hash, chosen action, reason)
- `crates/ledger/src/replay.rs`: rebuild the snapshot from a stored hash and run the decision again
- `crates/rules/Cargo.toml` and `crates/rules/src/lib.rs`: the pure `next_action(snapshot)` function and its `Decision` type; it reads no clock, file, database, network or model
- `crates/conformance/tests/part11_ledger.rs`: the `LG4` test

## Out of scope

- The first real router: M1-02 (triage).
- Loading and validating rule rows from the policy file: M0-03.
- Rebuilding state files byte for byte: M1-06 (`VZ8`).
- Replaying whole recorded ledgers as a QA step: that belongs to the delivery loop, not to a PR.

## Size

S: under 150 changed lines. One read transaction, one record type, one replay function and one fixture.
