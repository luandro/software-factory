# M2-20 Eval suite runner
Labels: milestone:M2, part:13, size:M

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Eval suites, Evaluation jobs and First entry. The Eval result and Evaluation allowance records are in [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers `evals/`, its two schemas, the runner and the builder's suite. A suite is the repeatable test of one role. `evals/<suite>/suite.toml` names the role, the lowest pass rate it accepts, the runs per task and the task list. Each task names its repository and starting commit as a full 40-character SHA, the prompt variant it tests, the input the role receives, the check or known answer that decides success, the data class and whether it is a known-failure case.

A run compares the configurations named when it starts, with everything else fixed, and runs each task at least 3 times per configuration. An incomplete run is never a pass. A suite passes only when the pass rate is at or above its floor, every run of every known-failure case passes, and the result is no worse than the comparison part 13 names. Each result is written to the ledger as `eval.completed`, with the full qualification key of every configuration.

Runs are evaluation jobs: sandboxed, with no private data, secrets or external effects, reserved against the evaluation allowance and never against an issue's budget. The model sees only what its role receives in real work. A role or variant with no production entry gets its first roster, at most one entry per tier and per needed model family, when those entries pass smoke and the suite and the owner approves them in one decision.

## Acceptance fixtures

- `MR13`: Suite refused
- `MR20`: The whole set is refused
- `MR24`: May merge once the active variants pass; the new variant is never routed until cases exist and an entry qualifies
- `MR26`: The job waits for the next window; no issue's budget is charged
- `MR28`: Climbs the ladder; no first-entry shortcut
- `MR29`: The owner approves the roster in one decision; all three enter production

## Dependencies

M0-09, M2-01, M2-02, M2-05, M2-07

## Declared files

All in `transistir/factory-runtime`.

- `evals/builder/suite.toml`: the role, its floor, the runs per task and the task list
- `evals/builder/tasks/`: the guia-la tasks, each on a full 40-character SHA
- `evals/suite.schema.json`
- `evals/task.schema.json`
- `crates/registry/src/evals.rs`: the runner, the passing rule and first entry
- `crates/ledger/src/records.rs`: the Eval result record and `eval.completed`
- `crates/conformance/tests/part13_registry.rs`: the fixture tests

## Out of scope

- The suites of the investigator, observer and scope judge: M2-21.
- The required check on a role PR: M2-22. Until it lands, the owner merges no change to a role that has a suite.
- Further entries after the first roster: E3-07. Continuous shadow replay and automatic promotion: E5-02.
- The reviewer suite: E3-06. Scorers: E5-05.

## Size

M: under 400 changed lines. One suite with its tasks, two schemas, one runner and six fixture tests.
