# M1-07 CLI operator verbs and shadow run on guia-la
Labels: milestone:M1, part:15, size:S

## Part

[Part 15](../../spec/15-human-channel.md), Human channel: Command line, including Stop and resume. The rest of the channel is E3-03.

## Goal

This PR completes the `factory` command line and uses it to run the shadow phase on `luandro/guia-la`. Every verb that changes state goes through the same single writer and audit path as the daemon, prints one JSON envelope and uses the exit codes the spec fixes. `factory stop` works without the running daemon. The shadow run then exercises intake, triage, classifier and pool on real guia-la issues for two weeks; it records decisions and changes no code.

## Acceptance fixtures

- `HC6`: Stop recorded, sandboxes ended, grants revoked
- `HC7`: Merge stays held until rechecked

## Dependencies

M1-04, M1-05, M1-06

## Declared files

All in `transistir/factory-runtime`.

- `crates/factory-cli/src/cmd/stop.rs` and `crates/factory-cli/src/cmd/resume.rs`: stop and resume, also when the daemon does not answer
- `crates/factory-cli/src/cmd/tick.rs` and `crates/factory-cli/src/cmd/daemon.rs`: one decision cycle, or run continuously
- `crates/factory-cli/src/cmd/plan.rs`, `status.rs`, `observe.rs`, `triage.rs`, `route.rs`, `run.rs`, `reconcile.rs`, `rebuild.rs` and `ui.rs`: the remaining verbs
- `crates/factory-cli/src/envelope.rs`: the JSON output envelope and the exit codes
- `crates/control-plane/src/stop.rs`: the stopped mark that blocks new model calls, launches and effects
- `docs/shadow-run-guia-la.md`: the two-week run log and the label match count the M1 gate reads
- `crates/conformance/tests/part15_channel.rs`: the fixture tests

## Out of scope

- Message templates, the digest and the Telegram adapter: E3-03 (`HC1` to `HC5`, `HC8` to `HC10`).
- Ending worker sandboxes on stop: sandboxes exist from M2-05, which extends the stop path to them.
- `factory migrate`: M2-16.

## Size

S: under 150 changed lines. The verbs are thin: each one hands a request to the control plane and prints the envelope. Two fixture tests.
