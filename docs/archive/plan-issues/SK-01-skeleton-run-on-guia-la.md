# SK-01 Walking skeleton: one guia-la issue end to end
Labels: milestone:SK, part:07, size:M

## Part

Every stage in its thinnest form. The walking skeleton is in [spec/milestones.md](../../spec/milestones.md); the slices it wires are listed in the SK section of [docs/development-plan.md](../development-plan.md).

## Goal

This PR wires the skeleton slices into one decision cycle and runs it on one real, low-risk `luandro/guia-la` issue that the owner has labelled. Intake records the issue in the ledger. One policy rule sends it to build. One harness with one fixed model works in a fresh sandbox. The verifier reruns Vitest outside the worker. The factory pushes to `factory-fork/guia-la` and opens a PR through the permit gate and an effect intent. The owner merges by hand, and the factory records the merge.

## Acceptance fixtures

- needs fixture: a labelled guia-la issue becomes a PR on `factory-fork/guia-la` with a failing-then-passing test and the rule id in its description, and the owner's hand merge is recorded in the ledger.
- needs fixture: replaying the run from the ledger reproduces every decision and its rule id.

## Dependencies

The SK slices of M0-01, M0-03, M0-04, M0-05, M0-06, M0-07, M0-09, M1-01, M2-02, M2-05, M2-06, M2-07 and M2-10.

## Declared files

All in `transistir/factory-runtime`.

- `crates/control-plane/src/main.rs`: one decision cycle that runs the skeleton stations in order
- `crates/factory-cli/src/cmd/run.rs`: start the walk for one issue and report where it is
- `crates/conformance/tests/walking_skeleton.rs`: the end-to-end test for the new fixtures
- `docs/walking-skeleton-guia-la.md`: the run log and the short human checklist

## Out of scope

- Triage, classifier and pool: the owner labels the one issue by hand. M1 adds them.
- The planner, checkpoints, Maestro and the build router: M2 adds them, and M2-17 repeats the walk with them.
- Review and the merge queue: the owner reviews and merges.

## Size

M: under 400 changed lines. It wires slices that already exist and adds one end-to-end test and one run log.
