# M0-01 Ledger core
Labels: milestone:M0, part:11, size:M

## Part

[Part 11](../../spec/11-ledger.md), Ledger: Storage, Core records, Behaviour, Storage details, Effect intent, and Effect log, not a generic outbox.

## Goal

This PR delivers the Rust ledger in `crates/ledger`: a SQLite database in WAL mode with one writer, append-only events, the core record tables, owner fences and the effect-intent record with its outcome states. It also delivers the schema-version guard and the redaction that keeps secrets out of the ledger. Every other part reads from and writes to this ledger, so it lands first and replaces the storage role of `work_ledger.py` and `reboot-reconcile.sh`. The `m0-ledger-spike` branch already prototypes this crate; this PR lands it on `main` with all nine fixtures green.

## Acceptance fixtures

- `LG1`: Outcome reconciled from GitHub; no second push
- `LG3`: Refused
- `LG5`: Never stored in the ledger
- `LG6`: Refused; nothing written
- `LG7`: Intent held; never sent on restart without a fresh recheck
- `LG8` (PR #12): Intent reconciled; the owner is asked; on approval resent through a fresh recheck, same intent and key
- `LG9` (PR #12): Intent failed; a retry is a new intent linked to it, keyed by that operation and attempt 2
- `LG10` (PR #12): Intent done; nothing resent
- `LG11` (PR #12): Refused; no attempt 2 while attempt 1 is open

PR #12 adds the rows marked (PR #12) to the fixture table of [part 11](../../spec/11-ledger.md).

## Dependencies

none

## Declared files

All in `transistir/factory-runtime`.

- `crates/ledger/Cargo.toml`
- `crates/ledger/src/lib.rs`: open the ledger, hold the single-writer lock, embed the migrations
- `crates/ledger/migrations/0001_init.sql`: the first versioned schema
- `crates/ledger/src/event.rs`: the event envelope, append, duplicate event ids and unknown schema versions
- `crates/ledger/src/records.rs`: the core record tables
- `crates/ledger/src/fence.rs`: owner fences per running task
- `crates/ledger/src/intent.rs`: the effect-intent record, its states and its reconciliation
- `crates/ledger/src/redact.rs`: token-like strings never reach the database
- `crates/conformance/Cargo.toml` and `crates/conformance/tests/part11_ledger.rs`: the fixture tests

## Out of scope

- Snapshots, the Decision record and replay: M0-02.
- The permit gate and the recheck that moves an intent back to held: M0-05.
- State-file exports and GitHub label rewrites: M1-06.
- Nightly backup to Cloudflare R2 and the restore drill: M2-15.
- The handover from `work_ledger.py`: M2-16.

## Size

M: under 400 changed lines. One crate with the event, record, fence and intent modules, plus nine fixture tests. The exporter, the backup and the permit logic stay out.
