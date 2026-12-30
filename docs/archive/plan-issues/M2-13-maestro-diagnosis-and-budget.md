# M2-13 Maestro diagnosis, escalation and budget enforcement
Labels: milestone:M2, part:14, size:M

## Part

[Part 14](../../spec/14-maestro.md), Maestro: The ladder (rungs 3 and 6), Kinds of failure and who handles them, and Behaviour. The budget rules are in [part 03](../../spec/03-issue-pool-and-dispatcher.md) and [part 07](../../spec/07-build-loop-and-checks.md).

## Goal

This PR completes the Maestro slice M2 needs. When a retry fails again and the cause is unknown, a cheap read-only agent diagnoses it and may fix the environment for all lanes. When attempts run out, Maestro sends the person a self-contained summary with two or three options and a recommendation. It also enforces the issue budget: when the budget is used up the issue goes straight to the person, with no retry, diagnosis or re-plan, and an evidence-based P1 gets one grace extension from the reserve first.

## Acceptance fixtures

From [part 14](../../spec/14-maestro.md):

- `MA3`: Rung 3 diagnose; environment fixed; resume
- `MA4`: Rung 6 message with summary and options
- `MA8`: Evidence-based P1: owner asked at once, one grace extension equal to its original budget, debited from the urgent reserve, then parks; aged P1: parks with no grace; P0: continues under its emergency limits

From [part 03](../../spec/03-issue-pool-and-dispatcher.md):

- `PL8`: One reservation succeeds; the other parks; only one grace extension is recorded and nothing is spent twice

## Dependencies

M2-01, M2-12

## Declared files

All in `transistir/factory-runtime`.

- `crates/maestro/src/diagnose.rs`: rung 3; the read-only diagnosis agent and the environment fixes it may apply
- `crates/maestro/src/escalate.rs`: rung 6; the summary with options; attempts counted against the limit per priority
- `crates/maestro/src/budget.rs`: a used-up budget goes straight to rung 6; the single grace extension for an evidence-based P1
- `crates/rules/src/dispatch.rs` and `crates/rules/src/build.rs`: the budget check before a lane opens and before an attempt
- `crates/ledger/src/reservation.rs`: the original allowance and each increase kept apart
- `crates/adapters/src/investigator.rs`: the read-only agent used for diagnosis
- `crates/conformance/tests/part14_maestro.rs` and `crates/conformance/tests/part03_pool.rs`: the fixture tests

## Out of scope

- Changing the approach and re-planning: E5-04.
- Delivering the summary through the digest or Telegram: E3-03. This PR records it as a request.
- Security incidents that run past their budget: M2-14 covers their classification.

## Size

M: under 400 changed lines. Three modules on the existing Maestro crate, two one-line checks in the routers and four fixture tests.
