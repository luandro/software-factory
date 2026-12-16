# M0-09 Role definitions
Labels: milestone:M0, part:13, size:S

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Role definitions. The Attempt record that holds the role version is in [part 11](../../spec/11-ledger.md), and the loader follows the Configuration contract of [part 12](../../spec/12-policy-file.md).

## Goal

This PR delivers the `roles/` directory in the factory repository, `roles/role.schema.json` and the Rust loader. A role is what a station asks a model to do; a registry entry is who does it. Each role is one directory: `role.toml` holds the inputs the role receives, the schema of the output it must return, the factory skills it uses (each pinned by content hash) and its eval suite once one exists, and `prompt.md` holds the prompt as plain prose. The role version is a hash over every file in the directory and the skills it pins, and every attempt records it. The loader reads roles only from the factory repository, so a file of the same name in a target repository has no effect. A role file describes and never grants: it names no model, provider, tool permission or rule row, and it holds no repository facts. The first roles are `builder` for code and repairs, `investigator` for read-only fact finding and `observer` for extracted fields, narrow typed answers and C6 proposals.

## Acceptance fixtures

- `MR12`: No effect; the factory's role is used

## Dependencies

M0-03

## Declared files

All in `transistir/factory-runtime`.

- `roles/builder/role.toml`: the builder's inputs, output schema, and pinned skills; its eval suite is added by M2-20
- `roles/builder/prompt.md`: the builder's prompt, as plain prose
- `roles/investigator/role.toml`
- `roles/investigator/prompt.md`
- `roles/observer/role.toml`
- `roles/observer/prompt.md`
- `roles/role.schema.json`
- `crates/registry/src/roles.rs`: the role loader; the version hash over the directory and its pinned skills; a file outside the factory repository is never read
- `crates/ledger/src/event.rs`: every attempt records its role version
- `crates/conformance/tests/part13_registry.rs`: the `MR12` test

## Out of scope

- Running suites, and the check that blocks a role PR until they pass: M2-20.
- Other roles: each is added by the issue that first uses it.
- Scorers: E3-06.

## Size

S: under 150 changed lines. Three role directories of two short files, one schema, one loader module and one fixture test.
