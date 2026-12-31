# 13 Model registry and provider cron

The registry knows which model may do which role right now; the provider cron keeps it current by checking health and quotas, discovering new free models, and testing them on real work in shadow before they are trusted.

## Responsibility

- **Owns:** the list of models and harness configurations, their tier and qualified roles, health, quotas and cost, data rules per provider, promotion and demotion, shadow evaluation, the role definitions models work from, and the eval suites and scorers that measure them.
- **Does not own:** choosing which model builds a given task (build router), which reads from it.

## Registry entry

The registry lives in the factory repository as `registry.toml`, the same format as the policy file ([part 12](12-policy-file.md)); the provider accounts its entries use are named in the host file on the factory machine ([part 12](12-policy-file.md#where-settings-live)). Each entry is the full combination that does the work: model, provider, account, harness and settings, not a model name alone. Every entry has an immutable id and a content hash; every attempt records the registry version it used.

| Field | Meaning |
| --- | --- |
| `model`, `provider`, `harness` | Exact identity, including harness and configuration version |
| `tier` | free, cheap, mid or frontier |
| `roles` | Per role (listed under Role definitions): discovered, smoke, canary or production |
| `data_ceiling` | data classes it may receive, whether it trains on inputs, retention; all set in the policy file's data rules |
| `health` | Last check, error rate, rate-limit state |
| `quota` | Remaining requests or tokens, reset time |
| `cost` | Plan-window share or free-tier allowance each call uses, measured |
| `stats` | Pass rate, cost and time per task type, from shadow and real work |

**What the file holds.** `registry.toml` holds identity, settings and tier. Role stages, health, quota, measured cost and statistics are ledger records. A stage is keyed by entry id, entry content hash, role version and prompt variant, so a changed model, provider, account or setting starts again at discovered. A changed harness version follows its own rule under Discovery and requalification. Also in the ledger are discovered candidates, until a PR adds them to the file. Automatic promotion and demotion therefore never edit the file, and loading or reverting the file never raises a stage.

## Role definitions

A role is what a station asks a model to do; a registry entry is who does it. Every model call names one of these roles or a scorer (below); a call that names neither is refused:

| Role | Used for |
| --- | --- |
| `observer` | Extracted fields, narrow typed answers, C6 proposals, grooming scores |
| `investigator` | Read-only fact finding: triage, grounding a spec, Maestro's diagnosis, drafting a repository profile |
| `spec-writer` | Interview questions, WorkSpec drafts, test design, council answers |
| `critic` | Cold critique of a draft |
| `planner` | Multi-part plans |
| `builder` | Code, repairs, bot-comment fixes |
| `scope-judge` | Phrasing scope findings |
| `reviewer` | Review by specialty, and the senior pre-check |
| `summarizer` | Plain-language summaries and reflection proposals |

Each role is a directory in the factory repository:

| File | Holds |
| --- | --- |
| `roles/<role>/role.toml` | The inputs the role receives, the schema of the output it must return, the factory skills it uses (each pinned by content hash). It does not name a suite: a role has one eval suite, the one whose `suite.toml` names it |
| `roles/<role>/prompt.md` | The prompt, as plain prose. A variant for one use or one reviewer specialty ([part 08](08-review-loop.md)) is a file beside it, `prompt-<variant>.md`; each variant has its own cases in the suite and is qualified separately. Once the role has a suite, a variant with no cases in it is inactive: it may merge, and it is never routed |

1. **One version.** The role version is a hash over every file in the directory and the skills it pins. Every attempt records it, and a qualification belongs to one registry entry version, role version and prompt variant; the router offers an entry only the variants it qualified for.
2. **Tested, then merged.** Only a reviewed PR merged by a person changes a role; the factory may propose one with evidence. The factory host runs smoke and the role's eval suite (below) on the PR's head, for every entry that holds the role in canary or production, or for the entries the PR proposes when there is none. Once the role has a suite, the PR cannot merge until, for every active variant, at least one production entry passes or, where there is none, at least one canary or proposed entry; a role that has no suite yet merges on review, and its entries stay at smoke. A result counts only for the exact role version, suite version, entry versions and comparison entry it ran with. When any of them changes, or an entry that passed is demoted, the factory withdraws the passed status from every open role PR at once and the suite reruns. The PR must also be up to date with the base branch to merge. After the merge, the factory checks once more before it starts using the new role version: if an active variant that has a production entry would be left with none, the old configuration set stays in use and the owner is told. The merge is the owner's approval and the switch: an entry keeps its stage for each variant it passed and leaves the variants it failed. An entry demoted between the check and the merge stays demoted.
3. **Describes, never grants.** A role file names no model, provider, tool permission or rule row. The registry, the policy file, the repository profile and the permit gate decide those.
4. **No repository facts.** Those arrive in the context pack ([part 18](18-repository-profile-and-context.md)). Roles load only from the factory repository; a file of the same name in a target repository has no effect.
5. **New variant.** The role PR adds the prompt file, inactive; a later suite PR adds its cases; the variant becomes active when an entry qualifies for it, through First entry (below). The other variants pass their own cases as usual.
6. **Rollback.** Reverting the PR restores the earlier version with the results it already earned. The owner may merge a revert at once: the required check passes without a new run when the PR restores, by hash, a role version that already held production and changes no other role. Its only permitted suite change is to remove the cases of variants the restored version does not have. The check after the merge does not hold a rollback back. Waiting would leave the faulty version working. If the suite has changed since, it reruns at once, and an entry that fails leaves the role. Entries regain their stage unless they were demoted since.

## Discovery and requalification

Discovery only proposes. A discovered model, harness or account does nothing until it passes the promotion ladder below. The one exception is a free builder pool ([Model source](#model-source)).

- Probe known executables with `--version` and `--help`, without running inference; read CodexBar's provider list through its CLI and never its credential fields.
- Record the evidence, time, source version and any error for every candidate. Unknown capabilities stay unknown; a missing capability is never assumed.
- Two entries with the same identity block both until a person resolves them.
- A required capability the harness cannot prove (fresh read-only session for reviewers, model calls through the broker, cancellation) makes the entry ineligible for that role.

| Change | Effect |
| --- | --- |
| Harness executable or version changes | A new entry version. Affected entries leave production until smoke and the role's eval suite, once it has one, pass again for each variant; they then regain their stage without a new canary |
| Credential scope or account alias changes | Quota mapping and affected route decisions are invalidated |
| Role definition or a skill it pins changes | The change cannot merge until smoke and the role's eval suite, once it has one, pass on it; a rollback is the exception (Role definitions, rule 6) |
| Harness output format or tool schema changes | Unknown output is rejected; a new entry version and its tests are required |
| Data class or provider data rules change | Eligibility is recomputed; pending launches for affected work wait |

## Harness adapters

Every harness plugs in through one adapter contract: `probe`, `start`, `observe`, `cancel`, `collect`, `usage` and `reconcile`. An adapter missing a required method stays disabled.

- **Declarative.** The executable path, version and hash, how the prompt is passed, model flags, working directory, allowed environment names, output format, timeouts and exit-code mapping are typed fields. There are no free-form command templates and no generic shell wrapper.
- **Inside the sandbox.** Every adapter runs inside the attempt's sandbox and calls models only through the credential broker ([part 17](17-execution-environment.md)).
- **Model identity.** The model the provider actually served is recorded with each attempt; an unknown model name stays unknown and starts its own statistics.
- **Usage receipts.** Each attempt has one usage receipt: reported, total only, estimated, partial, missing or zero. A measured receipt replaces an estimate once.
- **Outcomes.** Each attempt ends in exactly one outcome, which decides what happens next:

| Outcome | Meaning | Next |
| --- | --- | --- |
| success | The harness finished its protocol | The verifier still decides acceptance |
| transient failure | Network, rate limit or 5xx | Maestro: bounded retry or reroute |
| capability failure | The entry cannot do the work | Build router: climb a rung |
| stalled | No progress before the inactivity limit | Fence, then Maestro |
| input required, approval required | Missing input or a human checkpoint | Waits as a recorded state; no retry |
| unsupported tool, malformed output | A required tool or format is missing or broken | Fails closed; the entry is quarantined |
| cancelled | Stopped by policy or a person | Process tree ended; evidence kept |
| unknown | Launch or remote outcome unclear | Reconcile before any retry or release |

**Unattended prompts.** A harness's own permission prompt is not a human checkpoint: nobody is there to answer it. The adapter refuses it at once and records the refusal on the attempt, and the attempt goes on without that action. If the work cannot be finished without it, the outcome is unsupported tool: never a wait, and never a climb, because a stronger model would meet the same refusal. The task goes to Maestro, and a refused prompt alone does not quarantine the entry. An adapter that cannot refuse such prompts by itself stays disabled.

## Freshness

Readings are evidence, never commands. A newer reading always wins; an older one never overwrites it; conflicting readings make the value unknown.

| Reading | Refreshed | Fresh for | After that |
| --- | --- | --- | --- |
| Plan-window quota (CodexBar) | Every 5 minutes | 5 minutes | 5 to 15 minutes old: low-risk work only, fewer lanes; older: counts as empty |
| Free-route liveness | Every 30 minutes | 30 minutes | Older: the route is unknown and not used. For a pool entry, the factory's own smoke run renews it |
| [Model source](#model-source) snapshot | By the source | 2 hours (`max_age_minutes`) | Older: only the pinned model is a candidate |
| Model source catalogue | By the source | 48 hours | Older: only the pinned model is a candidate |
| Provider catalogs | Daily | 48 hours | Older: no promotions from it |
| Harness version | Hourly | 24 hours | A version change triggers requalification |

Passing a window's reset time does not restore quota by itself; the next fresh reading does. A model source's snapshot or catalogue time may be up to 5 minutes in the future, for clock skew; later than that it is not evidence.

## Route decisions

The build, review and spec routers pick an entry from the registry with a pure function over a snapshot of the registry, quota and policy. Each decision records the chosen entry, every rejected candidate with its reason code (data class, quota, health, not qualified for the role, risk floor) and the hash of its inputs, so the same inputs always give the same choice. The order is always cheapest qualified first, climbing only as part 07's rules require; a stronger model never brings more authority. The same data rules, role qualification and recording apply to every other model call, including grooming, reflection and pre-checks; with no permitted qualified provider, the item is left unchanged. Two kinds of call may use an entry not yet qualified, and provider data rules still apply to both. The first is an evaluation job (below), under its own permit and within what the ladder allows at that stage; its output never reaches a real task. The second is the two smoke-only cases named under First entry (below): the walking skeleton's one builder, and M1's investigator and observer.

## Tiers

Tiers are classes of capability, not vendors; which models fill them changes weekly and lives in the registry.

| Tier | Typical use | Data allowed |
| --- | --- | --- |
| Rules or script | Routing, mechanical changes, checks, merges | Everything |
| Free | Builder where tests are strong, locked-in tests, bot-comment fixes | Whatever the policy's data rules allow for that provider, including providers that train on inputs |
| Cheap | Triage investigation, fact gathering, scope judge, diagnosis | Per the policy's data rules |
| Mid | Spec interview and drafting, general review | Per the policy's data rules |
| Frontier | Planning multi-part work, risky or urgent builds, critique, security review. The top of the tier is Astra 6.3 (`gpt-6.3-astra`, medium effort), the top-tier senior, reserved for the hardest work (size L, security, repeated failure, senior disagreement); the cheapest qualified frontier model goes first otherwise | Per the policy's data rules; usually all classes including security |

## Start small (owner, 2026-12-22)

Until the evidence below exists, the factory uses only this much of the part. The rest of the part describes what it grows into, and none of it is built ahead of need.

- **Two builder entries, default and strong.** Start with strong for a protected path, size L or weak tests; otherwise start with default. After two real failures of a fixed default builder, move to strong. If strong fails too, ask the owner.
- **The default may be a free pool** (proposed, takes effect when the owner merges this change). The policy may name a [model source](#model-source). The default builder is then the free models it reports, with the policy's pinned free model as fallback. The strong builder is a separate entry that the owner approves. Free work never moves to a paid plan by itself: after the same check fails twice for real on the pool, the owner chooses whether strong takes over. The owner's explicit choice of the strong builder works as before. When no free builder is available, the issue waits and the reason is recorded.
- **A new entry** needs its data rules in the policy file, a passing smoke run and the owner's approval. There is no canary share, shadow replay or scorer.
- **One exception: the pool** (proposed, takes effect when the owner merges this change). Merging the policy that names the source is the owner's approval of the pool. Each pool entry still needs its own passing smoke run for its exact identity. It works only as builder, only on public repositories, and never on a security issue. Every other new entry still needs the owner's approval, one by one.
- **The independent verifier is the test of quality.** Eval suites are built for a role only after a model or prompt change caused a regression the verifier missed. A suite of 10 tasks run 3 times cannot tell two equally good prompts apart, so a suite built earlier would mostly measure noise.

| Evidence | What it brings back |
| --- | --- |
| The default builder gets fewer than half of 20 attempts to a verified PR | Change the default model |
| The strong builder often waits on quota | A middle entry |
| A model or prompt change causes a regression the verifier missed | The first eval suite, for that role |

## Model source

A model source is a separate program that reports which free models it sees. It writes a versioned file of facts. The factory reads the file, never runs the program, and decides by its own rules. The policy names the source ([part 12](12-policy-file.md)); where the file sits is a setting of the factory host. The file holds no commands, addresses or credentials that the factory acts on. A pool entry is recorded in the ledger and needs no pull request of its own.

0. **Senior check first.** The pool is used only when the run's effective senior check is an entry that may fill the role ([part 08](08-review-loop.md), R7). Without one, no smoke runs and the issue waits.
1. **A missing or bad file.** The file is missing, unreadable, over 4 MiB, of an unknown schema version, stale or from the future ([Freshness](#freshness)): the reason is recorded, and only the pinned model is a candidate.
2. **Eligible.** The repository's data class is public. The issue has no security label: its whole current label set is checked, whoever added a label, ignoring case, scoped labels such as `type:security` included. The route is on a provider whose price and model identity the factory can check (today only OpenRouter). The model id ends in `:free` and is not an alias or a router. The source reports it ready for agent work, and not gone, unsupported or refusing the key; the source can never rule out the pinned model this way, because the owner chose it. A rate limit or a passing error does not exclude it, but puts it after healthy models of its group. A model the source has not probed yet is allowed the same way; it was never known good, so it needs a fresh smoke run. Two conflicting records of one route drop that route.
3. **Order.** Ranked models first, by intelligence, then coding, then agentic score, then id. Then the pinned model. Then the qualifying unranked models, by coding score, highest first; ties go to those that passed smoke, then the latest success, then id. Inside a group, healthy models still go first.
4. **Coding floor for unranked models.** An unranked model other than the pinned one also needs a known coding score of at least `min_coding` (default 25) from a named source the factory accepts (today `llm-stats`). A score or source that is missing, malformed or unknown refuses it, each with its own reason code. Smoke proves the plumbing; the floor proves ability. Both are needed. With no candidate left, the issue waits. Ranked models and the pinned model are not affected.
5. **Price and identity.** Once per selection the factory reads the provider's own public model list. The exact id must be listed once, with a prompt price, a completion price and every other listed price exactly zero. A missing or malformed price, or a missing canonical name, refuses the model. The list's canonical model name is part of the entry's identity, so a changed model needs a new smoke run. The pinned model is checked the same way. When the list cannot be read, the issue waits.
6. **Liveness.** A passing smoke run of the exact entry is always required. A source probe alone never qualifies an entry; it only keeps a pass fresh. The newest reading wins: the factory's last smoke run of the exact entry, or the source's last probe. It must be a success and at most 30 minutes old. Otherwise smoke runs again. A smoke or probe time in the future is never evidence.
7. **Automatic smoke.** A pass builds. A failure, a rate limit or a timeout is recorded and the next candidate is tried, with at most 3 smoke runs in one selection (`max_candidates`). A candidate is skipped only when its newest smoke run failed, in the last 30 minutes. A refused key or payment (401, 402 or 403), a sandbox error or a broker that cannot start stops the selection. A provider that cannot be reached is a failed smoke run. When the evaluation allowance is used up, an entry that is already qualified is used; with none, the issue waits.
8. **Waiting.** The order is: repository eligibility, find the issue (read only), security check, selection and smoke, and only then the intake record. A security issue never uses the pool: it waits before any pool model is considered, and the factory looks at the next issue instead. The strong builder may still take it by its own rules. Right before the intake record the issue and its whole label set are read again; if it changed or became a security issue, it waits. This order holds for GitHub issues, which stay on GitHub until the next run. An item from a source that does not keep it gets its intake record first. A waiting GitHub issue is not taken in; an item already recorded at intake keeps its record. Neither is claimed, and no attempt is counted. The reason is recorded, and the next run looks at it again.
9. **Replay.** The selection is a pure function of a stored snapshot: the source's readings, the price check's result for each candidate, smoke results, the security check, the time and the effective source settings, the coding floor included. It reads no policy and no file, so it gives the same result after either changes. The record names the chosen model, the order and every rejected candidate with its reason. What the file lists but never became a candidate (a route of another provider, a malformed row, a route whose rows conflict) is counted by reason and not quoted, because the file is untrusted. The recorded decision is bound to this complete result, so a changed record fails replay.

## Promotion ladder per role

This ladder applies to a role once it has an eval suite. Until then the rule for a new entry under Start small holds.

| Stage | Entry | What it may do |
| --- | --- | --- |
| Discovered | Found by the cron | The smoke suite only |
| Smoke | Passes a fixed smoke suite in a sandbox | The role's eval suite and shadow runs only |
| Canary | Passes the role's eval suite, and shadow pass rate at least that of the current cheapest rung, over 20 tasks | Up to 10% of real tasks in that role |
| Production | Canary holds for 2 weeks with no escaped regression | Normal use |

Promotion is automatic only for roles where tests catch mistakes (builder, investigator). Every other role needs a person's approval, above all reviewers, critics and planners, because their mistakes can slip past tests. Demotion is automatic on regression or failure-rate spikes.

## Provider cron

1. Every 5 minutes: health and quota per provider; mark rate-limited or down.
2. Daily: discover new free models from provider catalogs; add them as discovered.
3. Continuously: replay a small sample (about 5%) of completed real tasks on candidate models in sandboxes, judged by the same pinned checks. Shadow runs never touch the real task.
4. Weekly: report in the digest what was promoted, demoted, and what each tier cost.

Shadow and canary sets are frozen, free of private data and secrets, and recorded with their task list, harness, settings and the checks that decide them. Changed checks rerun the known-failure cases before they may promote anything. Each role's cost per accepted change is compared with two fixed baselines, always the strongest model and always the cheapest, on the same tasks.

## Eval suites

An eval suite is the repeatable test of one role. It lives in the factory repository:

| File | Holds |
| --- | --- |
| `evals/<suite>/suite.toml` | The role it tests, the lowest pass rate it accepts, runs per task and the task list |
| `evals/<suite>/tasks/<task>.toml` | Repository and starting commit (the full 40-character SHA), the prompt variant it tests (`default` for `prompt.md`), the input the role receives, the check or known answer that decides success, the data class, and whether it is a known-failure case |

1. **One thing varies.** A run compares configurations named when it starts: they differ in the registry entry or the role version, and everything else is fixed. Changes to rule rows are tested by replaying decisions ([part 11](11-ledger.md)), not by suites.
2. **Facts decide.** Where tests can tell, the task's pinned checks decide. Where they cannot, the task has a known answer: a reviewer suite mixes diffs with a planted defect and clean diffs, so misses and false alarms are counted apart. A task that neither can decide does not belong in a suite. For roles such as planner and summarizer the suite checks what facts can show (output schema, required fields, planted gaps), and the owner's approval covers the rest. An empty suite is refused.
3. **Repeat.** Each task runs at least 3 times per configuration, because one run of a model proves little. The result gives the share of runs that passed, spread, plan-window share and time. An incomplete run is never a pass.
4. **Passing.** Three conditions, all required: the pass rate is at or above the suite's floor; every run of every known-failure case passes; and the result is no worse than the comparison: the same entry on the current role version for a role change, or the cheapest production entry for a new entry. After a harness change the comparison is the same entry's results with the previous harness version on the same suite version; if there are none, the floor and the known-failure cases decide. Repeated runs are pooled, never picked. For reviewers and critics, misses and false alarms are compared apart and neither may rise.
5. **Frozen.** A changed task, check or answer makes a new suite version, which first runs on the role version in use; results from different suite versions are never compared. A PR changes a role or its suite, never both, except when it creates them. A new variant takes two PRs, and a rollback may remove a variant's cases (Role definitions, rules 5 and 6). Removing a known-failure case needs a stated reason.
6. **Hidden answers.** The model sees only what its role receives in real work. Known answers, other checks and commits after the starting commit are not in its sandbox.
7. **Same limits as shadow runs.** Suites hold no private data or secrets, and run in sandboxes under the same data rules, with no external effects.

**Evaluation jobs.** Smoke, suites, shadow runs and scorers are jobs of the factory, not of an issue. Each reserves its share in the same ledger transaction as any permit, against an evaluation allowance of at most 10% of each plan window (the one exception is below), and never against an issue's budget. They use soak quota only, with one exception: smoke, and a suite that returns an entry to a role it already held (after a harness change or a rollback), may use ordinary quota, but never quota still held as reserve; what the soak rule has released is no longer reserve. With no allowance left, the job waits for the next window, except the suite rerun after a rollback: it runs at once on ordinary quota and is recorded as over the allowance. Until live quota readings exist (M2), the allowance is a fixed number of runs per day in the policy file (20). M1's shadow routing is ordinary station work, not a shadow run in this sense, and charges the issue.

**First entry.** A role or prompt variant with no production entry in any tier, because it is new or because every entry was demoted, has nothing to compare with or shadow. The owner approves its first roster, or a new one after a full demotion, in one decision: up to one entry per tier, and one per model family where the role needs independent families, such as council answers and reviews. Each must pass smoke and, once the role has a suite, reach its floor and pass every run of every known-failure case. Those entries go straight to production; only the comparison and the shadow runs are waived. After that, while any entry holds production for that role and variant, a new one climbs the ladder, even into an empty tier. In both cases, an entry that was demoted from the role or variant may return only with a new role version or a new entry version. The walking skeleton comes before any suite: its builder entry (the fixed one, or each entry of its free pool) passes smoke, works on an issue the owner picked, is verified outside the worker and is merged by hand. That run earns the entry no stage. M1 as a whole runs in shadow, with decisions recorded and no code changed, so its investigator and observer entries may also work after smoke only, until they have suites.

## Local inference

A model on the owner's own inference node ([part 20](20-nodes-and-council.md)) is a provider like any other: a registry entry, a data rule and a smoke run. It uses no plan window, and its prompts stay on the owner's machines.

1. **Use.** Local and free routes run the factory's own end-to-end tests, smoke runs of local entries, and evaluation work that does not judge a particular model. Production work runs on paid plans, or on a free model (from a pool or fixed) behind a senior check by a frontier model ([part 08](08-review-loop.md)).
2. **A pass counts only for the model that ran.** A suite that decides about a production entry runs on that entry, within the evaluation allowance. A good result on a local model says nothing about another one.
3. **One request at a time.** The node loads one model at a time, so its route takes one request and the rest queue. Loading time does not count as a provider fault. The machine's other services come first: when they need it, evaluation waits.
4. **Only the broker reaches it**, over the private network. A sandbox never calls it directly.
5. **Never on the way to production.** When the inference service is off, evaluation waits and production does not notice. Its host may also be a council node; then losing the whole machine costs a vote ([part 20](20-nodes-and-council.md)).
6. **No factory credentials.** The inference service holds none, and cannot read those of a control plane or broker on the same host.

## Scorers

Some qualities have no test and no known answer, such as whether a plan is clear or a finding is useful. A scorer is a model that grades a sample of finished work against a written rubric. It observes; it never decides.

| File | Holds |
| --- | --- |
| `scorers/<name>/scorer.toml` | The role it grades, the registry entry that grades, and the sampling share |
| `scorers/<name>/rubric.md` | The rubric, as plain prose |

1. **Advisory only.** Grades appear in the weekly model report, apart from the scorecard. They never feed the eval map, route health, shadow evaluation, a suite, a gate, a promotion or a demotion. The owner may read them when deciding on a role that tests cannot check.
2. **Three grades.** `good`, `poor` or `insufficient_evidence`, each with a reason.
3. **Independent.** The grading model is from a different family than the one it grades where one qualifies. It sees the role's inputs, output and evidence, never the worker's reasoning, and treats all of it as data.
4. **Calibrated.** A grading model is not a role with a suite; calibration is its qualification, and the data rules still apply. Its grades are shown only while it agrees with the owner on at least 80% of at least 20 cases, with at least 5 the owner accepted and 5 the owner rejected; `insufficient_evidence` counts as disagreement. The cases are decisions the owner already made, such as findings, PRs and specs accepted or refused; the owner is never asked to label work for a scorer. A changed rubric or grading model is calibrated again.
5. **Spare quota only.** Scorers run last on soak quota, as evaluation jobs, on 10% of a role's finished work by default.

## Plans, quota and onboarding

Spend is measured in plan windows, not money, and the factory aims to use every window on eligible work; spare quota may go unused rather than fund made-up work.

| Provider | Kind | Window read from |
| --- | --- | --- |
| Anthropic | Subscription plan (session and weekly windows) | CodexBar CLI |
| OpenAI | Subscription plan (Codex windows) | CodexBar CLI |
| z.ai | Subscription plan (5-hour and weekly windows) | CodexBar CLI |
| OpenCode Go | Subscription plan, not a free provider | Provider API, or CodexBar where it supports it |
| OpenRouter, Kilo, NVIDIA NIM, OpenCode's free models | Free or free-tier models | Provider APIs, or CodexBar where it supports them |

1. **Quota reading.** The CodexBar command-line tool runs on the factory host every 5 minutes and returns each window's remaining share and reset time as JSON; the registry records it per provider.
2. **Reserve.** 30% of each window is held for evidence-based P0 and P1 work until the window's last 20%.
3. **Soak.** Once 80% of a window has elapsed, unused quota (including the unused reserve) is offered to eligible maintenance, security scans, P3 work, shadow evaluation and eval suites, then scorers.
4. **Exhaustion.** A tier with no window left is skipped by the routers; work waits for the next reset or uses another allowed provider at the same tier.
5. **Reservations.** Before a call or attempt starts, the share it is expected to use is reserved against its window, together with the reviewer quota it will need; each reservation is released or settled exactly once. Routes that share one subscription share one window.
6. **Onboarding.** A guided setup on the factory host installs and configures CodexBar for the plan accounts, collects free-provider keys into the credential broker, sets each provider's data rules in the policy file, and runs the smoke suite so new models start as discovered or smoke.

## Outputs

`model.*` (discovery, stage changes, approvals), `provider.*` (health, quota), `eval.completed` (suite and role versions, configurations, result per run), `eval.scored` (a scorer's grade, marked advisory).

## Who does the work

Scripts; sandboxed models under test.

## People

Approving promotion for every role except builder and investigator, and the first roster of any role or variant; merging role changes; the weekly model report. Each waiting approval counts as an owner decision. While 5 or more are unresolved, the registry starts no evaluation and proposes no role change that would need another one ([part 15](15-human-channel.md)); runs a person asked for, rollbacks and requalification continue.

## Never

- Send a task to a provider whose policy data rules do not allow that task's data class.
- Promote a model on a provider's claims or benchmarks alone.
- Let a shadow run, an eval suite or a scorer push, comment or affect a real task.
- Let a scorer's grade count as a check, a review or a promotion.

## Failure and recovery

A provider failing health checks is removed from selection until it recovers; Maestro reroutes affected tasks. If no qualified model exists for a role and tier, the build router climbs to the next tier that has one. A build on a free pool does not climb to a paid plan this way; it waits ([Model source](#model-source)).

## Dials

Shadow sample rate (up to 5%, paid from soak quota); canary share (10%); promotion thresholds; data rules per provider (policy file); roles requiring human promotion; runs per eval task (3); evaluation allowance (10% of each window); scorer sampling share (10%) and calibration floor (80% over 20 cases).

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| MR1 | New free model discovered, outside a free builder pool | Discovered; no real work |
| MR2 | Free model passes the builder suite and 20 shadow builds | Canary for builder, automatically |
| MR3 | Free model qualifies as reviewer in shadow | Waits for a person's approval |
| MR4 | Private repository task | Only providers whose policy allows the private class are eligible |
| MR5 | Provider returns 429 for 10 minutes | Marked rate-limited; tasks rerouted |
| MR6 | CodexBar reading is 20 minutes old | The window counts as empty |
| MR7 | Harness binary changes version | Its entries leave production until smoke, and the role's suite once it has one, pass again, also when one of them was the role's only production entry; no new owner approval is needed |
| MR8 | Same snapshot routed twice | Same entry and the same rejected candidates with the same reasons |
| MR9 | Attempt reports 6 friction notes, a note over 20 words, or an unknown kind | Asked again; nothing invalid stored |
| MR10 | Task with strong tests while soak quota is spare | Best-of-N experiment: 2 or 3 builds in parallel, smallest passing diff wins; off by default until measured against single builds |
| MR11 | PR changes the builder prompt | The PR cannot merge until smoke and the suite pass on its head; until then the old version builds. A rollback follows MR23 |
| MR12 | Target repository contains `roles/builder/prompt.md` | No effect; the factory's role is used |
| MR13 | Suite task names its starting commit by branch or short SHA | Suite refused |
| MR14 | New role version has a higher pass rate but fails a known-failure case the old one passes | Suite not passed; the PR cannot merge |
| MR15 | Reviewer under test misses a planted defect and flags a clean diff | One miss and one false alarm, counted apart; neither may rise against the version in use |
| MR16 | Scorer grades `poor` a change that passed its checks and review | Grade recorded; nothing else changes |
| MR17 | Scorer agrees with the owner on 14 of 20 cases | Uncalibrated; its grades are not shown |
| MR18 | Harness asks for permission mid-attempt | Refused at once and recorded; the lane does not wait |
| MR19 | Reviewer prompt PR: the default cases pass, the security variant's cases fail | The PR cannot merge |
| MR20 | Two suites name the same role, or a task names a variant with no prompt file | The whole set is refused |
| MR21 | Entry passes the default reviewer prompt and fails the security variant | Routed for default reviews only |
| MR22 | A production entry's model or settings change under the same id | Treated as discovered; not routed until it qualifies again |
| MR23 | Owner reverts a role PR after the suite changed; one entry was demoted in between | The revert merges at once; the suite reruns at once, even with the evaluation allowance used up; the demoted entry stays demoted |
| MR24 | Reviewer PR adds a prompt variant that has no cases yet | May merge once the active variants pass; the new variant is never routed until cases exist and an entry qualifies |
| MR25 | Role PR passed, then the suite changed, or its only passing entry was demoted, before the merge | The passed status is withdrawn, so the PR cannot merge; the suite runs again |
| MR26 | Suite is due, not after a rollback, and the evaluation allowance is used up | The job waits for the next window; no issue's budget is charged |
| MR27 | 5 owner decisions are unresolved and a new reviewer model is ready for its suite | The suite is not started; it resumes below 5 |
| MR28 | New free builder after the first roster, while a cheap builder is in production | Climbs the ladder; no first-entry shortcut |
| MR29 | Builder suite first passes for a free, a cheap and a frontier entry | The owner approves the roster in one decision; all three enter production |
| MR30 | Smoke suite runs before any live quota reading exists | Reserved against the fixed evaluation allowance; no issue is charged |
| MR31 | Owner reverts the PR that added a variant, after its cases merged | The revert also removes exactly those cases; the set loads and the old role version is in use |
| MR32 | Model source reports a new eligible free model, ranked first; the repository is public | Smoke runs by itself; on a pass it builds, with no owner approval |
| MR33 | The only eligible source model is unranked, with a coding score at the floor from a named source; the pinned model is unavailable | The unranked model is allowed; it needs its own smoke pass |
| MR34 | A candidate, or the pinned model, is unlisted or has a price that is missing or not zero | Refused with the reason; never called |
| MR35 | The source file is older than 2 hours | Only the pinned model is a candidate; the reason is recorded |
| MR36 | A model passed smoke; the source then reports a newer failed probe | A new smoke run before it builds |
| MR37 | The issue has a `type:security` label | It waits; no smoke runs for it; it is not taken in; the next issue is looked at. With no other issue, the reason is recorded |
| MR38 | Evaluation allowance used up and no candidate is qualified; the work is a GitHub issue | The issue waits; not taken in, no attempt counted |
| MR39 | A selection is replayed after the source file and the policy changed | The same choice, order and rejected candidates |
| MR40 | Every free candidate fails, or the free builder fails the same check twice | No paid plan is used by itself; the issue waits or the owner chooses |
| MR42 | The policy names a model source, and neither it nor the run names a senior check | The pool is not used; no smoke runs; the issue waits and says why |
| MR41 | An unranked source model has no coding score; the pinned model has none either | The source model is refused with its reason and no smoke runs for it; the pinned model is not affected |

## Decisions

- Evaluations and tests use the local inference node and free routes; production uses paid plans, or free builders gated by a senior frontier model (owner, 2026-12-24).
- First registry: Anthropic, OpenAI and z.ai plans; free models from OpenCode Go, OpenRouter, Kilo and NVIDIA NIM.
- Plan windows are tracked with CodexBar, with guided onboarding for CodexBar and the free providers.
- Free models, including those that train on inputs, are allowed wherever the policy's data rules allow them.
- Role definitions, eval suites and scorers are files in the factory repository. The idea comes from Warp's [Open Factory Spec](https://github.com/warpdotdev/open-factory-spec) v0.2.0; its file format, agent-driven routing and auto-updating shared components are not adopted, because rules decide here and every prompt change is reviewed.
- A prompt change passes its role's eval suite before merge and does not repeat the 2-week canary (owner, 2026-12-16).
- The walking skeleton's builder, and M1's investigator and observer, work after a smoke test only (owner, 2026-12-16).
- Scorers grade 10% of a role's finished work and must agree with the owner on 80% of at least 20 cases (owner, 2026-12-16).
- Shadow evaluation runs mainly on soak quota, up to 5% of completed tasks.
- Frontier-tier entries prefer the Freehand harness wherever the provider allows it; lower tiers and Claude plan accounts keep their first-party harness. A Freehand entry climbs the same ladder per role as any entry, and the first-party entry keeps each role until then. For builder roles with a first-party entry for the same model, production also needs shadow runs that match or beat it on acceptance and on cost per accepted change.
- Each attempt may report up to 5 friction notes of 20 words or fewer, of kind navigation, checks, standards, tools, info or other; the digest counts them (owner, 2026-12-14).
- The factory starts with two builder entries, a smoke test and the independent verifier; promotion stages, eval suites and scorers wait for the evidence listed under Start small (owner, 2026-12-22). This narrows the 2026-12-16 decisions on suites, which apply once a suite exists.
- Best-of-N builds run only as a measured experiment on spare soak quota with strong tests (owner, 2026-12-14).
- Proposed, takes effect when the owner merges this change: the default builder may be a free pool from a model source, admitted by smoke under one policy approval; an unranked model other than the pinned one also needs the coding floor.
- Proposed, takes effect when the owner merges this change: OpenCode Go is a paid plan, not a free provider. This corrects the free list in the first registry above. OpenCode's free models are a different offer.
