# M2-10 Git checkpoints and fork PR push
Labels: milestone:M2, part:07, size:S

## Part

[Part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks: Behaviour 3 and 6. The Git rules are the Git bullet of [part 17](../../spec/17-execution-environment.md), under Boundaries in detail.

## Goal

This PR delivers Git checkpoints and the fork PR push. After every meaningful step the control plane makes a work-in-progress commit and pushes it to the factory fork, so any attempt can resume from the last checkpoint. Each run gets its own checkout whose Git metadata it cannot change; workers cannot merge, rebase, reset or push, and they never hold a GitHub credential. The verified candidate is pushed to the fork and the PR is opened or updated through the permit gate.

## Acceptance fixtures

- `BU8`: Resumes from last checkpoint

## Dependencies

M0-05, M0-06, M2-09

## Declared files

All in `transistir/factory-runtime`.

- `crates/effects/src/git.rs`: the control plane's checkpoint commits; hooks, fsmonitor and filters are off on untrusted trees
- `crates/effects/src/runner.rs`: push the `factory/wip/<task>` checkpoints and the verified candidate; open or update the PR
- `crates/effects/src/github.rs`: short-lived tokens scoped to one target, held by the effects runner only
- `crates/sandbox/src/workspace.rs`: the run's own checkout, with its Git metadata out of the worker's reach
- `crates/ledger/src/records.rs`: the checkpoint on the Attempt record
- `crates/conformance/tests/part07_build.rs`: the `BU8` test

## Out of scope

- Resume and retry after a crash: M2-12 (Maestro).
- Merging: the owner merges in M2; the merge router is E4-03.
- Reverts: E4-04.

## Size

S: under 150 changed lines. One Git module, one push path behind the existing permit gate and one fixture.
