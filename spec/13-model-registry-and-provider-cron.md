# 13 Model registry and provider cron

The registry knows which model may do which role right now; the provider cron keeps it current by checking health and quotas, discovering new free models, and testing them on real work in shadow before they are trusted.

## Responsibility

- **Owns:** the list of models and harness configurations, their tier and qualified roles, health, quotas and cost, data rules per provider, promotion and demotion, shadow evaluation, the role definitions models work from, and the eval suites and scorers that measure them.
- **Does not own:** choosing which model builds a given task (build router), which reads from it.

## Registry entry

The registry lives in the factory repository as `registry.toml`, the same format as the policy file ([part 12](12-policy-file.md)). Each entry is the full combination that does the work: model, provider, account, harness and settings, not a model name alone. Every entry has an immutable id and a content hash; every attempt records the registry version it used.

| Field | Meaning |
| --- | --- |
| `model`, `provider`, `harness` | Exact identity, including harness and configuration version |
| `tier` | free, cheap, mid or frontier |
| `roles` | Per role (builder, investigator, scope judge, reviewer, critic, planner): discovered, smoke, canary or production |
| `data_ceiling` | data classes it may receive, whether it trains on inputs, retention; all set in the policy file's data rules |
| `health` | Last check, error rate, rate-limit state |
| `quota` | Remaining requests or tokens, reset time |
| `cost` | Plan-window share or free-tier allowance each call uses, measured |
| `stats` | Pass rate, cost and time per task type, from shadow and real work |

## Role definitions

A role is what a station asks a model to do; a registry entry is who does it. Every station that calls a model names a role, and each role is a directory in the factory repository:

| File | Holds |
| --- | --- |
| `roles/<role>/role.toml` | The inputs the role receives, the schema of the output it must return, the factory skills it uses (each pinned by content hash) and its eval suite |
| `roles/<role>/prompt.md` | The prompt, as plain prose. A reviewer specialty ([part 08](08-review-loop.md)) is a variant beside it, `prompt-<specialty>.md`, with its own cases in the reviewer suite |

1. **One version.** The role version is a hash over every file in the directory and the skills it pins. Every attempt records it, and a qualification belongs to the pair of registry entry and role version.
2. **Changed like policy.** Only a reviewed PR merged by a person changes a role. The factory may propose one with evidence, never merge it.
3. **Describes, never grants.** A role file names no model, provider, tool permission or rule row. The registry, the policy file, the repository profile and the permit gate decide those.
4. **No repository facts.** Those arrive in the context pack ([part 18](18-repository-profile-and-context.md)). Roles load only from the factory repository; a file of the same name in a target repository has no effect.
5. **The old version keeps working.** A new role version serves real work only after it passes smoke and its eval suite (below). Until then the previous version stays in use, so a prompt edit never leaves a role empty. For roles that need a person's approval, the owner also approves the switch, with the suite result in front of them. Rolling back is reverting the PR; results already earned by the earlier version still count.

## Discovery and requalification

Discovery only proposes. A discovered model, harness or account does nothing until it passes the promotion ladder below.

- Probe known executables with `--version` and `--help`, without running inference; read CodexBar's provider list through its CLI and never its credential fields.
- Record the evidence, time, source version and any error for every candidate. Unknown capabilities stay unknown; a missing capability is never assumed.
- Two entries with the same identity block both until a person resolves them.
- A required capability the harness cannot prove (fresh read-only session for reviewers, model calls through the broker, cancellation) makes the entry ineligible for that role.

| Change | Effect |
| --- | --- |
| Harness executable or version changes | Affected entries leave production until the smoke suite passes again |
| Credential scope or account alias changes | Quota mapping and affected route decisions are invalidated |
| Role definition or a skill it pins changes | The new role version passes smoke and its eval suite before it replaces the old one |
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

**Unattended prompts.** A harness's own permission prompt is not a human checkpoint: nobody is there to answer it. The adapter refuses it at once and records the refusal on the attempt, and the attempt goes on without that action. If the work cannot be finished without it, the outcome is a capability failure, never a wait. An adapter that cannot answer such prompts without a person stays disabled.

## Freshness

Readings are evidence, never commands. A newer reading always wins; an older one never overwrites it; conflicting readings make the value unknown.

| Reading | Refreshed | Fresh for | After that |
| --- | --- | --- | --- |
| Plan-window quota (CodexBar) | Every 5 minutes | 5 minutes | 5 to 15 minutes old: low-risk work only, fewer lanes; older: counts as empty |
| Free-route liveness | Every 30 minutes | 30 minutes | Older: the route is unknown and not used |
| Provider catalogs | Daily | 48 hours | Older: no promotions from it |
| Harness version | Hourly | 24 hours | A version change triggers requalification |

Passing a window's reset time does not restore quota by itself; the next fresh reading does.

## Route decisions

The build, review and spec routers pick an entry from the registry with a pure function over a snapshot of the registry, quota and policy. Each decision records the chosen entry, every rejected candidate with its reason code (data class, quota, health, not qualified for the role, risk floor) and the hash of its inputs, so the same inputs always give the same choice. The order is always cheapest qualified first, climbing only as part 07's rules require; a stronger model never brings more authority. The same data rules, role qualification and recording apply to every other model call, including grooming, reflection and pre-checks; with no permitted qualified provider, the item is left unchanged.

## Tiers

Tiers are classes of capability, not vendors; which models fill them changes weekly and lives in the registry.

| Tier | Typical use | Data allowed |
| --- | --- | --- |
| Rules or script | Routing, mechanical changes, checks, merges | Everything |
| Free | Builder where tests are strong, locked-in tests, bot-comment fixes | Whatever the policy's data rules allow for that provider, including providers that train on inputs |
| Cheap | Triage investigation, fact gathering, scope judge, diagnosis | Per the policy's data rules |
| Mid | Spec interview and drafting, general review | Per the policy's data rules |
| Frontier | Planning multi-part work, risky or urgent builds, critique, security review. The top of the tier is Astra 6.3 (`gpt-6.3-astra`, medium effort), the top-tier senior, reserved for the hardest work (size L, security, repeated failure, senior disagreement); the cheapest qualified frontier model goes first otherwise | Per the policy's data rules; usually all classes including security |

## Promotion ladder per role

| Stage | Entry | What it may do |
| --- | --- | --- |
| Discovered | Found by the cron | Nothing |
| Smoke | Passes a fixed smoke suite in a sandbox | Shadow runs only |
| Canary | Shadow pass rate at least that of the current cheapest rung, over 20 tasks | Up to 10% of real tasks in that role |
| Production | Canary holds for 2 weeks with no escaped regression | Normal use |

Promotion is automatic only for roles where tests catch mistakes (builder, investigator). Reviewers, critics and planners need a person's approval, because their mistakes can slip past tests. Demotion is automatic on regression or failure-rate spikes.

## Provider cron

1. Every 5 minutes: health and quota per provider; mark rate-limited or down.
2. Daily: discover new free models from provider catalogs; add them as discovered.
3. Continuously: replay a small sample (about 5%) of completed real tasks on candidate models in sandboxes, judged by the same pinned checks. Shadow runs never touch the real task.
4. Weekly: report in the digest what was promoted, demoted, and what each tier cost.

Shadow and canary sets are frozen, free of private data and secrets, and recorded with their task list, harness, settings and scorer. A changed scorer reruns the known-failure cases before it may promote anything. Each role's cost per accepted change is compared with two fixed baselines, always the strongest model and always the cheapest, on the same tasks.

## Eval suites

An eval suite is the repeatable test of one role. It lives in the factory repository:

| File | Holds |
| --- | --- |
| `evals/<suite>/suite.toml` | The role it tests, the configurations to compare, runs per task and the task list |
| `evals/<suite>/tasks/<task>.toml` | Repository and starting commit (the full 40-character SHA), the input the role receives, how success is decided, the data class, and whether it is a known-failure case |

1. **One thing varies.** A comparison changes the registry entry or the role version and holds everything else fixed. Changes to rule rows are tested by replaying decisions ([part 11](11-ledger.md)), not by suites.
2. **Facts decide first.** Where tests can tell, the task's pinned checks decide. Where they cannot, the task has a known answer: a reviewer suite mixes diffs with a planted defect and clean diffs, so both misses and false alarms are counted. What is left is measured by a scorer (below) and never decides a pass.
3. **Repeat.** Each task runs at least 3 times per configuration, because one run of a model proves little. The result gives pass rate, spread, plan-window share and time. An incomplete run is never a pass.
4. **Passing.** A new role version passes when its pass rate is at least the current version's and it fails no known-failure case the current version passes. A role's first version has nothing to compare with: the owner approves it on the suite result.
5. **Frozen.** A changed task, check or known answer makes a new suite version. Results from different suite versions are never compared.
6. **Hidden answers.** Success criteria and known answers never reach the model under test.
7. **Same limits as shadow runs.** Suites run in sandboxes on soak quota, under the same data rules, with no external effects.

## Scorers

Some qualities have no test and no known answer, such as whether a plan is clear or a finding is useful. A scorer is a model that grades a sample of finished work against a written rubric. It observes; it never decides.

| File | Holds |
| --- | --- |
| `scorers/<name>/scorer.toml` | The role it grades, its labels with their scores, the passing score and the sampling share |
| `scorers/<name>/rubric.md` | The rubric, as plain prose |

1. **Advisory only.** A score never accepts a change, passes a suite, opens or closes a gate, changes a route, or promotes or demotes anything. The owner may read scores when deciding on a role that tests cannot check.
2. **Unsure is a label.** Every scorer has an `insufficient_evidence` label, counted apart, neither pass nor fail.
3. **Independent.** The grading model is from a different family than the one it grades where one qualifies. It sees the role's inputs, output and evidence, never the worker's reasoning, and treats all of it as data.
4. **Calibrated.** Scores enter the scorecard only while the scorer agrees with the owner on at least 80% of at least 20 cases. The cases are decisions the owner already made, such as rejected findings, edited PRs and refused specs; the owner is never asked to label work for a scorer. A changed rubric or grading model is calibrated again.
5. **Spare quota only.** Scorers run on soak quota, on 10% of a role's finished work by default.

## Plans, quota and onboarding

Spend is measured in plan windows, not money, and the factory aims to use every window on eligible work; spare quota may go unused rather than fund made-up work.

| Provider | Kind | Window read from |
| --- | --- | --- |
| Anthropic | Subscription plan (session and weekly windows) | CodexBar CLI |
| OpenAI | Subscription plan (Codex windows) | CodexBar CLI |
| z.ai | Subscription plan (5-hour and weekly windows) | CodexBar CLI |
| OpenCode Go, OpenRouter, Kilo, NVIDIA NIM | Free or free-tier models | Provider APIs, or CodexBar where it supports them |

1. **Quota reading.** The CodexBar command-line tool runs on the factory host every 5 minutes and returns each window's remaining share and reset time as JSON; the registry records it per provider.
2. **Reserve.** 30% of each window is held for evidence-based P0 and P1 work until the window's last 20%.
3. **Soak.** Once 80% of a window has elapsed, unused quota (including the unused reserve) is offered to eligible maintenance, security scans, P3 work and shadow evaluation.
4. **Exhaustion.** A tier with no window left is skipped by the routers; work waits for the next reset or uses another allowed provider at the same tier.
5. **Reservations.** Before a call or attempt starts, the share it is expected to use is reserved against its window, together with the reviewer quota it will need; each reservation is released or settled exactly once. Routes that share one subscription share one window.
6. **Onboarding.** A guided setup on the factory host installs and configures CodexBar for the plan accounts, collects free-provider keys into the credential broker, sets each provider's data rules in the policy file, and runs the smoke suite so new models start as discovered or smoke.

## Who does the work

Scripts; sandboxed models under test.

## People

Approving promotion for reviewer, critic and planner roles; the weekly model report.

## Never

- Send a task to a provider whose policy data rules do not allow that task's data class.
- Promote a model on a provider's claims or benchmarks alone.
- Let a shadow run, an eval suite or a scorer push, comment or affect a real task.
- Let a scorer's grade count as a check, a review or a promotion.

## Failure and recovery

A provider failing health checks is removed from selection until it recovers; Maestro reroutes affected tasks. If no qualified model exists for a role and tier, the build router climbs to the next tier that has one.

## Dials

Shadow sample rate (up to 5%, paid from soak quota); canary share (10%); promotion thresholds; data rules per provider (policy file); roles requiring human promotion; runs per eval task (3); scorer sampling share (10%) and calibration floor (80% over 20 cases).

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| MR1 | New free model discovered | Discovered; no real work |
| MR2 | Free model passes 20 shadow builds | Canary for builder, automatically |
| MR3 | Free model qualifies as reviewer in shadow | Waits for a person's approval |
| MR4 | Private repository task | Only providers whose policy allows the private class are eligible |
| MR5 | Provider returns 429 for 10 minutes | Marked rate-limited; tasks rerouted |
| MR6 | CodexBar reading is 20 minutes old | The window counts as empty |
| MR7 | Harness binary changes version | Its entries leave production until smoke passes again |
| MR8 | Same snapshot routed twice | Same entry and the same rejected candidates with the same reasons |
| MR9 | Attempt reports 6 friction notes, a note over 20 words, or an unknown kind | Asked again; nothing invalid stored |
| MR10 | Task with strong tests while soak quota is spare | Best-of-N experiment: 2 or 3 builds in parallel, smallest passing diff wins; off by default until measured against single builds |
| MR11 | PR that changes the builder prompt is merged | New role version must pass smoke and its suite; the old version builds until then |
| MR12 | Target repository contains `roles/builder/prompt.md` | No effect; the factory's role is used |
| MR13 | Suite task names its starting commit by branch or short SHA | Suite refused |
| MR14 | New role version has a higher pass rate but fails a known-failure case the old one passes | Not passed; the old version stays |
| MR15 | Reviewer under test misses a planted defect and flags a clean diff | One miss and one false alarm; both count against it |
| MR16 | Scorer gives a failing label to a change that passed its checks and review | Score recorded; nothing else changes |
| MR17 | Scorer agrees with the owner on 14 of 20 cases | Uncalibrated; its scores stay out of the scorecard |
| MR18 | Harness asks for permission mid-attempt | Refused at once and recorded; the lane does not wait |

## Decisions

- First registry: Anthropic, OpenAI and z.ai plans; free models from OpenCode Go, OpenRouter, Kilo and NVIDIA NIM.
- Plan windows are tracked with CodexBar, with guided onboarding for CodexBar and the free providers.
- Free models, including those that train on inputs, are allowed wherever the policy's data rules allow them.
- Role definitions, eval suites and scorers are files in the factory repository. The idea comes from Warp's [Open Factory Spec](https://github.com/warpdotdev/open-factory-spec) v0.2.0; its file format, agent-driven routing and auto-updating shared components are not adopted, because rules decide here and every prompt change is reviewed.
- Shadow evaluation runs mainly on soak quota, up to 5% of completed tasks.
- Frontier-tier entries prefer the Freehand harness wherever the provider allows it; lower tiers and Claude plan accounts keep their first-party harness. A Freehand entry climbs the same ladder per role as any entry, and the first-party entry keeps each role until then. For builder roles with a first-party entry for the same model, production also needs shadow runs that match or beat it on acceptance and on cost per accepted change.
- Each attempt may report up to 5 friction notes of 20 words or fewer, of kind navigation, checks, standards, tools, info or other; the digest counts them (owner, 2026-12-14).
- Best-of-N builds run only as a measured experiment on spare soak quota with strong tests (owner, 2026-12-14).
