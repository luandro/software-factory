# 07 Build loop and checks

In each lane, the build router picks who writes the code, and a set of independent checks proves the change works before any reviewer spends time on it. The builder never judges its own work.

## Responsibility

- **Owns:** choosing the builder per attempt, running attempts in the lane's sandbox, checkpoints, the verification plan, the scope judge, CI rounds, and climbing the ladder.
- **Does not own:** outages and stuck work (Maestro, [part 14](14-maestro.md)), review ([part 08](08-review-loop.md)), pushing or merging (permit gate and merge).

## Inputs

The task, its WorkSpec slice and acceptance tests; priority and whether it is evidence-based; the issue's remaining budget; the issue's size ([part 04](04-classifier-router.md)); test strength for the touched area; risk of the touched paths; qualified models and their health from the registry; attempts so far and their failure reasons; repository context (rule files, commands, tool set).

## Decision rules: who builds

First match wins, walked in the order below ([part 12](12-policy-file.md)): the budget first, then faults and real failures before the starting rung is chosen, and risk before cheapness.

| Id | If | Then |
| --- | --- | --- |
| B7 | The issue's budget is used up, the next attempt spends quota, and it is not P0, a security incident, or an evidence-based P1 within its one grace extension | Hand to Maestro to park the issue and ask; no retry, diagnosis or re-plan |
| B6 | Provider down or rate-limited | Hand to Maestro: equivalent model or wait |
| B5 | The same check failed twice for real | Move up one rung; if that would leave a free pool for a paid plan, wait for the owner's choice |
| B1 | Mechanical change (rename, version bump, codemod) | Script or codemod, no model |
| B2 | P0 or P1 and evidence-based, reserve left in a frontier plan window | Frontier first, from the 30% window reserve |
| B4 | Weak tests, a risky area, or size L | Frontier first |
| B3 | Strong acceptance tests exist for this task | Cheapest qualified model first |

**Strong tests** means: the task's acceptance tests exist, fail on current main where they should, and line coverage of the declared files meets the policy threshold. Mutation score on changed files is added later, once it runs fast enough. Measured by the verifier, not claimed by the builder.

## Decision rules: checks (all required, in order)

These are gates, not a router: every check runs, in this order, on every candidate.

| Id | Check | On failure |
| --- | --- | --- |
| G0 | Shift-left tools the builder may call any time: lint, type check, unit tests of touched files | Builder fixes; not counted as an attempt |
| G1 | Bugs: the reproducing test fails before the fix and passes after | Attempt failed |
| G2 | Full pinned suite passes; no test removed, skipped or weakened | Attempt failed. Exception: a test the WorkSpec names, which passes here and asks the owner before the merge (M2) |
| G3 | Scope judge: the diff touches only declared files and only what the spec asked | Veto; builder undoes the extra changes |
| G4 | At most 2 CI rounds on the fork | Maestro takes over |

## Behaviour

1. **Start** in a fresh sandbox from a warm image of the repository (dependencies installed, caches primed), on a branch from the current base.
2. **Context:** the builder receives the WorkSpec slice, acceptance tests, repository rule files and a curated tool set, not the whole conversation history.
3. **Checkpoint** after every meaningful step: a work-in-progress commit pushed by the control plane to the factory fork (`factory/wip/<task>`). Any attempt can resume from the last checkpoint.
4. **Verify** in a separate verifier sandbox, using the pinned plan from the approved spec and the base branch, never files from the candidate.
5. **Scope judge** compares the diff to declared files and the spec; a cheap model explains, but the file check is deterministic.
6. **Push** the verified candidate to the factory fork and open or update the PR (when a free model wrote any part of its history, only after the senior check accepts this exact commit, [part 08](08-review-loop.md)), through the permit gate ([part 17](17-execution-environment.md)).
7. **Climb** only on real failures (B5); a failure caused by the environment or provider is not the task's fault. A build on a free pool ([part 13](13-model-registry-and-provider-cron.md#model-source)) never climbs out of it for a paid plan without the owner's choice. A failed smoke run is not a failed build: it never counts toward B5.

## Evidence formats

**Verification plan.** Pinned before the candidate runs and reused after it, so the candidate cannot change it: the command, working directory, test runner and parser, scope, base commit, hash of the repository's configuration, sandbox profile, the checks selected and the list of tests that existed before. The verifier finds the real test runner and parses its machine output; a project script is not assumed to be comparable. If the command, runner, parser, scope or configuration differs between before and after, the evidence is not comparable and the candidate is not accepted.

**Test list rule.** Every test in scope before the change must still run and pass after it. A missing, skipped, newly ignored or edited baseline test without approval fails G2. A new test that fails is a new failure, not a regression.

**Base result.** The full run on the base is made once and reused for every candidate on that base. It is reused only when the repository, base commit, verification plan, image digest, toolchain hash, environment variables, processor architecture, kernel version and sandbox profile are all the same. The control plane stores it only from a node trusted to verify ([part 20](20-nodes-and-council.md)); a worker can neither read nor write it. Only a GREEN report is stored; when the base is not GREEN, it runs again for every candidate. When the candidate fails a test that passed in a reused result, the base runs again before the candidate is judged, so a flaky test is not blamed on it. If the base now fails the same test for the same reason, the stored result is dropped and Maestro handles it as a baseline problem; that spends no build attempt, but it does not satisfy G2 either.

**Gate report.** For every candidate: the required checks, the ones attempted and any skipped, each command with its environment and toolchain hashes and exit status, and one result: GREEN, RED or MISCONFIGURED. A required check with no verdict, or a skipped or neutral status, is MISCONFIGURED, never a pass.

**Proof report (bugs only, G1).** The reproducing test is run on the base and on the candidate in a throwaway verifier sandbox, never by reverting the patch in the lane's checkout. Only the test files that hold it run, not the whole suite; it runs before the full run on the candidate, so a fix without proof is refused early. Result: PROVEN (fails on base for the expected reason, passes on the candidate), FAILED (passes on base), UNPROVEN (fails on base for an unrelated reason such as an import error) or MISCONFIGURED. Other task types record NOT_APPLICABLE; a migration instead needs its WorkSpec oracle to pass.

**Evidence manifest.** One per attempt, hashed and bound to the exact candidate: task, plan and policy versions; base, candidate and diff hashes; registry entry and served model; sandbox and verifier identities; role version and prompt variant (for a script with no model, the script and its version instead of entry, model, role and prompt); prompt, spec and acceptance hashes; commands, times and exit statuses; gate and proof reports with test lists; review verdicts; artifact hashes and sizes; the usage receipt. Artifacts are read only from inside the run's directory: symlinks, hard links, special files, oversize archives and hash mismatches are quarantined and block acceptance.

**Where evidence lives.** A verification result counts only once its gate and proof reports and test lists are committed in the ledger, and a review result only once its verdict is, so they survive the loss of a node. Acceptance requires the complete evidence manifest. Larger files, such as videos and logs, stay on the node that made them, with their hashes in the manifest. Whoever reads one checks its hash. If a file is needed and is gone or differs, that result is dropped and the check runs again; a stored hash alone proves nothing.

## Outputs

`build.dispatch` (rung, model, rule), `checkpoint.saved`, `verify.green` or `verify.red` with failing checks, `scope.veto`, `build.escalate`, `ci.round`.

## Who does the work

Scripts for B1 and all checks; free, cheap, mid or frontier builders by the ladder; a cheap model to phrase scope-judge findings.

## People

Never during build.

## Never

- Skip, delete, mark flaky or weaken a test to get green.
- Let a candidate change CI, verifier or test configuration and be judged by its own changes (it is judged by the base's rules and needs a protected-change grant).
- Give the builder push rights, secrets or the verifier's results before it submits.

## Failure and recovery

Red checks: retry with the failure attached, then climb (B5). Flaky test suspected: the verifier re-runs it on base; if it also fails on base, it is a baseline problem recorded for Maestro, not the task's failure. Crash: resume from the checkpoint.

## Dials

Ladder per task type; frontier reserve share; CI rounds (2); attempts per rung (2); test-strength thresholds; tool set per repository.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| BU1 | P1 evidence-based bug, reserve 12% used | Frontier first (B2) |
| BU2 | Low-priority task with strong tests | Free model first (B3) |
| BU3 | Free model fails the same test twice | Next rung (B5); from a free pool to a paid plan only by the owner's choice |
| BU4 | 429 from provider | Maestro event, no rung change |
| BU5 | Diff renames variables in an undeclared file | Scope veto (G3) |
| BU6 | Candidate deletes a failing test | G2 fails; attempt rejected |
| BU7 | Candidate edits the CI workflow | Judged under base rules; held for protected-change grant |
| BU8 | Worker killed mid-attempt | Resumes from last checkpoint |
| BU9 | Candidate changes the test command in package.json | Verifier uses the pinned plan; evidence not comparable; not accepted |
| BU10 | Required check reports neutral | Gate report MISCONFIGURED; not a pass |
| BU11 | Reproducing test fails on base with an import error | Proof report UNPROVEN; G1 not met |
| BU12 | UI change verified by the simulated user | Evidence bundle with video, 390 px screenshots, trace and console errors; manifest hashes match its files |
| BU13 | UI change whose simulated-user flow fails, logs a console error or has no bundle | Not accepted; does not reach review |
| BU14 | Candidate removes or loosens an assertion in an existing test the WorkSpec does not name | Weakened-test check fails; attempt rejected |
| BU15 | Candidate adds `.skip` to an existing test | Weakened-test check fails; attempt rejected |
| BU16 | A second candidate on the same base, with the same plan, image and toolchain | The stored base result is used; only the proof and the candidate run |
| BU17 | The warm image now has another digest than when the base result was stored | The base runs again |
| BU18 | A candidate fails a test that passed in the stored base result; the base, run again, fails it for the same reason | The stored result is dropped and Maestro takes the baseline problem; no build attempt is spent, and the candidate is not accepted until the test passes |

## Decisions

- The base result is reused and the proof runs only its own tests (proposed 2026-12-24). In the first live run the build took under 1 minute of about 17, and most of the rest was three full test runs.
- Test strength starts as line coverage of declared files plus acceptance tests that fail on main; mutation score is added later.
- The harness is part of each registry entry ([part 13](13-model-registry-and-provider-cron.md)) and is shadow-tested together with its model; any harness must route model calls through the credential broker.
- The simulated user (M2-18) is adopted: a Playwright driver walks the feature-map flows a change touches and writes the proof-of-work bundle; a failed flow, a console error or a missing bundle on a UI change blocks review (owner, 2026-12-11).
- A deterministic weakened-test check compares every edited test file with base; removed or loosened assertions, skips, deleted cases, unexplained snapshot updates and raised timeouts or retries fail it unless the WorkSpec names that test. A model may phrase the finding, never decide it (owner, 2026-12-14). When the WorkSpec names the test, the check passes but still records `test_weakened` with the lines, and the merge router then asks the owner (M2, [part 09](09-merge-router-and-queue.md)).
