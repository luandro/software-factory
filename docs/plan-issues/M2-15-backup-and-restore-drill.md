# M2-15 Backup to Cloudflare R2 and restore drill
Labels: milestone:M2, part:11, size:S

## Part

[Part 11](../../spec/11-ledger.md), Ledger: Storage, Storage details (migrations) and Failure and recovery. The tooling is recommended in [docs/stack.md](../../docs/stack.md).

## Goal

This PR delivers the nightly backup of the ledger to Cloudflare R2 and a scripted restore drill. The backup uses the SQLite online backup API and restic, encrypted. The drill restores a backup to a scratch database, then replays GitHub reconciliation for every effect since the backup before any dispatch could resume. Migrations get the same safety net: a dry run and a verified backup first, and a failed migration leaves the database unchanged.

## Acceptance fixtures

- needs fixture: a nightly backup lands in R2, and the drill restores it to a database that passes the schema check.
- needs fixture: after a restore, effects since the backup are reconciled from GitHub before anything is dispatched.

## Dependencies

M0-01

## Declared files

All in `transistir/factory-runtime`.

- `crates/ledger/src/backup.rs`: nightly backup through the SQLite online backup API, then restic to R2
- `crates/ledger/src/restore.rs`: the restore drill into a scratch database
- `crates/ledger/src/migrations/`: dry run and verified backup before a migration
- `deploy/factory-backup.service` and `deploy/factory-backup.timer`: the nightly run
- `crates/conformance/tests/part11_ledger.rs`: the tests for the new fixtures

## Out of scope

- A new fixture id: [part 11](../../spec/11-ledger.md) has no backup fixture yet; it needs a spec PR.
- The reconciliation of effects after a restore: M0-01 and M0-05 deliver it.
- Installing and rolling back a release: that is the delivery loop, not this PR.

## Size

S: under 150 changed lines. Two small modules, two unit files and two tests.
