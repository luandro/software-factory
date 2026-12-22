# M2-17 End-to-end walking skeleton on guia-la
Labels: milestone:M2, part:07, size:S

## Part

[Part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks, as the last stage of the walk. The walking skeleton and the M2 gate are in [spec/milestones.md](../../spec/milestones.md).

## Goal

This PR runs the walking skeleton end to end on `luandro/guia-la` in its thinnest form: one lane, shadow routing, and review and merge by the owner. A reproduced bug goes from intake, triage, classifier and pool through plan, build, verify and checkpoint to a verified PR on `factory-fork/guia-la`. The run measures the verified PR rate and checks that nothing certifies its own work. It closes the skeleton that M0 to M2 built.

## Acceptance fixtures

- needs fixture: a reproduced bug opened on `luandro/guia-la` gets a verified PR on `factory-fork/guia-la`, with a failing-then-passing test, the rule ids in its description and no change outside the declared files.
- needs fixture: a sandbox killed mid-build resumes from the last checkpoint and loses no work.

## Dependencies

M2-10, M2-11, M2-12, M2-13, M2-14, M2-20, M2-21, M2-22

## Declared files

All in `transistir/factory-runtime`.

- `crates/control-plane/src/main.rs`: one decision cycle that runs every station in order
- `crates/factory-cli/src/cmd/run.rs`: start the walk for one issue and report where it is
- `crates/conformance/tests/walking_skeleton.rs`: the end-to-end test for the new fixtures
- `docs/walking-skeleton-guia-la.md`: the run log and the short human checklist before tagging

## Out of scope

- The spec loop, which M3 adds: a reproduced bug's issue is its spec here.
- Independent review: the owner reviews in M2; E3-02 adds reviewers.
- The merge queue: the owner merges in M2; E4-03 adds the queue.
- Dogfooding on the factory's own issues: it starts after this run passes its gate.

## Size

S: under 150 changed lines. It wires stations that already exist and adds one end-to-end test, one run log and one checklist.
