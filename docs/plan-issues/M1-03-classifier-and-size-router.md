# M1-03 Classifier and size router
Labels: milestone:M1, part:04, size:M

## Part

[Part 04](../../spec/04-classifier-router.md), Classifier router: When it runs, Decision rules, Size rules and Behaviour. The table is walked once for type and once for priority, as [part 12](../../spec/12-policy-file.md) describes under Rule rows.

## Goal

This PR delivers the classifier router: type, priority, size, the evidence-based flag and the initial obligations, all set by rules from facts. clairic and clef supply facts with a confidence; a cheap model may propose a missing type or priority, and only row C6 decides whether to take it. A model-proposed priority is never evidence-based, so it never unlocks the frontier reserve. Human labels override type and size and may raise or lower priority; every override is recorded with who made it.

## Acceptance fixtures

- `CL1`: Bug, P1, evidence-based (C2, C3)
- `CL2`: Maintenance, P3 (C4)
- `CL3`: C6 proposal, not evidence-based
- `CL4`: P1 by C6, not evidence-based; frontier reserve still denied
- `CL5`: Lowered, recorded as their decision
- `CL6`: Obligation "specialist review" added
- `CL7`: Size S (SZ3)
- `CL8`: Lines read as over 150: size M (SZ2)
- `CL9`: Size L (SZ1)
- `CL10`: Cautious default by C6: bug, P2; owner asked in the digest
- `CL11`: Not taken; cautious default P2 by C6; owner asked

## Dependencies

M0-02, M0-03, M0-09, M1-02

## Declared files

In `transistir/factory-runtime` unless marked as the settings repository.

- `crates/rules/src/classify.rs`: the pure walk for type and for priority; obligations only accumulate
- `crates/rules/src/size.rs`: the size table; a low-confidence fact reads as its more cautious value
- `crates/control-plane/src/classify.rs`: gather facts, ask for a proposal, apply human labels, write `classify.done`
- `crates/adapters/src/judge.rs`: `judge.py` kept as an advisory adapter behind the rules
- `crates/adapters/src/sentry.rs`: Sentry counts per issue
- Settings repository, `policy/factory.toml`: the `[size]` section and the priority threshold
- `crates/conformance/tests/part04_classifier.rs`: the fixture tests

## Out of scope

- Queue order and dispatch: M1-04.
- The spec loop, which uses size to pick who writes the spec: E3-01.
- The planner, which uses size to pick one task or several: M2-03 and E4-02.
- Sending the digest: E3-03. This PR only records the question a low-confidence proposal raises.

## Size

M: under 400 changed lines. Two small tables, one station module and eleven fixture tests.
