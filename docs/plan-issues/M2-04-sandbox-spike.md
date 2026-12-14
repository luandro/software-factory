# M2-04 Sandbox spike
Labels: milestone:M2, part:17, size:M

## Part

[Part 17](../../spec/17-execution-environment.md), Execution environment: Sandbox backend and Boundaries in detail. The item is defined in [spec/milestones.md](../../spec/milestones.md).

## Goal

This spike compares rootless Bubblewrap, a Docker container per attempt and a microVM against the requirements of [part 17](../../spec/17-execution-environment.md): a fresh sandbox per attempt, no direct network, egress only through the broker, and the isolation tests. Each candidate runs the same boundary proofs on the current factory host, and the spike records the results. The owner picks the backend, and the choice lands in part 17 through a reviewed PR. [docs/stack.md](../../docs/stack.md) lists the candidates.

## Acceptance fixtures

- `EX1`: Not present in the sandbox
- `EX2`: Blocked and recorded
- `EX6`: Blocked; the call must go through the credential broker
- `EX7`: Blocked by the broker's address check
- `EX10`: Launch blocked; `factory doctor` reports it

## Dependencies

M0-06, M0-07

## Declared files

In `transistir/factory-runtime`:

- `spikes/sandbox/bubblewrap/run.sh`, `spikes/sandbox/docker/run.sh` and `spikes/sandbox/microvm/run.sh`: one runner per candidate
- `crates/conformance/tests/part17_environment.rs`: the isolation tests, run once per candidate
- `docs/sandbox-spike.md`: the comparison and its measurements

In `software-factory`, once the owner has picked:

- `spec/17-execution-environment.md`: the chosen backend, through a reviewed PR

## Out of scope

- The production sandbox adapter and warm images: M2-05.
- New fixture ids: the spike reuses the five above.
- Which candidate to benchmark first: remaining question 1 in the plan.

## Size

M: under 400 changed lines. Three small runner scripts, a report and no production code.
