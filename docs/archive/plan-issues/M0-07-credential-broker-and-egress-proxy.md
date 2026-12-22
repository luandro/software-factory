# M0-07 Credential broker and egress proxy
Labels: milestone:M0, part:17, size:M

## Part

[Part 17](../../spec/17-execution-environment.md), Execution environment: the Credential broker component, and the Network, Data guard and Tokens bullets under Boundaries in detail.

## Goal

This PR delivers the credential broker and its egress proxy as two processes that run under the separate broker user. A worker reaches a model or a package registry only through the broker. The broker checks who is calling, resolves and pins DNS itself, reads each outbound request before it opens TLS, and only then adds the provider credential. This keeps every key on the host and gives the factory one place to allow or refuse egress.

## Acceptance fixtures

- `EX1`: Not present in the sandbox
- `EX2`: Blocked and recorded
- `EX6`: Blocked; the call must go through the credential broker
- `EX7`: Blocked by the broker's address check
- `EX8`: Refused by the data guard before TLS
- `EX9`: Grant revoked and stream closed before claims are released

## Dependencies

M0-05

## Declared files

All in `transistir/factory-runtime`.

- `crates/broker/Cargo.toml`
- `crates/broker/src/lib.rs`
- `crates/broker/src/broker.rs`: hold provider and GitHub credentials; hand out short-lived grants after checking the peer's identity
- `crates/broker/src/proxy.rs`: the allowlist of destinations, DNS pinning and the address check on every connection and redirect
- `crates/broker/src/dataguard.rs`: inspect destination, method, path, size, data class and registered secrets before TLS
- `crates/broker/src/grants.rs`: revoke a run's grants on cancel or fence
- `deploy/factory-broker.service` and `deploy/factory-proxy.service`: the two units, run as the broker user
- `crates/conformance/tests/part17_environment.rs`: the fixture tests

## Out of scope

- A real sandbox around the worker: M2-05. Here a plain test process stands in for the worker, and the isolation fixtures run again behind the sandbox adapter in M2-04 and M2-05.
- Harness adapters that call the broker: M2-02.
- Reading plan windows with CodexBar: M2-01.

## Size

M: under 400 changed lines. Two small network services, four focused modules and six fixture tests.
