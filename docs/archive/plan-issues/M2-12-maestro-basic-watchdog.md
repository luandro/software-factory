# M2-12 Basic Maestro watchdog (rungs 1-2 and restart)
Labels: milestone:M2, part:14, size:M

## Part

[Part 14](../../spec/14-maestro.md), Maestro: What counts as stuck, The ladder (rungs 1 and 2), Retry rules and Behaviour. `PL5` is the restart fixture of [part 03](../../spec/03-issue-pool-and-dispatcher.md).

## Goal

This PR delivers the first slice of Maestro and replaces `judge/auto-resume.sh` and `reboot-reconcile.sh`. It scans the ledger every minute for stuck work, classifies the cause and picks the lowest useful rung. It handles two cases: a transient failure gets one retry from the last checkpoint with the same model, and a provider fault gets a reroute to an equivalent model at the same tier, with the retry skipped. After a restart it reconciles unknown effects and resumes every task from its checkpoint.

## Acceptance fixtures

From [part 14](../../spec/14-maestro.md):

- `MA1`: Rung 2 reroute; retry skipped; resumes from checkpoint
- `MA2`: Rung 1 retry
- `MA5`: Orphaned lane resumed from checkpoint
- `MA6`: Outcome unknown; reconciled before any retry
- `MA7`: Stalled; fenced, then rung 1

From [part 03](../../spec/03-issue-pool-and-dispatcher.md):

- `PL5`: Claims rebuilt; both lanes resume from checkpoints

## Dependencies

M2-09, M2-10

## Declared files

All in `transistir/factory-runtime`.

- `crates/maestro/Cargo.toml`
- `crates/maestro/src/lib.rs`: the one-minute scan, the triggers and the rung choice; `maestro.detected` and `maestro.rung`
- `crates/maestro/src/retry.rs`: rungs 1 and 2, the wall-clock and inactivity limits, backoff times kept in the ledger
- `crates/maestro/src/restart.rs`: startup reconciliation; resume each task from its last checkpoint
- `crates/control-plane/src/pool.rs`: claims and lanes rebuilt from the ledger on restart
- `crates/adapters/src/harness/outcome.rs`: a start request with no reply is an unknown outcome
- `crates/conformance/tests/part14_maestro.rs` and `crates/conformance/tests/part03_pool.rs`: the fixture tests

## Out of scope

- Diagnosis and the call to a person: M2-13 covers rungs 3 and 6; E5-04 covers rungs 4 and 5.
- The budget running out: M2-13 (`MA8`, `PL8`).
- Archiving the two shell scripts: the handover in M2-16.

## Size

M: under 400 changed lines. One new crate with three modules and six fixture tests.
