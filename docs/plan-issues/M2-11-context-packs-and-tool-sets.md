# M2-11 Context packs and role tool sets
Labels: milestone:M2, part:18, size:S

## Part

[Part 18](../../spec/18-repository-profile-and-context.md), Repository profile and context: Behaviour 2 (Context packs) and the Tool sets row of Profile contents.

## Goal

This PR delivers context packs and role tool sets. Each worker gets a small pack for its role: the spec slice, the rule files that matter, the module map for the touched modules, the commands and the tools, and never the whole repository or the conversation. The sandbox mounts only the tool set the profile gives that role, so a builder on a UI task gets a browser and a backend task does not. Each pack is hashed and recorded per attempt.

## Acceptance fixtures

- `RP4`: Receives browser tool; backend tasks do not

## Dependencies

M0-04, M2-03

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- `crates/control-plane/src/context.rs`: build the pack for a role and record `context.pack` with its hash
- Settings repository, `targets/luandro/guia-la/profile.toml`: tool sets per role
- `crates/policy/src/profile.rs`: load and validate the tool sets
- `crates/sandbox/src/lib.rs`: mount only the role's tool set
- `crates/conformance/tests/part18_profile.rs`: the `RP4` test

## Out of scope

- The profile itself and its onboarding: M0-04.
- Reviewer context packs: E3-02.
- Reflection proposals after merge: E4-05.

## Size

S: under 150 changed lines. One small builder, one profile section and one fixture.
