# M0-04 Repository profile and guia-la onboarding
Labels: milestone:M0, part:18, size:S

## Part

[Part 18](../../spec/18-repository-profile-and-context.md), Repository profile and context: Profile contents, Behaviour 1 and 4, and Failure and recovery. Profiles use the format decided in [part 12](../../spec/12-policy-file.md): TOML validated by JSON Schema.

## Goal

This PR delivers the repository profile in TOML with its loader, and onboards the pilot repository `luandro/guia-la` with a profile and a policy entry. The profile holds what is specific to one repository: commands, module map, domain rules, protected paths, rule files, tool sets and the systems that run code on push. The profile describes and the policy decides: repository content never changes policy, permissions or obligations. With this, a new repository joins with no code change to the factory.

## Acceptance fixtures

- `RP1`: Factory runs it in shadow with no code changes
- `RP2`: No change to review obligations
- `RP3`: Repository degraded; autopilot suspended

## Dependencies

M0-03

## Declared files

All in `transistir/factory-runtime`.

- `profiles/guia-la.toml`: the guia-la profile
- `profiles/repository-profile.schema.json`
- `policy/factory.toml`: the `luandro/guia-la` entry, data class public
- `crates/policy/src/profile.rs`: the profile loader; a profile cannot raise automation or remove protected paths
- `crates/control-plane/Cargo.toml` and `crates/control-plane/src/profile.rs`: `profile.version` and the baseline check of the profile's commands on `main`
- `crates/adapters/src/investigator.rs`: the cheap read-only agent that drafts a profile
- `crates/factory-cli/src/cmd/setup.rs`: `factory setup` and `factory discover`
- `crates/conformance/tests/part18_profile.rs`: the fixture tests

## Out of scope

- The eligibility check and the factory fork: M0-06.
- Context packs and tool sets per role: M2-11.
- Weekly drift checks between profile and repository: the maintenance cron, E5-03.
- Reflection proposals after merge: E4-05.

## Size

S: under 150 changed lines. One profile file, one schema, one loader module and three fixture tests.
