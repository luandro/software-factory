# M2-20 Eval suite runner
Labels: milestone:M2, part:13, size:M

## Part

[Part 13](../../spec/13-model-registry-and-provider-cron.md), Model registry and provider cron: Eval suites, the Tested, then merged rule under Role definitions, and the First entry paragraph. The Eval result record is in [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers `evals/`, its two schemas and the runner. A suite is the repeatable test of one role. `evals/<suite>/suite.toml` names the role, the lowest pass rate it accepts, the runs per task and the task list; each task names its repository and starting commit as a full 40-character SHA, the input the role receives, the check or known answer that decides success, the data class and whether it is a known-failure case. A run compares the configurations named when it starts, which differ in the registry entry or the role version, with everything else fixed. Each task runs at least 3 times per configuration, and an incomplete run is never a pass. A suite passes only when the pass rate is at or above its floor, every run of every known-failure case passes, and the result is no worse than the comparison: the same entry on the current role version for a role change, or the cheapest production entry for a new entry. Runs happen in sandboxes on soak quota, with no private data or secrets and no external effects, and the model sees only what its role receives in real work. Each result is written to the ledger as `eval.completed`.

Once a role has a suite, its PR cannot merge until smoke and the suite pass on its head, for every variant in use, for at least one production entry or, where there is none, one canary or proposed entry, and until then the old version builds. This PR makes that check a required one. The first suites are the builder's, with tasks from `luandro/guia-la`, and small ones with known answers for the investigator, the observer and the scope judge, which M2 uses for real work. A role with no production entry gets one when an entry passes smoke, reaches the suite's floor, passes every known-failure case and the owner approves the result.

## Acceptance fixtures

- `MR11`: The PR cannot merge until smoke and the suite pass on its head; until then the old version builds
- `MR13`: Suite refused
- `MR14`: Suite not passed; the PR cannot merge
- `MR19`: The PR cannot merge
- `MR20`: The whole set is refused

## Dependencies

M0-09, M2-01, M2-02, M2-05, M2-07, M2-08

## Declared files

All in `transistir/factory-runtime`.

- `evals/builder/suite.toml`: the builder suite: the role, its floor, the runs per task and the task list
- `evals/builder/tasks/`: the guia-la tasks, each on a starting commit given as a full 40-character SHA
- `evals/investigator/`, `evals/observer/` and `evals/scope-judge/`: the small known-answer suites
- `evals/suite.schema.json`
- `evals/task.schema.json`
- `crates/registry/src/evals.rs`: the runner; compare the named configurations, at least 3 runs per task, the floor and the known-failure rule, in a sandbox on soak quota
- `crates/registry/src/roles.rs`: the check on a role PR; smoke and the role's suite run on the PR's head, and the PR cannot merge until every variant in use has a passing entry, as part 13 says
- `crates/ledger/src/records.rs`: the Eval result record and `eval.completed`
- `crates/conformance/tests/part13_registry.rs`: the `MR11`, `MR13`, `MR14`, `MR19` and `MR20` tests

## Out of scope

- Continuous shadow replay and promotion: E5-02.
- The reviewer suite and the scorers: E3-06.

## Size

M: under 400 changed lines. Four suites with their tasks, two schemas, one runner, the check on a role PR and five fixture tests.
