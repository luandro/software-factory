# M2-06 guia-la runner adapter
Labels: milestone:M2, part:07, size:S

## Part

[Part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks: Evidence formats (verification plan). The item is defined in [spec/milestones.md](../../spec/milestones.md): it runs guia-la's Vitest suite through the factory's runner adapter ([docs/stack.md](../../docs/stack.md)).

## Goal

This PR delivers the runner adapter for `luandro/guia-la`. It runs the repository's Vitest suite, and with it ESLint, `tsc` and `pnpm check`, through one runner contract, and reports each test and each command in a machine-readable form. The report names the command, working directory, test runner, parser, scope and toolchain hashes, so a report from the base and one from the candidate can be compared. The verifier in M2-07 is its caller.

## Acceptance fixtures

- `BU9`: Verifier uses the pinned plan; evidence not comparable; not accepted
- `BU10`: Gate report MISCONFIGURED; not a pass

## Dependencies

M0-04, M2-05

## Declared files

All in `transistir/factory-runtime`.

- `contracts/runner-report.schema.json`: the report every runner adapter emits
- `runners/guia-la/package.json` and `runners/guia-la/src/index.ts`: the driver
- `runners/guia-la/src/vitest.ts`: run Vitest and parse its JSON output into per-test results
- `runners/guia-la/src/report.ts`: command, runner, parser, scope, toolchain hashes and exit status
- `crates/verifier/src/runner.rs`: the Rust side of the contract: pin a plan, run a runner adapter, compare two reports
- `profiles/guia-la.toml`: the test commands the plan pins
- `crates/conformance/tests/part07_build.rs`: the fixture tests

## Out of scope

- The verifier sandbox, the gate report and the proof report: M2-07.
- A simulated user on Playwright: M2-18.
- Review: E3-02.

## Size

S: under 150 changed lines. One small TypeScript driver and one report schema; Vitest already emits machine-readable JSON.
