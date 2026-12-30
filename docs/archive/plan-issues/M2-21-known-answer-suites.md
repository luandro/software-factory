# M2-21 Known-answer suites for investigator, observer and scope judge
Labels: milestone:M2, part:13, size:S

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Eval suites, rule 2 (facts decide).

## Goal

This PR adds the suites of the three cheap roles that M2 uses for real work. Each task has a known answer taken from decisions already made on `luandro/guia-la`, so no model judges another. Once an entry passes its suite and the owner approves it, the role no longer depends on the M1 exception that lets the investigator and observer work after a smoke test only.

## Acceptance fixtures

- needs fixture: an entry that gives a wrong known answer in any run of a known-failure case does not pass, for each of the three suites.

## Dependencies

M2-08, M2-20

## Declared files

All in `transistir/factory-runtime`.

- `evals/investigator/`: facts to find in the repository at a pinned commit
- `evals/observer/`: fields and narrow typed answers to extract, and C6 proposals with the type and priority the owner chose
- `evals/scope-judge/`: diffs with and without undeclared changes, and the fields each finding must contain
- `crates/conformance/tests/part13_registry.rs`: the test for the new fixture

## Out of scope

- The runner: M2-20.
- Suites for roles first used in M3 or later: each comes with the epic that first uses the role.

## Size

S: under 150 changed lines besides the task files. Three suites and one fixture test.
