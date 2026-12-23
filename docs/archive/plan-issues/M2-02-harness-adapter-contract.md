# M2-02 Harness adapter contract and baseline adapters
Labels: milestone:M2, part:13, size:M

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Harness adapters, and the first row of Discovery and requalification.

## Goal

This PR delivers the harness adapter contract and the three baseline adapters: Claude Code, Codex and OpenCode. An adapter is declared with typed fields (executable path and version, how the prompt is passed, model flags, timeouts, exit-code mapping) and no free-form command templates, and it must provide `probe`, `start`, `observe`, `cancel`, `collect`, `usage` and `reconcile` or it stays disabled. Every adapter runs inside the attempt's sandbox and calls models only through the credential broker. When a harness binary changes version, its entries leave production until smoke, and the role's eval suite once it has one, pass again. A harness's own permission prompt is refused at once and recorded, so a lane never waits for an answer nobody can give. `collect` also returns the attempt's friction notes (owner, 2026-12-14): at most 5, each 20 words or fewer, each with a kind (`navigation`, `checks`, `standards`, `tools`, `info`, `other`). They are stored in the ledger as agent-written fields, counted per kind in the daily digest, and read by the corrections-to-checks epic (E3-05).

## Acceptance fixtures

- `MR7`: Its entries leave production until smoke, and the role's suite once it has one, pass again, also when one of them was the role's only production entry; no new owner approval is needed
- `MR18`: Refused at once and recorded; the lane does not wait
- `MR9`: Asked again; nothing invalid stored

## Dependencies

M0-07, M1-05

## Declared files

All in `transistir/factory-runtime`.

- `crates/adapters/src/harness.rs`: the adapter contract, one method per verb; a missing method keeps the adapter disabled
- `crates/adapters/src/harness/claude_code.rs`, `codex.rs` and `opencode.rs`: the baseline adapters
- `crates/adapters/src/harness/outcome.rs`: the attempt outcomes of [part 13](../../spec/13-model-registry-and-provider-cron.md)
- `crates/registry/src/requalify.rs`: probe harness versions hourly; a change moves the affected entries out of production
- `crates/registry/src/smoke.rs`: the fixed smoke suite, run in a sandbox
- `crates/conformance/tests/part13_registry.rs`: the `MR7`, `MR9` and `MR18` tests

## Out of scope

- The challenger harnesses Pi and mini-swe-agent from [docs/stack.md](../../docs/stack.md): no issue in this plan adds them.
- The sandbox the adapters run in: M2-05.
- The build router that picks an entry: M2-09.
- Shadow evaluation and promotion: E3-07 and E5-02.

## Size

M: under 400 changed lines. One contract, three adapters that share most of their code, one requalification job and three fixtures.
