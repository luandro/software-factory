# M2-14 Basic security track and secret-leak stop
Labels: milestone:M2, part:16, size:S

## Part

[Part 16](../../spec/16-security-track.md), Security track: Decision rules (rows SE1, SE3 and SE5) and Behaviour 3, 5 and 6.

## Goal

This PR delivers the rows of the security track that the build loop needs; security items stay private and nothing about them is posted publicly. A breach or a leaked secret becomes a security incident at P0 and pages a person; the factory only gathers facts. A leaked secret inside a running task stops that task, revokes its access through the incident path and pages. A dependency advisory with a fixed version becomes a routine patch that may run on autopilot when policy allows.

## Acceptance fixtures

- `SC1`: SE1 page; no public issue
- `SC3`: SE3; autopilot if policy allows
- `SC5`: SE5; task stopped; page

## Dependencies

M0-07, M1-01

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- `crates/rules/src/security.rs`: the pure walk over the rows SE1, SE3 and SE5
- `crates/control-plane/src/security.rs`: classification, the secret-leak stop path and the `security.*` events
- `crates/broker/src/dataguard.rs`: a registered secret found in a request or a log is reported to the control plane
- `crates/ledger/src/records.rs`: security items stored with sensitivity security
- `crates/adapters/src/github.rs`: read dependency advisories and secret-scanning alerts
- Settings repository, `policy/factory.toml`: which providers may see security work, and whether dependency patches run on autopilot
- `crates/conformance/tests/part16_security.rs`: the fixture tests

## Out of scope

- The private vulnerability track in a security advisory fork, and patches that need code changes: E3-04 (`SC2`, `SC4`).
- Pages on every owner channel: E3-03. This PR records the page.
- Specialist security review: E3-02.

## Size

S: under 150 changed lines. Three rows, one stop path and three fixture tests.
