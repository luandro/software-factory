# Software Factory Development Plan

This plan covers how `transistir/factory-runtime` implements the specification in [spec.md](../spec.md) and [spec/milestones.md](../spec/milestones.md). No issues are created on GitHub until the owner approves this plan.

## 1. Reuse map

Every row maps one of the 19 specification parts to what already exists in `transistir/factory-runtime` (from `docs/plan-inputs/factory-runtime-inventory.md`). `transistir/skills` was not inspected for this draft.

| # | Part | Existing in `transistir/factory-runtime` | `transistir/skills` | Action | Notes |
| --- | --- | --- | --- | --- | --- |
| 01 | [Intake and sources](../spec/01-intake-and-sources.md) | nothing | not checked | replace | New Rust intake service (webhooks, 15-minute poll, deduplication, crons). |
| 02 | [Triage router](../spec/02-triage-router.md) | nothing | not checked | replace | New pure Rust router; calls a read-only investigator adapter. |
| 03 | [Issue pool and dispatcher](../spec/03-issue-pool-and-dispatcher.md) | `work_ledger.py` (`add_task`, `claim`, `advance`, `recover`, `score_task`) | not checked | replace | Migrate one capability at a time into the Rust pool and dispatcher; keep `work_ledger.py` for Hermes callers until handover. |
| 04 | [Classifier router](../spec/04-classifier-router.md) | `judge/judge.py` (`ask`), `work_ledger.py` (`score_task`) | not checked | adapt | Keep `judge.py` as an advisory adapter behind pure Rust classification and size rules. |
| 05 | [Spec loop](../spec/05-spec-loop.md) | nothing | not checked | replace | New Rust router and WorkSpec store; EGM critics run through the harness adapter. |
| 06 | [Planner router](../spec/06-planner-router.md) | nothing | not checked | replace | New Rust router and deterministic file-overlap checker. |
| 07 | [Build loop and checks](../spec/07-build-loop-and-checks.md) | `eval/eval-harness.sh`, `judge/work-done-check.py`, `judge/auto-resume.sh` | not checked | adapt | Keep `eval-harness.sh` for deterministic probes; replace `work-done-check.py` and `auto-resume.sh` with the Rust build router and independent verifier. |
| 08 | [Review loop](../spec/08-review-loop.md) | `judge/pr-ready-wait.sh`, `judge/judge.py` (`ask`) | not checked | adapt | Adapt `pr-ready-wait.sh` readiness logic and `judge.py` as advisory; Rust owns the review router and findings. |
| 09 | [Merge router and queue](../spec/09-merge-router-and-queue.md) | nothing | not checked | replace | New Rust merge router, serial merge queue, and GitHub destination guard. |
| 10 | [Watch](../spec/10-watch.md) | nothing | not checked | replace | New Rust 24-hour watch, Sentry/deploy linker, revert PR builder, and dead-man switch ping. |
| 11 | [Ledger](../spec/11-ledger.md) | `work_ledger.py` (`conn`, `add_task`, `claim`, `advance`, `recover`, `export_json`, `ensure_columns`), `reboot-reconcile.sh` | not checked | replace | Replaced by the Rust SQLite WAL ledger (`crates/ledger`, parallel spike on `m0-ledger-spike`). |
| 12 | [Policy file](../spec/12-policy-file.md) | nothing | not checked | replace | New Rust TOML loader, JSON Schema validator, and rule-row loader. |
| 13 | [Model registry and provider cron](../spec/13-model-registry-and-provider-cron.md) | `model-catalog-discover.py` (`fetch_openrouter`, `fetch_nvidia`), `model-bench-fetch.py` (`fetch_leaderboard`, `resolve`), `model-classify.py` (`call_classifier`, `validate`), `model-detect-new.py` (`load_catalog`), `model-staleness-check.py`, `catalog-diff-gate.py` (`gate_provider`, `price_move_exceeds`), `factory-detect.py` (`detect`), `runtime_state.py` (`acquire`, `release`, `available`, `snapshot`) | not checked | reuse | Reuse the Python discovery, benchmark, classification, and diff-gate scripts as adapters; adapt `factory-detect.py`; replace `runtime_state.py` with ledger-backed quota reservations. |
| 14 | [Maestro](../spec/14-maestro.md) | `judge/auto-resume.sh`, `reboot-reconcile.sh`, `work_ledger.py` (`recover`) | not checked | replace | Replaced by the Rust Maestro watchdog and 6-rung ladder; `reboot-reconcile.sh` moves into `factory reconcile`. |
| 15 | [Human channel](../spec/15-human-channel.md) | nothing | not checked | replace | New Rust message router, digest builder, `factory` CLI, and Hermes/Telegram adapter. |
| 16 | [Security track](../spec/16-security-track.md) | nothing | not checked | replace | New Rust security router, secret-leak stop path, and private advisory fork workflow. |
| 17 | [Execution environment](../spec/17-execution-environment.md) | nothing | not checked | replace | New Rust permit gate, credential broker, eligibility check, and sandbox adapter (rootless Docker). |
| 18 | [Repository profile and context](../spec/18-repository-profile-and-context.md) | nothing | not checked | replace | New Rust TOML profile loader, context-pack builder, and reflection proposer. |
| 19 | [Visualizations](../spec/19-visualizations.md) | `docs/factory-diagram.html`, `work_ledger.py` (`export_json`) | not checked | adapt | Adapt `export_json` into the Rust atomic state-file exporter; replace `docs/factory-diagram.html` with the static Kanban and zoomable factory map. |

## 2. Work breakdown by milestone

The SK milestone and milestones M0, M1, and M2 are broken into issues that each fit one reviewable pull request (size S under 150 lines, M under 400 lines, L larger with a written reason). The issues in `transistir/factory-runtime` are the only current text; the files under `docs/archive/plan-issues/` are their first drafts. Issues are built in dependency order, not number order. Milestones M3, M4, and M5 are listed as epics only.

### SK: Walking skeleton (first, v0.0.1)

Owner decision, 2026-12-14: the walking skeleton is its own milestone and comes **before** M0. One real `luandro/guia-la` issue goes from intake to a verified PR on `factory-fork/guia-la` in the thinnest form of every stage, and the owner merges it by hand. Each issue below ships a **skeleton slice** first: the safety fixtures listed never thin out (ledger effect intents, permit recheck, credential broker, fork eligibility), and every other fixture of that issue stays in its own milestone, finished there. Triage, classifier and pool are skipped in the skeleton: the owner labels the one issue by hand, and one policy rule sends it to build.

| Issue | Skeleton slice | Fixtures that must pass in SK |
| --- | --- | --- |
| [M0-01](archive/plan-issues/M0-01-ledger-core.md) | Events and effect intents, one writer (the `m0-ledger-spike` branch) | `LG1`, `LG3`, `LG5`, `LG8`–`LG11` |
| [M0-03](archive/plan-issues/M0-03-policy-file-and-schema.md) | Policy file with the one build rule, validated by the schema | `PO1`, `PO2` |
| [M0-04](archive/plan-issues/M0-04-repository-profile-and-guia-la-onboarding.md) | guia-la profile: test command, protected paths, connected systems | `RP1` |
| [M0-05](archive/plan-issues/M0-05-permit-gate-and-pre-effect-recheck.md) | Permit and recheck before the push and the PR; fixed allowances for the issue and for smoke, kept apart | `EX4`, `EX5`, `MR30` |
| [M0-06](archive/plan-issues/M0-06-factory-fork-and-eligibility-check.md) | Factory fork, owner confirmations, eligibility check | `EX3`, `EX11`–`EX17`, `EX19`–`EX21` |
| [M0-07](archive/plan-issues/M0-07-credential-broker-and-egress-proxy.md) | Broker for model calls; the sandbox reaches nothing else | `EX1`, `EX2`, `EX6` |
| [M0-09](archive/plan-issues/M0-09-role-definitions.md) | Builder role only: its prompt is loaded from the factory repository | `MR12` |
| [M1-01](archive/plan-issues/M1-01-github-and-sentry-intake.md) | GitHub intake of one labelled issue (15-minute poll; webhooks and Sentry stay in M1) | `IN2`, `IN4` |
| [M2-02](archive/plan-issues/M2-02-harness-adapter-contract.md) | One harness adapter with one fixed model from policy, and the smoke suite it must pass | covered by SK-01 |
| [M2-05](archive/plan-issues/M2-05-sandbox-adapter-and-warm-image.md) | Rootless Docker per attempt | `EX1`, `EX2` |
| [M2-06](archive/plan-issues/M2-06-guia-la-runner-adapter.md) | Vitest only | `BU9` |
| [M2-07](archive/plan-issues/M2-07-independent-verifier-and-proof-reports.md) | Verifier reruns the tests outside the worker; a plain proof report | `BU6`, `BU10`, `BU11` |
| [M2-10](archive/plan-issues/M2-10-git-checkpoints-and-fork-pr-push.md) | Push to the fork and open the PR (checkpoints stay in M2) | covered by SK-01 |
| [SK-01](archive/plan-issues/SK-01-skeleton-run-on-guia-la.md) | Wire the stations and run one guia-la issue end to end | needs fixture |

**Gate:** SK-01's run passes, the whole run replays from the ledger, and every SK fixture above is green. Then M0 to M2 thicken each stage; M2-17 repeats the walk with every M2 station and measures the M2 gate.

### Ten issues: use it before growing it

Owner decision, 2026-12-22: after SK-01, about 10 real guia-la issues picked by the owner go through the skeleton, one at a time and started by hand. At least one is a planned phase slice, written as an ordinary issue. An item from the M0 to M2 tables below moves forward only when one of these runs fails for lack of it, and the failure is named in its issue. The tables stay as the map of what may come, not as a queue.

| Deferred | What brings it back |
| --- | --- |
| M1-02 triage, M1-03 classifier | Labelling by hand is a measured burden |
| M1-04 pool and priority aging | More than 5 labelled issues wait at once |
| M1-06 state files and Kanban | The CLI's answer to "what happened to this issue" is not enough |
| M2-20, M2-21, M2-22 eval suites | A model or prompt change causes a regression the verifier missed |
| M4 task fences | Two lanes run in parallel |
| Per-repository settings file (M0-10) | The 10 issues are done and a second repository is named |
| Approval card with pictures, links and Telegram approval; previews of factory pull requests | The 10 issues are done, or a merge was approved without a way to try it and turned out wrong |
| Release gate | The 10 issues are done, and M0-10, the merge router (E4-03), the watch (E4-04), autopilot grants (E5-01) and the approval card with previews (E5-06) are built |

One named exception (proposed, takes effect when the owner merges this change): the free builder pool is built now, without a failed run first. It is a slice of M1-05: the model source reader, the price check, automatic smoke and the recorded selection ([part 13](../spec/13-model-registry-and-provider-cron.md#model-source), fixtures `MR32`–`MR41`). The rest of M1-05 stays deferred.

M2-04 is dropped: [part 17](../spec/17-execution-environment.md) adopts rootless Docker. SK-02 is not part of the skeleton; it is an ordinary guia-la issue.

### M0: Foundations (10 issues)

| Issue | Title | Part | Acceptance fixtures | Dependencies | Size |
| --- | --- | --- | --- | --- | --- |
| [M0-01](archive/plan-issues/M0-01-ledger-core.md) | Ledger core | [part 11](../spec/11-ledger.md) | `LG1`, `LG3`, `LG5`, `LG6`, `LG7`, `LG8`, `LG9`, `LG10`, `LG11` | none | M |
| [M0-02](archive/plan-issues/M0-02-snapshot-and-decision-replay.md) | Snapshot and decision replay | [part 11](../spec/11-ledger.md) | `LG4` | M0-01 | S |
| [M0-03](archive/plan-issues/M0-03-policy-file-and-schema.md) | Policy file and schema | [part 12](../spec/12-policy-file.md) | `PO1`, `PO2`, `PO3`, `PO4`, `PO5`, `PO8` | M0-01 | M |
| [M0-04](archive/plan-issues/M0-04-repository-profile-and-guia-la-onboarding.md) | Repository profile and guia-la onboarding | [part 18](../spec/18-repository-profile-and-context.md) | `RP1`, `RP2`, `RP3`, `RP6`, `RP7`, `RP8`, `RP9`, `RP10`, `PO6` | M0-03 | S |
| [M0-05](archive/plan-issues/M0-05-permit-gate-and-pre-effect-recheck.md) | Permit gate and pre-effect recheck | [part 17](../spec/17-execution-environment.md) | `EX4`, `EX5`, `MR30` | M0-01, M0-03 | M |
| [M0-06](archive/plan-issues/M0-06-factory-fork-and-eligibility-check.md) | Factory fork and eligibility check | [part 17](../spec/17-execution-environment.md) | `EX3`, `EX11`–`EX17`, `EX19`–`EX21` | M0-04, M0-05 | S |
| [M0-07](archive/plan-issues/M0-07-credential-broker-and-egress-proxy.md) | Credential broker and egress proxy | [part 17](../spec/17-execution-environment.md) | `EX1`, `EX2`, `EX6`, `EX7`, `EX8`, `EX9` | M0-05 | M |
| [M0-08](archive/plan-issues/M0-08-component-index-and-conformance-harness.md) | Component index and conformance harness | [part 11](../spec/11-ledger.md) | needs fixture | M0-01, M0-03 | S |
| [M0-09](archive/plan-issues/M0-09-role-definitions.md) | Role definitions | [part 13](../spec/13-model-registry-and-provider-cron.md) | `MR12` | M0-03 | S |
| [M0-10](archive/plan-issues/M0-10-settings-in-target-repositories.md) | Settings in target repositories (deferred, not part of the M0 gate) | [part 12](../spec/12-policy-file.md) | `PO9`–`PO22`, `EX22`–`EX24`, `RP1` | M0-03, M0-04, M0-05 | M |

Note: `M0-01` is being prototyped in parallel on branch `m0-ledger-spike` in `transistir/factory-runtime` (`crates/ledger`, `crates/factory-cli`).

### M1: Shadow routing (7 issues)

| Issue | Title | Part | Acceptance fixtures | Dependencies | Size |
| --- | --- | --- | --- | --- | --- |
| [M1-01](archive/plan-issues/M1-01-github-and-sentry-intake.md) | GitHub and Sentry intake | [part 01](../spec/01-intake-and-sources.md) | `IN1`, `IN2`, `IN3`, `IN4`, `IN5`, `IN7`, `IN8` | M0-01, M0-04 | M |
| [M1-02](archive/plan-issues/M1-02-triage-router.md) | Triage router | [part 02](../spec/02-triage-router.md) | `TG1`, `TG2`, `TG3`, `TG4`, `TG5`, `TG6` | M0-02, M0-09, M1-01 | S |
| [M1-03](archive/plan-issues/M1-03-classifier-and-size-router.md) | Classifier and size router | [part 04](../spec/04-classifier-router.md) | `CL1`, `CL2`, `CL3`, `CL4`, `CL5`, `CL6`, `CL7`, `CL8`, `CL9`, `CL10`, `CL11` | M0-02, M0-03, M0-09, M1-02 | M |
| [M1-04](archive/plan-issues/M1-04-issue-pool-and-priority-aging.md) | Issue pool and priority aging | [part 03](../spec/03-issue-pool-and-dispatcher.md) | `PL1`, `PL2`, `PL3`, `PL4`, `PL6`, `PL7`, `LG2` | M0-04, M1-03 | M |
| [M1-05](archive/plan-issues/M1-05-model-registry-and-provider-health-cron.md) | Model registry and provider health cron | [part 13](../spec/13-model-registry-and-provider-cron.md) | `MR1`, `MR4`, `MR5`, `MR8`, `MR21`, `MR22`, `PO7` | M0-03, M0-09 | M |
| [M1-06](archive/plan-issues/M1-06-state-file-exporter-and-static-kanban.md) | State-file exporter and static Kanban | [part 19](../spec/19-visualizations.md) | `VZ1`, `VZ2`, `VZ5`, `VZ6`, `VZ7`, `VZ8` | M0-01, M1-04 | M |
| [M1-07](archive/plan-issues/M1-07-cli-operator-verbs-and-shadow-run.md) | CLI operator verbs and shadow run on guia-la | [part 15](../spec/15-human-channel.md) | `HC6`, `HC7` | M1-04, M1-05, M1-06 | S |

### M2: Build and verify (18 issues, and 3 deferred)

M2-20, M2-21 and M2-22 are not part of M2's scope or gate. They are built only after a model or prompt change causes a regression the verifier missed (owner, 2026-12-22).

| Issue | Title | Part | Acceptance fixtures | Dependencies | Size |
| --- | --- | --- | --- | --- | --- |
| [M2-01](archive/plan-issues/M2-01-codexbar-quota-and-reservations.md) | CodexBar quota reader and reservations | [part 13](../spec/13-model-registry-and-provider-cron.md) | `MR6` | M0-05, M1-05 | S |
| [M2-02](archive/plan-issues/M2-02-harness-adapter-contract.md) | Harness adapter contract and baseline adapters | [part 13](../spec/13-model-registry-and-provider-cron.md) | `MR7`, `MR9`, `MR18` | M0-07, M1-05 | M |
| [M2-03](archive/plan-issues/M2-03-single-task-planner.md) | Single-task planner and declared files | [part 06](../spec/06-planner-router.md) | `PN1`, `PN4`, `PN5` | M0-02, M1-03 | S |
| [M2-05](archive/plan-issues/M2-05-sandbox-adapter-and-warm-image.md) | Sandbox adapter and warm image builder | [part 17](../spec/17-execution-environment.md) | `EX1`, `EX2`, `EX9`, `EX10` | M0-06, M0-07 | M |
| [M2-06](archive/plan-issues/M2-06-guia-la-runner-adapter.md) | guia-la runner adapter | [part 07](../spec/07-build-loop-and-checks.md) | `BU9`, `BU10` | M0-04, M2-05 | S |
| [M2-07](archive/plan-issues/M2-07-independent-verifier-and-proof-reports.md) | Independent verifier and proof reports | [part 07](../spec/07-build-loop-and-checks.md) | `BU6`, `BU9`, `BU10`, `BU11` | M2-05, M2-06 | M |
| [M2-08](archive/plan-issues/M2-08-scope-judge-and-protected-hold.md) | Scope judge and protected-change hold | [part 07](../spec/07-build-loop-and-checks.md) | `BU5`, `BU7` | M0-05, M0-09, M2-03 | S |
| [M2-09](archive/plan-issues/M2-09-build-router-and-rung-climbing.md) | Build router and rung climbing | [part 07](../spec/07-build-loop-and-checks.md) | `BU1`, `BU2`, `BU3`, `BU4` | M2-01, M2-02, M2-07, M2-08 | M |
| [M2-10](archive/plan-issues/M2-10-git-checkpoints-and-fork-pr-push.md) | Git checkpoints and fork PR push | [part 07](../spec/07-build-loop-and-checks.md) | `BU8` | M0-05, M0-06, M2-09 | S |
| [M2-11](archive/plan-issues/M2-11-context-packs-and-tool-sets.md) | Context packs and role tool sets | [part 18](../spec/18-repository-profile-and-context.md) | `RP4` | M0-04, M2-03 | S |
| [M2-12](archive/plan-issues/M2-12-maestro-basic-watchdog.md) | Basic Maestro watchdog (rungs 1-2 and restart) | [part 14](../spec/14-maestro.md) | `MA1`, `MA2`, `MA5`, `MA6`, `MA7`, `PL5` | M2-09, M2-10 | M |
| [M2-13](archive/plan-issues/M2-13-maestro-diagnosis-and-budget.md) | Maestro diagnosis, escalation and budget enforcement | [part 14](../spec/14-maestro.md) | `MA3`, `MA4`, `MA8`, `PL8` | M2-01, M2-12 | M |
| [M2-14](archive/plan-issues/M2-14-basic-security-track.md) | Basic security track and secret-leak stop | [part 16](../spec/16-security-track.md) | `SC1`, `SC3`, `SC5` | M0-07, M1-01 | S |
| [M2-15](archive/plan-issues/M2-15-backup-and-restore-drill.md) | Backup to Cloudflare R2 and restore drill | [part 11](../spec/11-ledger.md) | needs fixture | M0-01 | S |
| [M2-16](archive/plan-issues/M2-16-migration-handover-cli.md) | Migration handover CLI | [part 11](../spec/11-ledger.md) | needs fixture | M0-01, M1-04, M2-01 | S |
| [M2-17](archive/plan-issues/M2-17-walking-skeleton-end-to-end.md) | End-to-end walking skeleton on guia-la | [part 07](../spec/07-build-loop-and-checks.md) | needs fixture | M2-10, M2-11, M2-12, M2-13, M2-14 | S |
| [M2-18](archive/plan-issues/M2-18-simulated-user.md) | Simulated user | [part 07](../spec/07-build-loop-and-checks.md) | needs fixture | M2-06, M2-07 | M |
| [M2-19](archive/plan-issues/M2-19-weakened-test-check.md) | Weakened-test check | [part 07](../spec/07-build-loop-and-checks.md) | needs fixture | M2-06, M2-07 | S |
| [M2-20](archive/plan-issues/M2-20-eval-suite-runner.md) | Eval suite runner | [part 13](../spec/13-model-registry-and-provider-cron.md) | `MR13`, `MR20`, `MR24`, `MR26`, `MR28`, `MR29` | M0-09, M2-01, M2-02, M2-05, M2-07 | M |
| [M2-21](archive/plan-issues/M2-21-known-answer-suites.md) | Known-answer suites for investigator, observer and scope judge | [part 13](../spec/13-model-registry-and-provider-cron.md) | needs fixture | M2-08, M2-20 | S |
| [M2-22](archive/plan-issues/M2-22-role-change-check.md) | Required check on role changes | [part 13](../spec/13-model-registry-and-provider-cron.md) | `MR11`, `MR14`, `MR19`, `MR23`, `MR25`, `MR31` | M2-20 | S |

### M3: Spec and review (epics only)

An epic that first uses a role delivers its definition and a passing smoke run before that role does real work. Its eval suite, the reviewer suite of E3-06 included, waits for a regression the verifier missed (owner, 2026-12-22).

- **E3-01 Spec loop** ([part 05](../spec/05-spec-loop.md)): code-first grounding, batched grill questions, EGM Lite and Full cold critics, WorkSpec hashing and invalidation; for a design question the repository cannot settle, 2 or 3 model families each propose an answer and vote blind, and the owner gets the winner with the votes instead of an open question (owner, 2026-12-14); each WorkSpec has a product part (what must be true for users, which the owner reviews and the simulated user tests against) and a tech part (the shape of the code, which reviewers check) (owner, 2026-12-14) (`SP1`–`SP8`).
- **E3-02 Review loop** ([part 08](../spec/08-review-loop.md)): independent read-only reviewers, review ladder, credible-finding repair loop, bot auto-fix, UI QA checklists; policy rule (owner, 2026-12-14): a code reviewer's model tier is never below the builder's, and cheaper models review only narrow lenses such as style and typos. Each reviewer has one specialty (correctness, security, UX, simplicity, or "real fix or workaround"), and the triage risk picks which run, so low-risk jobs skip security (owner, 2026-12-14) (`RV1`–`RV8`).
- **E3-03 Human channel and Telegram adapter** ([part 15](../spec/15-human-channel.md)): structured messages, daily digest, Hermes Telegram adapter, role routing, senior pre-check, 5-decision backpressure; the daily digest totals estimated cost and minutes per job from M1-06; when an answer can be read two ways, the owner confirms a summary of it, and every other answer reaches workers word for word (owner, 2026-12-22) (`HC1`–`HC5`, `HC8`–`HC10`).
- **E3-04 Private vulnerability track** ([part 16](../spec/16-security-track.md)): GitHub security advisory private forks, frontier-only vulnerability builds, coordinated disclosure (`SC2`, `SC4`).
- **E3-05 Corrections become checks** ([part 08](../spec/08-review-loop.md), [part 18](../spec/18-repository-profile-and-context.md)): each human correction (an edit to a factory PR, a rejected finding or PR, an answer that unblocks a job, a revert) becomes a proposed lint rule, type or test, a repo-wide search for the same mistake, and a reviewed rule note; weekly grouping of review comments into proposed rules; suggest-only, the factory never merges its own rule changes. Owner adopted it on 2026-12-14. Needs fixtures through a spec PR.
- **E3-06 Reviewer suite** ([part 13](../spec/13-model-registry-and-provider-cron.md)): a reviewer suite of diffs with planted defects and clean diffs, counting misses and false alarms apart (`MR15`).
- **E3-07 Further entries after the first roster** ([part 13](../spec/13-model-registry-and-provider-cron.md)): shadow runs on request, canary share and owner-approved promotion, so a new model can join a role before M5 (`MR3`).

### M4: Lanes and merge queue (epics only)

- **E4-01 Parallel lanes and automatic lane rule** ([part 03](../spec/03-issue-pool-and-dispatcher.md)): concurrent lanes with file and domain-rule claims, daily rolling-window lane limit updates (`PL9`–`PL12`).
- **E4-02 Multi-task planner** ([part 06](../spec/06-planner-router.md)): parallel task decomposition, shared-file ordering, feature branches when partial shipping breaks main (`PN2`, `PN3`).
- **E4-03 Merge router in shadow and serial queue** ([part 09](../spec/09-merge-router-and-queue.md)): merge router, serial merge queue, destination guard (`MG1`–`MG10`, `MG22`, `MG23`, `MG32`).
- **E4-04 Post-merge watch and dead-man switch** ([part 10](../spec/10-watch.md)): 24-hour deploy-aware watch, Sentry incident linking, revert PRs, unobserved-window handling, external 10-minute heartbeat; after each deploy the M2-18 simulated user explores the whole app (every feature-map flow, not only the changed ones) and files issues with its evidence bundle for what breaks (owner, 2026-12-14; needs fixture) (`WA1`–`WA7`).
- **E4-05 Reflection PRs** ([part 18](../spec/18-repository-profile-and-context.md)): post-merge context and doc proposals with no-loop guard (`RP5`).
- **E4-06 Zoomable animated factory map** ([part 19](../spec/19-visualizations.md)): live L0/L1/L2 map with station rule-match counts and issue journey replay (`VZ3`, `VZ4`).

### M5: Autopilot (epics only)

- **E5-01 Autopilot grants, pooling and demotion** ([part 09](../spec/09-merge-router-and-queue.md)): owner grants after 4 shadow weeks and 10 clean decisions, dependency-patch pooling, immediate demotion on regression; a repository whose M0-06 readiness report is weak stays suggest-only, and a one-off onboarding run proposes (never merges) the lint rules, feature map and missing tests it needs (owner, 2026-12-14; needs fixture) (`MG11`–`MG17`).
- **E5-02 Shadow evaluation and model promotion** ([part 13](../spec/13-model-registry-and-provider-cron.md)): 5% soak-quota shadow replay, automatic builder promotion on top of E3-07; best-of-N experiment: when a task has strong tests and soak quota is spare, 2 or 3 builds run in parallel and the one that passes with the smallest diff wins, measured against single builds before it is on by default (owner, 2026-12-14; needs fixture) (`MR2`, `MR27`).
- **E5-03 Maintenance cron and backlog grooming** ([part 01](../spec/01-intake-and-sources.md)): weekly findings and ideas caps, weekly P3 self-generated grooming with eligibility checks (`IN6`, `IN9`); drafts of new repository profiles by the qualified investigator.
- **E5-04 Full Maestro recovery** ([part 14](../spec/14-maestro.md)): rung 4 approach change and rung 5 re-plan.
- **E5-05 Advisory scorers** ([part 13](../spec/13-model-registry-and-provider-cron.md)): rubric scorers calibrated on decisions the owner already made, built only once at least 20 exist for a role; grades appear in the weekly model report and are never used by a gate, route or promotion (`MR16`, `MR17`).
- **E5-06 Approval card, previews and Telegram approval** ([part 15](../spec/15-human-channel.md#the-approval-card), [part 17](../spec/17-execution-environment.md#previews-and-staging)): one card per approval with proof, pictures and a link; uploads by the control plane; a tap recorded as a decision (`HC13`–`HC15`, `EX25`–`EX28`). The owner creates the preview key and changes the rule in `luandro/guia-la`'s `docs/security/APPROVAL-LIST.md` about pull requests from forks first.
- **E5-07 Release gate** ([part 09](../spec/09-merge-router-and-queue.md#release-gate)): trial by 10 decisions, second reviewer over 150 lines, batches on staging, hold and revert, publish command bound to the approved commit (`MG21`, `MG24`–`MG31`, `MG33`–`MG37`, `RV17`, `WA12`–`WA14`).

## 3. Delivery loop

Every release follows **spec -> build -> QA -> release**, as defined in [spec/milestones.md](../spec/milestones.md).

- **Spec:** each release names the exact part-spec sections and fixture ids it implements. Any spec change lands first as a reviewed PR in this repository (`software-factory`) before code depends on it.
- **Build (TDD and merge gate):** every PR starts with failing tests (unit tests plus the issue's acceptance fixtures) and attaches red-then-green test output as evidence. Infrastructure code in `transistir/factory-runtime` is drafted by a junior harness and must pass a senior merge gate before merge. Changes to safety code (policy, verifier, permits, merge) always require the owner's review.
- **Branch and PR conventions:** one branch per issue (`m0-01-ledger-core`, `m2-06-guia-la-runner`), one PR per issue, referencing the issue id, part spec, and fixture ids in the PR body. No direct pushes to `main`.
- **QA:** automated checks (`cargo nextest`, Clippy, `rustfmt`, pytest for Python adapters, fixture conformance, ledger replay) plus a short human checklist on `luandro/guia-la` before tagging.
- **Versioning and cadence:** semantic versions (`v0.1.0` for M0, `v0.2.0` for M1, `v0.3.0` for M2, patch versions for fixes) as annotated Git tags. Short releases ship as soon as a coherent slice passes QA, without waiting for a whole milestone.
- **Deploy and rollback:** a tagged release builds a pinned binary installed under dedicated systemd units on the factory host. Database migrations run only after a verified backup. `factory release rollback <version>` restores the previous binary and systemd unit; the ledger stays untouched, and rollback is blocked if an incompatible schema migration ran without a matching backup restore.
- **Release note:** every release publishes a plain-English release note in the format from [spec/milestones.md](../spec/milestones.md) (what changed, 10-minute test steps, risk and rollback, known limits) to both the GitHub release and the owner's daily digest.

## 4. Test strategy

Testing proves the invariants in [spec.md](../spec.md) at six layers:

1. **Unit tests:** `cargo nextest` for every Rust crate, `proptest` for pure `next_action` router invariants (determinism, sticky obligations, no priority downgrade), and `pytest` for the kept Python adapters (`model-catalog-discover.py`, `catalog-diff-gate.py`, `judge.py`).
2. **Fixture conformance:** every fixture id in `spec/01` through `spec/19` maps to an automated test in `crates/conformance`. A milestone cannot pass its gate until every fixture assigned to it is green.
3. **Ledger replay:** recorded production and shadow ledgers are replayed through `next_action(snapshot)` to verify that every decision reproduces the same action and rule id (`LG4`), and that rebuilding state files at a given sequence produces byte-identical output (`VZ8`).
4. **Sandbox isolation tests:** automated boundary proofs run against the chosen sandbox backend before any worker launches (`EX1`, `EX2`, `EX6`, `EX7`, `EX8`, `EX9`, `EX10`): no GitHub token, no direct HTTPS, no link-local/metadata access, secret redaction before TLS, and full process-tree teardown on cancel.
5. **End-to-end runs on `luandro/guia-la`:** M1 runs intake, triage, classifier, and pool in shadow for 2 weeks against real `guia-la` issues; M2 runs the full single-lane build and verifier loop on `factory-fork/guia-la` using `M2-06` (Vitest, ESLint, `tsc`, `pnpm check`) and measures verified PR rate and zero self-certification.
6. **Views' own checks:** static Kanban and factory map tests verify XSS escaping (`VZ7`), security redaction (`VZ2`), staleness banners (`VZ5`), 390-pixel phone layout (`VZ6`), and CI checks in this repository (`scripts/build_index_rules.py --check` and `pytest scripts/tests`).

## 5. Risk register

| Risk | Impact | Mitigation | Owner |
| --- | --- | --- | --- |
| Quota exhaustion | Urgent P0/P1 work stalls or cheap models silently climb | Hold 30% plan-window reserve for evidence-based P0/P1; enforce per-issue budgets (`D6`, `B7`); treat stale CodexBar readings as empty (`MR6`); wait rather than downgrade. | factory |
| Sandbox escape or secret leak | Host compromise or leaked provider/GitHub tokens | Fresh sandbox per attempt; broker-only egress with DNS pinning and pre-TLS secret scan (`EX6`–`EX8`); no tokens in sandbox (`EX1`); `factory doctor` blocks launch if host controls are missing (`EX10`); immediate stop and page on leak (`SC5`). | owner |
| Flaky CI or broken baseline on `guia-la` | False build failures waste quota and trigger wrong rung climbs | Verifier re-runs failing tests on base (`BU11`); baseline failures mark the repo degraded and suspend autopilot (`RP3`); Maestro fixes environment issues once for all lanes (`MA3`). | factory |
| Merge-queue misconfiguration or branch-protection drift | Unverified or stale commit lands on `main` | Read branch protection and required-check settings right before every merge; bind merge call to expected head SHA; reject skipped/neutral checks (`BU10`); disqualify repo from autopilot on any drift. | owner |
| Dual-writer corruption during Python-to-Rust migration | Duplicate dispatches or inconsistent ledger state | Migrate one capability at a time with `factory migrate <capability> <shadow\|active\|rollback>`; enforce one exclusive SQLite writer lock; run restore drill on R2 backups (`M2-15`). | factory |
| Stale or drifted policy and spec rules | Running factory diverges from reviewed specification | Generate router rows from part specs; validate TOML schema and fixture coverage before loading (`PO2`); fail CI if `index.html` rule tables drift. | owner |

## 6. Timeline

The plan is sequenced by gates, not calendar dates. The **walking skeleton** comes first, as its own milestone (owner decision, 2026-12-14): every stage from intake to a verified fork PR runs end to end on `luandro/guia-la` in its thinnest form (one issue, one lane, one fixed model, manual merge) before M0 to M2 thicken the stages and before spec interviews, automated review, parallel lanes, or autopilot.

0. **SK Walking skeleton -> Gate:** SK-01 takes one labelled guia-la issue to a verified PR on `factory-fork/guia-la`, the owner merges it by hand, the run replays from the ledger, and the SK fixtures pass.
   Then the ten issues above; what fails in them decides what is built next from steps 1 to 3.
1. **M0 Foundations -> Gate:** all M0 fixtures (`LG1`, `LG3`–`LG7`, `PO1`–`PO6`, `PO8`, `RP1`–`RP3`, `RP6`–`RP10`, `MR12`, `MR30`, `EX1`–`EX9`, `LG8`, `LG9`, `LG10`, `LG11`, `EX11`–`EX17`, `EX19`–`EX21`) pass; `guia-la` passes the fork eligibility check.
2. **M1 Shadow routing -> Gate:** intake, triage, classifier, pool, registry, and static Kanban run live in shadow on `guia-la`; type and priority match the owner's labels on 18 of 20 issues; all M1 fixtures pass.
3. **M2 Build and verify (full single lane) -> Gate:** one lane opens verified PRs on `factory-fork/guia-la`; 4 of the next 5 owner-picked issues get a verified PR; zero self-certification incidents; R2 backup and restore drill pass; dogfooding begins on low-risk factory issues.
4. **M3 Spec and review -> Gate:** spec loop, review loop, and Hermes Telegram channel run on `guia-la`; 70% of PRs accepted without edits; under 5 human minutes per issue.
5. **M4 Lanes and merge queue -> Gate:** shadow merge decisions match the owner's for 4 weeks; zero lane collisions; automatic lane rule runs per repository; 24-hour watch and external dead-man switch verified.
6. **M5 Autopilot -> Gate:** each eligible type joins autopilot only by owner grant after 4 weeks in shadow, 10 qualifying decisions, and zero unsafe calls; demotion and reactivation on an attributed regression are demonstrated.

## 7. Remaining questions

1. Answered 2026-12-22: the sandbox backend is rootless Docker, one container per attempt.
2. Answered 2026-12-11: the owner adopted `M2-18` (Playwright simulated user and proof-of-work bundle) into M2. A spec PR to [part 07](../spec/07-build-loop-and-checks.md) and [part 08](../spec/08-review-loop.md) adds its fixtures and makes a failed flow, a console error or a missing bundle block review.
3. Which external dead-man switch (Cloudflare Worker on a cron trigger or a hosted check service) should receive the 10-minute heartbeat pings in M4?
4. Do any scripts or timers in `transistir/skills` (not inspected for this draft) write directly to `work-ledger.db` or `runtime-state.json` and need to be added to the M0 migration handover list?
5. Should the extra spike tests built on the `m0-ledger-spike` branch beyond `LG1`–`LG7` and `LG8`, `LG9`, `LG10` and `LG11` be added to [part 11](../spec/11-ledger.md) as fixtures through a spec PR?
