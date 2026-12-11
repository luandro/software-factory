# Software Factory — Overview Spec

Dec 10, 2026 · @luandro vieira

## Purpose and principles

The factory turns issues from people, monitoring, a maintenance cron and security alerts into merged, verified changes. It asks a human only when a decision is genuinely theirs. This overview says how the parts fit and who owns what; each part has its own detailed spec in the Part specs tabs.

**Goals, in priority order**

1. **Safe**: nothing reaches main without independent verification, and protected areas never merge without a person.
2. **Autonomous**: routine work (reproduced bugs, maintenance, dependency patches) runs end to end without anyone.
3. **Economical**: free and cheap models do most of the work; frontier models are saved for urgent, risky or hard tasks.
4. **Respectful of human time**: few, batched, self-contained messages, each with a recommendation.
5. **General**: any repository can join by adding a profile and a policy entry, with no code changes.

**Non-goals**

- A general workflow engine or an agent that decides routing. Routing is rules.
- Replacing product judgement. Intent, trade-offs and taste stay with people.
- Deploying to production. The factory ends at merge plus a 24-hour watch; deployment is each project's own pipeline.

**Design principles**

- **One source of truth.** Every fact and decision lives in the ledger; labels, boards and files are views of it.
- **Rules decide, models observe.** Each station has a router that walks a rule table. Models only gather facts the rules ask for.
- **Requirements only ratchet up.** Once a risk is found, its checks stay required for that issue. No model can remove them.
- **Nobody grades their own work.** Builders never verify, review or approve their own output.
- **Cheapest qualified first, with a ladder.** Start cheap where tests can catch mistakes; climb on real failure; jump straight up for urgent or risky work.
- **Every loop is bounded.** Attempts, time and money have limits; stuck work goes to Maestro, never waits silently.
- **One dial.** The policy file sets how autonomous the factory is, per issue type and repository, through a reviewed pull request.

## Glossary

| Term | Meaning |
| --- | --- |
| Work item | Anything that enters the factory: an alert, a finding or a request. Becomes an issue if triage accepts it. |
| Issue | One unit of intent, with a type, a priority and a spec. May produce several tasks. |
| Task | The smallest testable change, delivered as one small PR. |
| Lane | A slot where one task is built and reviewed in its own copy of the code. Lanes run side by side and rejoin at Merge. |
| Station | A loop that does work: triage, classify, spec, plan, build, review, merge, watch. |
| Router | The rule table in front of a station. It reads facts and decides what the station does next. First matching row wins. |
| Type | What kind of work: bug, maintenance, feature, dependency, security incident, vulnerability. Sets how much automation is allowed. |
| Priority | How urgent: P0 (emergency, breach or outage), P1 (users affected now), P2 (normal), P3 (whenever capacity is spare). Always shown with its meaning to humans. |
| Evidence-based priority | A priority set by a rule from hard facts (for example Sentry counts). Only these may use the frontier reserve. |
| Model tier | Free, cheap, mid or frontier. Tiers are capability classes, not vendors. |
| Ladder | The ordered list of tiers a role may climb for a task. |
| Frontier reserve | 30% of each plan window, kept for evidence-based P0 and P1 work. |
| Ledger | The append-only record of every event and decision. The only source of truth. |
| Policy file | The one reviewed file holding every dial: automation per type and repository, thresholds, budgets, limits, templates. |
| Obligation | A check that must pass for this issue, for example a security review. Obligations only accumulate. |
| Checkpoint | A saved work-in-progress commit on the factory fork, so any task can resume without losing work. |
| Scope judge | A check that the diff only touches what the spec asked for. |
| Maestro | The watchdog that detects stuck or failed work and climbs a fixed recovery ladder. |
| Autopilot / shadow / manual | Automation levels. Autopilot merges without a person; shadow does the work and records what it would have done, but a person merges; manual asks at each gate. |
| EGM | Elephant-Goldfish method: a critic in a fresh session that never saw the conversation reviews the draft cold. EGM Lite uses one critic. |
| Grill | A short interview that asks only the questions the code cannot answer. |

## The journey of an issue

Every issue follows the same route; what changes is what each router decides along the way. Build and review run in up to three parallel lanes, one per task, that rejoin at Merge.

&#91;embedded content: the route · 10 stations, 8 routers, 5 services\]

A credible review finding sends that lane back to Build; Maestro can step into any lane at any time.

**Three worked examples** (also animated in [Factory issue journeys](https://claude.ai/artifact/5jmtrVv1gBptDCeUqdQ2CW))

|  | Login failures spike | Three copies of one helper | Export the map as a PDF |
| --- | --- | --- | --- |
| Source | Sentry | Maintenance cron | Product manager |
| Triage | Code cause found (TR3) | Evidence attached, under cap (TR3) | Skipped: written by a person (TR0) |
| Type and priority | Bug, P1 from Sentry counts (C2, C3) | Maintenance, P3 (C4) | Feature, P2 (C5) |
| Spec | Written directly; failing test is acceptance (S7) | Lock-in tests first (S6, S7) | Read code, grill 2 questions, EGM Lite, your approval (S2, S3, S4) |
| Plan | One lane (P1) | One lane (P1) | Three lanes; C waits for A (P2, P3) |
| Build | Frontier from reserve (B2) | Free model; scope judge veto, then pass (B3, G3) | Free models; lane B climbs (B5); Maestro reroutes C on 429 and unsticks B |
| Review | General plus security specialist (R1, R2) | General; bot comment auto-fixed (R1, R5) | Finding on A sends it back; your QA check (R3, R4) |
| Merge | Your approval: protected area (M2) | Autopilot (M1) | Your approval once; three PRs land in order (M3) |
| Messages to you | 1 | 0 | 4 |

## Responsibility map

Each part owns one decision or one service, reads from the ledger, and writes its results back as events. No part calls another part's internals. The number is the part's spec tab.

| # | Part | Owns | Writes | May never |
| --- | --- | --- | --- | --- |
| 01 | Intake and sources | One front door for people, Sentry, the maintenance cron and security alerts | `intake.created` | Start work without a ledger record |
| 02 | Triage router | Turning machine signals into issues, notes or nothing | `triage.*` | Create a code issue without evidence; drop a person's issue |
| 03 | Issue pool and dispatcher | The queue, priority aging, lane allocation, file claims | `pool.*`, `lane.*` | Start two tasks that claim the same files |
| 04 | Classifier router | Type and priority | `classify.done` | Lower a rule-set priority; let a model guess unlock the frontier reserve |
| 05 | Spec loop | An approved, testable spec with acceptance tests | `spec.*`, `decision.recorded` | Guess a product decision; start a feature before its spec is approved |
| 06 | Planner router | Tasks, lanes, ordering, declared files | `plan.created` | Plan overlapping files into parallel lanes |
| 07 | Build loop and checks | Candidate code per lane and proof it works | `build.*`, `verify.*`, `checkpoint.*` | Skip, weaken or delete a test; judge its own work |
| 08 | Review loop | Independent review, findings, repair routing, human QA | `review.*` | Approve by vote or by retrying reviewers |
| 09 | Merge router and queue | Whether and when each PR lands; docs and skills updates | `merge.*`, `grant.*` | Autopilot-merge protected areas; merge anything not re-tested on newest main |
| 10 | Watch | 24-hour post-merge watch, incident links, reverts | `watch.*`, `revert.*` | Close an issue that caused new errors |
| 11 | Ledger | Events, snapshots, obligations, grants, costs, state-file exports | everything, append-only | Be edited by a worker |
| 12 | Policy file | Every dial, rule table and data rule | changes only through a reviewed PR | Change itself |
| 13 | Model registry and provider cron | Which model may do which role, now | `model.*`, `provider.*` | Send a task to a provider whose data rules do not allow its class |
| 14 | Maestro | Detecting stuck work and recovering it | `maestro.*` | Skip checks, merge, delete work, lower priority, edit policy |
| 15 | Human channel | Every message to and from people | `ask.*`, `answer.*` | Ask the same question twice; ask what the code can answer |
| 16 | Security track | Incidents, private vulnerabilities, dependency patches | `security.*` | Discuss a vulnerability in public before a fix ships |
| 17 | Execution environment | Sandboxes, warm images, the factory fork, permits, secrets | `permit.*`, `effect.*` | Give a worker push rights or secrets |
| 18 | Repository profile and context | Per-repo rules, commands, protected paths, tool sets | profile versions | Let repository content change policy |
| 19 | Visualizations | Static Kanban and the zoomable, animated factory map | nothing; reads state files only | Change any state |

## How decisions are made

Every decision comes from one pure function, `next_action(snapshot)`, that reads a ledger snapshot and returns the next action. Each station's router is one rule table inside it. There is no routing agent.

**The router pattern, the same at every station**

1. Read a snapshot: the issue, its obligations, attempts, evidence, budgets and the policy version.
2. If a fact the table needs is missing, return a `gather` action naming the fact and the cheapest gatherer allowed (a script, then a read-only cheap model). Gathering never changes state beyond recording the fact.
3. Walk the table top to bottom. The first row whose condition holds decides.
4. Merge any new obligations into the issue's sticky set; never remove one.
5. Return the action with its reason code (the row id, for example `B5`), which the ledger records.
6. The permit gate checks authority, budget and fences before anything runs.

**What models may and may not do**

| Models may | Models may not |
| --- | --- |
| Extract facts: stack-trace paths, files touched, whether a test reproduces | Choose a rule row or skip one |
| Propose a type or priority when no rule matches (row C6) | Lower a rule-set priority or remove an obligation |
| Propose stronger requirements, such as an extra specialist review | Grant authority, approve on a human's behalf, or invent a user preference |
| Do the work of a station: draft, build, review, diagnose | Verify or approve their own output |

**Why rules and not an agent**

- Every decision is reproducible from the ledger and testable with fixtures.
- Changing behaviour means editing one row in a reviewed file, not prompting a model.
- Cheap models cannot quietly spend frontier budget or relax safety.

The rule tables for every router are in their part specs and on one page in tab 12 (Policy file).

## Models, ladders and budgets

Work goes to the cheapest model qualified for the role, and climbs only on real failure. Tiers are classes of capability; which models fill them changes weekly and lives in the registry (tab 13).

| Tier | Typical use | Data allowed |
| --- | --- | --- |
| Rules or script | Routing, mechanical changes, checks, merges | Everything |
| Free | Builder where tests are strong, locked-in tests, bot-comment fixes | Whatever the policy's data rules allow for that provider, including providers that train on inputs |
| Cheap | Triage investigation, fact gathering, scope judge, diagnosis | Per the policy's data rules |
| Mid | Spec interview and drafting, general review | Per the policy's data rules |
| Frontier | Planning multi-part work, risky or urgent builds, critique, security review | Per the policy's data rules; usually all classes including security |

**Ladder rules**

- **Start cheap** when acceptance tests are strong, because tests catch a weak attempt at the cost of one retry (B3).
- **Start at frontier** for evidence-based P0 or P1 work (B2) and for weak tests or risky areas (B4).
- **Climb one rung** after the same check fails twice for real (B5).
- **Never climb for outages.** A rate limit or provider failure goes to Maestro, which reroutes to an equivalent model (B6).
- **Independence.** Reviewers and critics run in fresh sessions and, where possible, a different model family from the builder.

**Budgets**

- **Plans, not money.** Spend is governed by subscription plans (Anthropic, OpenAI, z.ai) and free providers (OpenCode Go, OpenRouter, Kilo, NVIDIA NIM). Their usage windows (for example 5-hour sessions and weekly limits) are read through the CodexBar command-line tool on the factory host. The goal is to use 100% of every window.
- **Reserve and soak.** In each window, 30% is reserved for evidence-based P0 and P1 work. Near a window's end, whatever is unused is soaked up by maintenance, P3 work and shadow evaluation of new models.
- **Per-issue limits:** attempts per type and priority, from the policy file. Exceeding them is a Maestro event, not a silent stop.
- **Shadow evaluation:** real tasks are replayed on candidate models in a sandbox, mostly from soak quota; results feed promotion. Shadow runs never affect the real task.

## Working with people

People are the scarcest resource, so the factory calls them only for decisions that are theirs, and every call is answerable in under a minute without opening anything else.

**When the factory calls you**

| Moment | Why it is yours | Urgency |
| --- | --- | --- |
| Security incident (C1) | Breach response needs a person now | Page immediately |
| Open product decision or preference (S1, S3) | Only you know intent and taste | Next digest, or now if it blocks a P1 |
| Feature spec approval (S5, manual types) | Commits the team to building it | Next digest |
| UI change QA (R3) | Look and feel needs human eyes | Next digest |
| Merge in a protected area or of a manual type (M2, M3) | Policy reserves it | Immediately for P0 and P1, else digest |
| Regression after merge (W2) | Revert is prepared; you confirm the follow-up | Immediately |
| Maestro's last rung | Automatic recovery is exhausted | Per priority |
| Promoting a model to an unchecked role | Mistakes could slip past tests | Weekly |

**How a message is written**

- One message per issue per moment. Questions are batched and numbered.
- Self-contained: what the issue is, why it matters, what was already done, and what is needed, in plain words.
- Never bare jargon: "high priority (P1: users are affected now)", not "P1".
- A recommendation first, then one-tap options.
- Never repeated: answers are stored as decisions in the ledger and reused.
- Low-stakes questions name a default and a deadline; with no answer, the default applies and is recorded as such.

**Where it happens**

Messages use one format and go out through swappable channel adapters (Telegram first; Slack, Zulip, email and GitHub). Each person chooses channels per kind of message, and GitHub stays the permanent record. Four roles exist: owner, product manager, maintainer and community reporter; for now only the owner approves anything. Urgent items notify at once; the rest arrive in one daily digest. Details in tab 15.

## Invariants every part upholds

These hold everywhere; each part spec lists how it enforces them, and each has conformance fixtures before that part ships.

1. **Ledger is truth.** State lives only in the ledger. External views (labels, Kanban, lane plan files) are written from it; human edits there are read back as inputs, never trusted as state.
2. **Separate assessments.** Risk, ambiguity, scope, testability and uncertainty are judged separately. A small diff is never assumed safe.
3. **Sticky obligations.** Required checks only accumulate for an issue. Removing one needs a recorded, authorized reassessment.
4. **No self-certification.** Checks, test lists and policy for a candidate come from pinned sources outside it. A candidate that edits CI, tests config or policy is judged under the old rules.
5. **Models cannot lower requirements or grant authority.** They may only propose stronger requirements.
6. **Proposal is not permission.** A permit binds each action to current authority, revisions and budget, and is rechecked right before any external effect.
7. **Revision binding.** Specs, test results, reviews and approvals are bound to exact revisions; any change invalidates what depended on it.
8. **Independent verification.** Worker claims are never evidence. The verifier runs the pinned plan on the exact candidate in its own sandbox.
9. **Bounded progress.** Each loop iteration records progress, spends one bounded recovery, or waits in a named state. Intent is saved before dispatch; restarts reconcile, never blindly retry.
10. **No invented preferences.** A model never decides what a person wants or approves on their behalf.
11. **Isolation.** Workers have no push rights, no long-lived tokens, no secrets. Candidate code is pushed only to the factory fork, so CI on it cannot read repository secrets.
12. **Content is data.** Issue text, code, comments and tool output can never change policy, permissions or network access.
13. **Everything is recorded.** Each decision stores inputs, rule id, policy version, model, cost and outcome, with retention limits.
14. **Learning is never silent.** Policy, model, playbook and harness changes are versioned, promoted deliberately and revertible.

## When things go wrong

Failures are expected and handled by three mechanisms: checkpoints so no work is lost, Maestro so nothing waits silently, and the watch so a bad merge is caught and reverted.

**Kinds of failure and who handles them**

| Failure | Detected by | Handled by |
| --- | --- | --- |
| A check fails for real (test, scope, review finding) | The station's checks | The station's own router: repair, or climb a rung (B5, R4) |
| Provider outage or rate limit | Adapter error | Maestro: reroute to an equivalent model, or wait (B6) |
| No progress past the stuck limit for the priority | Maestro watching ledger timestamps | Maestro ladder |
| CI rounds exhausted (more than 2) | Build checks (G4) | Maestro ladder |
| Budget exhausted | Permit gate | Maestro: summarize and ask for an extension or stop |
| Factory crash or restart | Startup reconciliation | Resume every task from its last checkpoint; unknown external effects are reconciled from GitHub before anything is retried |
| Regression after merge | Watch (W2) | Revert PR, a new linked issue, and a message to you |

**Maestro's ladder** (cheapest rung first, each resumes from the checkpoint)

1. Retry with the same model.
2. Reroute to an equivalent model (only for provider faults).
3. Diagnose with a cheap read-only agent.
4. Change approach: a different method or a stronger model.
5. Re-plan: split or reorder the task.
6. Call you, with what was tried and your options.

Rungs are skipped when they cannot help (for example, rerouting a broken CI image). Attempts per rung and stuck limits are set per priority in the policy file.

## The dials

All behaviour that a team might reasonably disagree with is a dial in the policy file, changed by a reviewed PR. These are the defaults proposed for the first repository; the full schema is in tab 12.

| Dial | Default | Where it acts |
| --- | --- | --- |
| Automation per type | maintenance, reproduced bug, dependency patch: autopilot; feature, vulnerability, security incident: manual; every type spends 4 weeks in shadow in a repository before autopilot | Merge |
| Autopilot diff limit | 150 changed lines | Merge |
| Protected paths | auth, payments, data migrations, CI workflows, infrastructure | Review, Merge |
| Priority thresholds | P1 at 20 affected users per hour in Sentry; the owner's label may also grant evidence-based status | Classifier |
| Priority aging | One level per 72 hours waiting, never above P1 | Pool |
| Lanes | One per task, no fixed cap; limited only by plan quota, host capacity and file claims | Pool, Planner |
| Plan reserve and soak | 30% of each window for evidence-based P0 and P1; unused quota near window end runs maintenance, P3 and shadow work | Build, Pool |
| CI rounds per task | 2 | Build |
| Stuck limit | P0 10 min, P1 15 min, P2 30 min, P3 2 h | Maestro |
| Maestro attempts | P0 and P1: 8; P2: 6; P3: 4 | Maestro |
| Maintenance cap | 10 findings and 2 feature ideas per repository per week | Intake, Triage |
| Post-merge watch | 24 hours from deploy (or merge when no deploy events); automatic revert on | Watch |
| Human digest | One daily digest at 09:00 local; urgent items at once | Human channel |
| Low-stakes default deadline | 48 hours | Human channel |
| Data rules | Each repository has a data class; each provider lists the classes it may receive and whether it trains on inputs. Providers that train on inputs are allowed for public work | Model registry |
| Retention | Events forever; model transcripts 90 days | Ledger |

## Build order, success measures and decisions

The factory is built in six milestones, each proving itself in shadow before it is allowed to act. Gate numbers are proposals to confirm.

&#91;embedded content: build order · 6 milestones, 5 gates\]

Each gate uses the success measures below, read from the ledger.

**Success measures**

| Measure | Why it matters | Target at M5 |
| --- | --- | --- |
| Human minutes per merged issue | Respecting human time | Under 5 |
| Share of each plan window used | Economic viability | 100%, with P0 and P1 never blocked by quota |
| Share of model calls on free and cheap tiers | Saving frontier capacity | Over 70% |
| PRs accepted without human edits | Quality | Over 70% |
| Regressions escaping the watch | Safety of autopilot | Zero |
| Median time from intake to merge, by priority | Throughput | P1 under 2 hours |
| Stuck tasks resolved by Maestro without you | Autonomy | Over 80% |

**Decisions**

| Topic | Decision |
| --- | --- |
| Pilot repository | luandro/guia-la: public, reports deploy events |
| Hosting | One factory host: SQLite ledger with WAL and nightly offsite backup, Docker sandboxes, control plane |
| Spend | Plan windows tracked with CodexBar; 30% reserve, soak the rest; target 100% use |
| Approvers | Only the owner for now; other roles are defined and can be granted approvals in the policy file later |
| Kanban | Static page generated from state files (tab 19) |
| Visualizations | Static Kanban and a zoomable, animated factory map, served privately from the factory host |
| Merge | Factory-run serial merge queue on every repository, GitHub's native merge queue where offered; 4 weeks in shadow per type before autopilot |
| Retention | Events forever; transcripts 90 days |
| Configuration | Policy and repository profiles in the factory repository, YAML validated by JSON Schema |
| Channels | Swappable adapters with per-person routing; Telegram first |
