# M0-06 Factory fork and eligibility check
Labels: milestone:M0, part:17, size:S

## Part

[Part 17](../../spec/17-execution-environment.md), Execution environment: Factory fork and Repository eligibility. The drift review compares GitHub with the "Systems that run code on push" field of the repository profile in [part 18](../../spec/18-repository-profile-and-context.md).

## Goal

This PR delivers the factory fork and the eligibility check that runs before every push. The check reads the repository's workflows, default workflow token, environments and webhooks, and compares them with the systems the profile lists. A failed check makes the repository ineligible and tells the person which check failed and how to fix it; the repository is blocked, not degraded. Candidate code only ever reaches the fork, where CI gets no repository secrets.

The check also writes a readiness report (owner, 2026-12-14): whether the repository has lint, type checks and tests the profile can run, and their strength. Readiness never blocks shadow work; it is read by the autopilot grant (E5-01).

## Acceptance fixtures

- `EX3`: Ineligible; person told
- `EX11`: Ineligible; person told to disable Actions on the fork
- `EX12`: Ineligible; person told which service and how to stop it building the fork
- `EX13`: Held until a protected-change grant; then fork only
- `EX14`: Ineligible; person told to remove it
- `EX15`: Ineligible until the policy file lists it
- `EX16`: Ineligible; no push until the owner confirms
- `EX17`: Eligible; the push goes ahead
- `EX19`: Eligible again only from the new confirmation; a push before it is refused
- `EX20`: PR creation refused; ineligible until the owner confirms
- `EX21`: Ineligible; no push or PR until the profile lists the connected system and the owner confirms the list again


## Dependencies

M0-04, M0-05

## Declared files

All in `transistir/factory-runtime`.

- `crates/runtime/src/fork.rs`: create and keep the factory fork, with Actions and webhooks off
- `crates/runtime/src/eligibility.rs`: the checks, the drift review and the `eligibility.checked` event
- `crates/runtime/src/host_probe.rs`: record the host controls that setup and `factory doctor` report
- `crates/effects/src/github.rs`: read workflows, token defaults, environments and webhooks
- `crates/factory-cli/src/cmd/doctor.rs`: `factory doctor` reports a missing host control
- `crates/conformance/tests/part17_environment.rs`: the fixture tests

## Out of scope

- The permit gate and the recheck before each effect: M0-05.
- The credential broker and the egress proxy: M0-07.
- Choosing the sandbox backend: M2-04.
- Blocking a launch on a missing host control (`EX10`): M2-04 and M2-05, once the sandbox backend is chosen.
- Branch protection and the destination guard at merge time: E4-03.

## Size

S: under 150 changed lines. One check module and one fork module; the seven fixture tests share one fake GitHub.
