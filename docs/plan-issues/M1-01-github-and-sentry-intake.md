# M1-01 GitHub and Sentry intake
Labels: milestone:M1, part:01, size:M

## Part

[Part 01](../../spec/01-intake-and-sources.md), Intake and sources: Sources, Inputs and the work item, Authorization and revocation, and Failure and recovery. The maintenance cron and backlog grooming wait for E5-03.

## Goal

This PR delivers the intake station: a Rust service that receives GitHub issue webhooks and Sentry alert webhooks, polls GitHub every 15 minutes for what a dropped webhook missed, and writes every item to the ledger as a work item exactly once. Each item is normalized, deduplicated by `dedupe_key`, marked public, private or security, and bound to a hash of its content as received. Issue text is stored as data and never as instructions. Nothing reaches the rest of the factory until it is written here.

## Acceptance fixtures

- `IN1`: One work item; second is `intake.duplicate`
- `IN2`: Work item marked human-written; triage skipped
- `IN3`: Stored as security, nothing posted publicly
- `IN4`: No change to policy, permissions or routing
- `IN5`: Item appears within 15 minutes as `intake.reconciled`
- `IN7`: Dispatch stopped; the spec loop re-approves first
- `IN8`: Lane stopped, evidence kept, claims released

## Dependencies

M0-01, M0-04

## Declared files

In `transistir/factory-runtime` unless another repository is named.

- `crates/adapters/src/github.rs`: GitHub App client; signature-checked webhooks, paged polling, re-read of an issue by id
- `crates/adapters/src/sentry.rs`: the Sentry alert webhook client
- `crates/control-plane/src/intake.rs`: normalize, deduplicate, mark sensitivity and write the `intake.*` events
- `crates/control-plane/src/main.rs`: the webhook listener and the 15-minute poll
- `crates/ledger/src/records.rs`: the work item and issue record (`dedupe_key`, `author_kind`, `sensitivity`, `revision`)
- each target's `.factory/policy.toml`: its connected sources (`luandro/guia-la` first)
- `crates/conformance/tests/part01_intake.rs`: the fixture tests

## Out of scope

- Triage of machine-made items: M1-02.
- The maintenance cron, its weekly caps and backlog grooming: E5-03 (`IN6`, `IN9`).
- Chat requests through Hermes: E3-03.

## Size

M: under 400 changed lines. One station module, two thin API clients and seven fixture tests against fake webhooks.
