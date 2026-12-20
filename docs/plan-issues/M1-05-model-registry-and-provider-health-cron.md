# M1-05 Model registry and provider health cron
Labels: milestone:M1, part:13, size:M

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Registry entry, Discovery and requalification, Freshness, Route decisions and Provider cron. Reservations on plan windows wait for M2-01.

## Goal

This PR delivers `registry.toml` with its loader, the provider health cron and the pure route decision, and keeps the existing Python discovery scripts as adapters. The registry lists each combination of model, provider, harness and settings with its tier and roles, joined with the stage each has reached from the ledger, per entry version, role version and prompt variant; a discovered entry does nothing until it is promoted. Every 5 minutes the cron checks health and quota per provider and marks what is rate-limited or down. The route decision picks the cheapest qualified entry that the policy's data rules allow for the task's class, and records every rejected candidate with its reason. The file holds identity, settings and tier; stages, health, quota and statistics are ledger records. An entry that names a role with no definition makes the whole configuration set refused.

## Acceptance fixtures

- `MR1`: Discovered; no real work
- `MR4`: Only providers whose policy allows the private class are eligible
- `MR5`: Marked rate-limited; tasks rerouted
- `PO7`: The whole set is refused; the old one stays
- `MR21`: Routed for default reviews only
- `MR22`: Treated as discovered; not routed until it qualifies again
- `MR8`: Same entry and the same rejected candidates with the same reasons

## Dependencies

M0-03, M0-09

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- Settings repository, `registry.toml`: the first registry
- `registry.schema.json`
- `crates/registry/Cargo.toml`
- `crates/registry/src/lib.rs`: load the registry; immutable entry ids and content hashes; join the role stages the ledger holds
- `crates/registry/src/health.rs`: health and quota checks every 5 minutes, rate-limited and down marks, freshness rules
- `crates/registry/src/discovery.rs`: daily discovery through `model-catalog-discover.py` and `model-detect-new.py`; entries start as discovered
- `crates/registry/src/route.rs`: the pure route decision with its rejected candidates and input hash
- `crates/ledger/src/records.rs`: the Route decision record with its qualification key, and the role-stage records
- `crates/conformance/tests/part13_registry.rs`: the fixture tests

## Out of scope

- CodexBar readings and quota reservations: M2-01 (`MR6`).
- Harness adapters and requalification after a version change: M2-02 (`MR7`).
- Shadow evaluation and promotion: E3-07 and E5-02 (`MR2`, `MR3`).

## Size

M: under 400 changed lines. One TOML file, one loader, two small cron jobs, one pure route function and seven fixture tests.
