# M2-05 Sandbox adapter and warm image builder
Labels: milestone:M2, part:17, size:M

## Part

[Part 17](../../spec/17-execution-environment.md), Execution environment: Worker sandbox, Warm image, Sandbox backend, and the Host probe, Nothing from the host and Workspaces bullets under Boundaries in detail.

## Goal

This PR delivers the sandbox adapter on the backend that M2-04 chose, and the warm image builder, which builds each image from the environment the repository's profile declares. Every attempt starts in a fresh sandbox built on the repository's warm image, with the task branch checked out, a curated tool set, no secrets and no direct network. The adapter enforces the resource limits and tears down the whole process tree on cancel. A control the backend needs that the host lacks blocks launches, and `factory doctor` reports it.

## Acceptance fixtures

- `EX1`: Not present in the sandbox
- `EX2`: Blocked and recorded
- `EX9`: Grant revoked and stream closed before claims are released
- `EX10`: Launch blocked; `factory doctor` reports it

## Dependencies

M2-04

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- `crates/sandbox/Cargo.toml`
- `crates/sandbox/src/lib.rs`: the sandbox adapter; start, stop and teardown of the whole process tree
- `crates/sandbox/src/backend.rs`: the backend M2-04 chose
- `crates/sandbox/src/workspace.rs`: per-run checkout and workspace paths; a path or symlink that escapes the run's root is refused
- `crates/sandbox/src/image.rs`: warm image per repository, rebuilt nightly and when the lockfile or the declared environment changes
- Settings repository, `targets/luandro/guia-la/profile.toml`: the environment the guia-la warm image is built from (Node 24 with pnpm)
- `crates/factory-cli/src/cmd/doctor.rs`: launch refused when a host control is missing
- `crates/conformance/tests/part17_environment.rs`: the fixture tests

## Out of scope

- Choosing the backend: M2-04.
- Git checkpoints inside the sandbox: M2-10.
- The verifier's own sandbox: M2-07.
- Browser runs: M2-18. They use the size the profile declares, within the policy's limits.

## Size

M: under 400 changed lines. One adapter behind one backend, one image builder and four fixture tests.
