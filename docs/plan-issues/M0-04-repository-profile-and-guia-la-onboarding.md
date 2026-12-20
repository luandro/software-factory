# M0-04 Repository profile and guia-la onboarding
Labels: milestone:M0, part:18, size:S

## Part

[Part 18](../../spec/18-repository-profile-and-context.md), Repository profile and context: Profile contents, Behaviour 1 and 4, and Failure and recovery. Profiles use the format decided in [part 12](../../spec/12-policy-file.md): TOML validated by JSON Schema.

## Goal

This PR delivers the repository profile in TOML with its loader, and onboards the pilot repository `luandro/guia-la` with a profile and a policy entry. The profile holds what is specific to one repository: commands, module map, domain rules, protected paths, rule files, tool sets and the systems that run code on push. The profile describes and the policy decides: repository content never changes policy, permissions or obligations. With this, a new repository joins with no code change to the factory.

Process and product stay apart (owner, 2026-12-14): how the factory works (process rules, skills, review habits) lives only in the factory's pinned skills, never in the profile or the product repository. The profile holds product facts only, and declares what the repository provides: `test`, `build`, `run-app` and the feature map for the simulated user (M2-18). Every worker is told that if repository files such as AGENTS.md contain process instructions that conflict with the factory's, it stops, records the conflict and reports it. The loader reports a missing `provides` entry.

The profile also declares the environment its sandboxes are built from (images pinned by digest, setup commands, CPU, memory and disk within the policy's limits) and, for each default protected area, its paths or that there are none.

## Acceptance fixtures

- `RP1`: Factory runs it in shadow with no code changes
- `RP2`: No change to review obligations
- `RP3`: Repository degraded; autopilot suspended
- `RP6`: Loader reports it; readiness lowered
- `RP7`: Worker stops, records the conflict and reports it
- `RP8`: Refused
- `RP9`: Refused; the owner raises the limit or changes the profile
- `RP10`: Refused until it says one or the other
- `PO6`: The default and factory-wide protected paths still apply

## Dependencies

M0-03

## Declared files

In `transistir/factory-runtime` until M0-10 moves the guia-la files to the settings repository.

- `profiles/guia-la.toml`: the guia-la profile (settings repository: `targets/luandro/guia-la/profile.toml`)
- `profiles/repository-profile.schema.json` (stays in the factory repository)
- `policy/factory.toml`: the `luandro/guia-la` entry, data class public (settings repository)
- `crates/policy/src/profile.rs`: the profile loader; a profile cannot raise automation or remove protected paths
- `crates/control-plane/Cargo.toml` and `crates/control-plane/src/profile.rs`: `profile.version` and the baseline check of the profile's commands on `main`
- `crates/factory-cli/src/cmd/setup.rs`: `factory setup` and `factory discover`
- `crates/conformance/tests/part18_profile.rs`: the fixture tests

## Out of scope

- The eligibility check and the factory fork: M0-06.
- Drafting a profile with a model: a person writes the guia-la profile; drafting comes with E5-03, once the investigator is qualified.
- Context packs and tool sets per role: M2-11.
- Weekly drift checks between profile and repository: the maintenance cron, E5-03.
- Reflection proposals after merge: E4-05.

## Size

S: under 150 changed lines. One profile file, one schema, one loader module and nine fixture tests.
