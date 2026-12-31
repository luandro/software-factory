# Software Factory — General Specification

- **Status:** Authoritative and the single source of truth for the factory. Changes go through a pull request reviewed by the owner.
- **Scope:** One lead at a time on Linux nodes that join with one command ([part 20](spec/20-nodes-and-council.md)); Rust-first control plane; GitHub issue intake; private local UI; incremental replacement of `transistir/skills`
- **Executable module:** Rust Cargo workspace in `transistir/factory-runtime` (crates `factory-*`), CLI `factory` (planned, not implemented; see [docs/stack.md](docs/stack.md))
- **Index/contract hub:** `~/Dev/AI/software-factory` (this repository)
- **Shared state:** `~/.software-factory` (ledger backed up nightly to Cloudflare R2)
- **Pilot repository:** `luandro/guia-la` (public; sends no Sentry or deploy events today)
- **Part specs:** [spec/README.md](spec/README.md) (20 parts: rule tables, fixtures, dials, decisions) · **Milestones and gates:** [spec/milestones.md](spec/milestones.md) · **Stack:** [docs/stack.md](docs/stack.md)
- **Goals:** [GOALS.md](GOALS.md) · **Glossary:** [GLOSSARY.md](GLOSSARY.md) · **Diagram (high level):** [spec/diagrams/00-architecture-loop.svg](spec/diagrams/00-architecture-loop.svg) (source [.mmd](spec/diagrams/00-architecture-loop.mmd)) · **Map (detailed, generated):** [spec/diagrams/00-architecture-map.svg](spec/diagrams/00-architecture-map.svg), generated from [architecture/model.json](architecture/model.json) · **Main view:** [index.html](index.html) (factory issue journeys, with a copy of every router's rule table). index.html and the diagrams are derived views: spec.md and spec/ win on any difference, and index.html's rule tables are generated from spec/ by `scripts/build_index_rules.py`; CI fails when they are stale.

## Purpose

Build an autonomous software factory that turns issues from people, Sentry, a maintenance cron and security alerts into small, verified pull requests, and merges them without a human in each turn. A person is called only when a decision is genuinely theirs: intent, taste, risky approvals and anything the factory cannot recover from on its own.

## Goals (the tie-breakers)

When a design choice is unclear, the higher goal wins.

1. **Safe.** Never sacrifice quality: escalate or wait, never downgrade. Nothing certifies its own work. Every change is a small pull request, the smallest reviewable and independently testable one, bound to the exact commit that was checked.
2. **Autonomous.** Routine work runs end to end without a person in each turn; people decide intent, taste and risky approvals.
3. **Economical.** Plans, not money: free and cheap models first, seniors spent sparingly but they gate, and every plan window used on eligible work, never on made-up work.
4. **Respectful of human time.** Few, batched, self-contained messages, each with a recommendation. The factory stays simple enough for one person to hold the whole loop: one lead at a time (an external dead-man switch notices when the whole factory is down), one writer, one authority, and every decision names the rule that made it.
5. **General.** Any repository joins with a profile and a policy entry and no code changes; models, harnesses, channels and sandbox backends sit behind adapters and can be swapped.

Full list in [GOALS.md](GOALS.md).

## The loop

<!-- BEGIN GENERATED:loop -->
```text
people / Sentry / maintenance crons
  -> 1 Intake and triage: clairic/clef gather facts; rules set type, priority, size
  -> 2 Spec creator (EGM): reads code first; asks only what code cannot answer
  -> 3 Planner and router: one lane per repo; the lane rule adds or drops lanes; cheapest qualified
  -> 4 Sandbox build (per lane): isolated worker; checkpoints to factory fork
  -> 5 Verifier: pinned checks on exact candidate; scope judge
  -> 6 Independent review: rules pick required reviewers from the ladder
  -> 7 Merge queue: autopilot per type after shadow; owner for protected
  -> 8 Effects and watch: reconcile merge; 24 h watch; revert on regression
  -> 9 Reflection: propose context/doc updates; cleanup
  -> 10 Observe: scorecard feeds eval map and shadow evaluation
  -> dashboard: waiting, owner, next action, cost per accepted change

SQLite authority anchors every transition, intent, reservation, event, and recovery path.
```
<!-- END GENERATED:loop -->

Each numbered stage has a **router**: a rule table read top to bottom, first matching row wins. Every decision comes from one pure function, `next_action(snapshot)`, over the SQLite ledger. Models gather facts and do the work; they never choose a rule row, lower a requirement or approve on a person's behalf. Stages 4–6 run in **lanes**, each holding one task; a repository starts with one lane and the lane rule ([part 03](spec/03-issue-pool-and-dispatcher.md)) adds or drops lanes; lanes rejoin at the merge queue.

## How decisions are made

Each station's router is one rule table inside `next_action`. There is no routing agent.

### The router pattern, the same at every station

1. Read a snapshot: the issue, its obligations, attempts, evidence, plan quota and the policy version.
2. If a fact the table needs is missing, return a `gather` action naming the fact and the cheapest gatherer allowed (a script, then a read-only cheap model). Gathering never changes state beyond recording the fact.
3. Walk the table top to bottom. The first row whose condition holds decides. After the action's result is recorded, the table is walked again; a row whose work is already done no longer matches.
4. Merge any new obligations into the issue's sticky set; never remove one.
5. Return the action with its reason code (the row id, for example `B5`), which the ledger records.
6. The permit gate checks authority, plan quota and fences before anything runs.

### What models may and may not do

| Models may | Models may not |
| --- | --- |
| Extract facts: stack-trace paths, files touched, whether a test reproduces | Choose a rule row or skip one |
| Propose a type or priority with a probability when no rule sets it; row C6 decides whether to take it | Lower a rule-set priority or remove an obligation |
| Propose stronger requirements, such as an extra specialist review | Grant authority, approve on a human's behalf, or invent a user preference |
| Do the work of a station: draft, build, review, diagnose | Verify or approve their own output |

### Why rules and not an agent

- Every decision is reproducible from the ledger and testable with fixtures.
- Changing behaviour means editing one row in a reviewed file, not prompting a model.
- Cheap models cannot quietly spend frontier quota or relax safety.

Rule tables are defined in their part specs, and a rule is changed there; the part spec wins on any difference. The policy file ([spec/12-policy-file.md](spec/12-policy-file.md)) holds the values the rules read (thresholds, limits, automation levels, protected paths) and carries the router rows to the running factory as a copy that must match the part specs.

## Classification (hybrid)

- **clairic** extracts typed fields (severity, component, error class, affected files, confidence) from an issue, Sentry event or maintenance finding.
- **clef** answers narrow typed questions (size S/M/L, risk, touches a protected area) with a probability per option. Its answers are facts with a probability, never the decision.
- **Rule tables decide** from those facts plus hard data: **size** (S/M/L, from the size table in [part 04](spec/04-classifier-router.md)), **risk** (protected paths and obligations), **type** (bug, maintenance, feature, dependency, security incident, vulnerability) sets how much automation is allowed; **priority** sets urgency, always shown with its meaning: P0 emergency, P1 users affected now (20 affected users per hour in Sentry, or the owner's label), P2 normal, P3 whenever capacity is spare.
- **Low confidence is a missing fact**: the work goes up a level, never down. A model-proposed priority never unlocks the urgent reserve.
- Machine-made items pass **triage** first: duplicates are linked, noise becomes a note, and only evidence-backed findings become issues. Issues written by people skip triage.

## Tiered flows

Size (an output of the classifier's size rules) and type choose the path, so small work never pays the large-task tax.

| Size | Spec creator (EGM) | Build | Review | Merge |
|---|---|---|---|---|
| **Small** | direct spec | cheapest qualified route | rule-required reviewers, starting at open-code-review | per type (see Merge policy) |
| **Medium** | spec + dependencies; owner approves features | cheapest qualified | one rung above the risk floor | per type |
| **Large** | senior splits scope into lanes | stronger qualified model | full ladder as needed | per type; features owner, or behind a release gate per type |

## Spec creation

The code and past decisions answer first; the owner answers only what is theirs, in one batched message with a recommendation per question. Risky designs get a cold critique (EGM: a critic in a fresh session that never saw the conversation). Acceptance becomes executable tests before any code. Specs live in the ledger with a copy at `specs/<issue>.md` in the target repository.

## Planning and lanes

The planner splits a spec into the smallest independently testable tasks, each declaring the files it will touch. Each repository starts with one lane: tasks run in plan order. The lane rule adds one lane at a time, automatically and reported in the digest, when over a rolling 4 weeks (at least 20 tasks) independent ready tasks wait a median of more than 1 day and under 20% of ready tasks overlap on declared files; it drops one when integration failures plus forced re-reviews exceed 10% of merges ([part 03](spec/03-issue-pool-and-dispatcher.md)). Plan quota, room on the nodes for the whole run ([part 20](spec/20-nodes-and-council.md)) and file claims still limit lanes, since tasks touching the same files run in order, and lanes never bypass an owner gate. Feature branches only when a change cannot ship in pieces.

## Routing, quota and the eval map

- The router picks the **cheapest model that clears the role's eval and risk bar**, and climbs one rung after the same check fails twice for real. Urgent, evidence-based P0/P1 work and weak-test or risky areas start at a senior. A build on a free pool never climbs out of it to a paid plan without the owner's choice ([part 13](spec/13-model-registry-and-provider-cron.md#model-source)).
- **Plans, not money.** Spend limits are subscription plan quotas, never money. Anthropic, OpenAI and z.ai plan windows are read with CodexBar; free routes come from `free-models` (OpenRouter, Kilo, NVIDIA NIM, OpenCode's free models and others). OpenCode Go is a paid plan. 30% of each window is reserved for evidence-based P0/P1; after 80% of a window has elapsed, unused quota runs maintenance, P3 and shadow evaluation. Spare quota may run eligible maintenance, security scans and shadow evaluation, or go unused: keeping capacity busy never justifies making up work or weakening admission.
- **Data rules** are configurable per provider and per repository data class (public, internal, private, security); providers that train on inputs are allowed for public work.
- **Evidence before trust.** A model plays a role only after it passes a smoke test, and the independent verifier judges what it builds. A role gets an eval suite once a model or prompt change causes a regression the verifier missed (owner, 2026-12-22); from then on its models must also clear the suite's floor and the shadow runs. Promotion is automatic only for roles tests can check; every other role, above all reviewers, critics and planners, needs the owner. Each registry entry pairs a model with its harness. Prompts, eval suites and advisory scorers are versioned files in the factory repository; a changed prompt passes its role's suite, once the role has one, before it can merge. Four named exceptions: a rollback to a role version that already held production merges at once; the roster of a role or prompt variant with no production entry, new or fully demoted, skips shadow runs, because there is nothing to compare with, and needs the owner; the walking skeleton's builder, or each entry of its free pool, works after a smoke test only; so do M1's investigator and observer, which only record decisions ([part 13](spec/13-model-registry-and-provider-cron.md)).
- If no qualified model is free, work **waits** and the dashboard says why.

## Review ladder

<!-- BEGIN GENERATED:ladder -->
`open-code-review` (automated first pass) `sol` → `opus` → `fable` → `astra (Astra 6.3)` → `OhMyBug`: the ordered pool that review rules draw from. Review starts at the rung the risk requires and advances when a reviewer cannot establish acceptance. A change that drifts from spec resets checks and review on the new commit.
<!-- END GENERATED:ladder -->

Review rules decide **who must review**: always one independent reviewer, a specialist for protected areas (auth, payments, data migrations, CI, infrastructure), the owner for a short QA checklist on UI changes (behind a release gate, on staging before the batch goes live). The ladder above is the ordered pool those rules draw from. Reviewers see the spec, the diff and the check results, never the builder's reasoning, and use a different model family from the builder where one qualifies. A finding counts when a failing test or the spec backs it, or, for security, concurrency and data-loss problems, a reproducible analysis when no failing test is practical; other findings are filed as P3 follow-up issues. Bot and CI comments are fixed automatically.

## Repair and recovery

- A credible finding sends that lane back to build, **up to 3 repairs** per task.
- **Budget per issue.** When the owner approves a spec, they set its importance and the most attempts and minutes it may spend. Types that skip spec approval (bugs, maintenance, dependency patches) get a default budget by priority from the policy file. The budget is a number of attempts and minutes, cumulative across every attempt (repair, review, Maestro rung, re-planned task); window resets, model switches, aging and re-planning never refill it, and the ledger keeps the original allowance and each increase apart. Every quota-consuming permit reserves its allowance first, and the dispatcher (D6) and build router (B7) check it. When it runs out, the issue parks and the owner is asked once whether to raise it; an evidence-based P1 gets one automatic extension of its original budget from the reserve while the ask is pending, then parks; P0 and security incidents continue under their emergency limits.
- **Maestro** handles everything stuck: no progress past the limit for its priority (P0 10 min, P1 15, P2 30, P3 2 h), provider faults, exhausted repairs or CI rounds (2 per task). Its ladder, cheapest rung first: retry, reroute (provider faults only), diagnose with a read-only agent, change approach, re-plan, call the owner. Every rung resumes from the task's last checkpoint. Maestro may rebuild images, clear caches, restart runners and bump a broken dev tool through a normal PR; it may never skip checks, merge, delete work or edit policy.

## Merge policy

The policy file sets each type's automation **ceiling**; the ledger records its effective level **per type and repository**:

- maintenance and reproduced bugs: ceiling **autopilot**. Autopilot requires **4 weeks in shadow, at least 10 qualifying decisions, zero unsafe calls** (the factory would have merged a change the owner rejected) **and owner activation** per repository and type. Until then the factory records what it would have done and the owner merges; a qualifying decision is one per distinct PR, on the exact candidate, recorded before the owner's outcome. Once their ceiling is raised, only dependency patches may pool up to half their decisions from the owner's other repositories. An attributed regression **immediately returns that type to shadow** and holds its queued autonomous merges; reactivation needs 2 fresh weeks, 10 new clean decisions and a fresh owner grant ([part 09](spec/09-merge-router-and-queue.md));
- features, dependency patches (until the verifier can accept a lockfile change), vulnerabilities and security incidents: ceiling **manual**, never shadow or autopilot: **owner approves**;
- any protected area, or a diff over 150 lines: **owner approves**. Changes to the factory's own safety code (policy, verifier, permits, merge) always need owner review.

Where a merge publishes nothing, the owner can turn on a **release gate**: maintenance, reproduced bugs and features then earn autopilot after 10 correct calls in a row and a grant, up to 400 lines with a second reviewer over 150, and the owner approves each batch on staging before it goes live ([part 09](spec/09-merge-router-and-queue.md#release-gate)). In every repository, third-party code, personal data and tracking, security fixes and weakened tests also ask the owner.

No other rule merges without the owner.

Merges go one at a time, through the factory's own serial merge queue once a repository has more than one lane, each re-tested on the newest main, bound to the exact verified head.

## After merge: watch, reflection, observe

- **Watch:** 24 hours from deploy (or merge where no deploy events). A new error linked to the PR by files and release (or by first appearing after the merge, where no deploys are reported) opens a revert: automatic for autopilot types on confident attribution, prepared and asked for manual types. Silence is not health: a window with no telemetry, or one that overlapped a factory outage, is unobserved and extended, never closed as clear. The one exception is a project that sends neither Sentry nor deploy events: green CI on main closes its issue, without autopilot credit outside a release gate. The factory pings an external dead-man switch every 10 minutes, which alerts the owner when the whole factory goes quiet.
- **Reflection:** propose context and doc updates (user guide, changelog, skills, architecture artifacts) and clean up ([part 18](spec/18-repository-profile-and-context.md)). A PR that only updates docs or context makes no further reflection proposals.
- **Backlog grooming (weekly cron):** considers only open, unstarted P3 work the factory generated itself (review advice, reflection proposals, maintenance findings) that has no defect evidence, security status or owner commitment; merges duplicates and related items into one issue, keeping every reference, parks or closes items not worth pursuing. Scripts check eligibility first, clairic extracts the facts, clef scores how worth pursuing each item is, and policy thresholds decide keep, park, merge or close; uncertain items stay unchanged. Every change is recorded in the ledger with its reason and can be undone. Grooming never creates work; the weekly cap on self-generated issues stays as a safety net ([part 01](spec/01-intake-and-sources.md)).
- **Observe:** the scorecard (cost per accepted change, human minutes, plan-window use, escaped regressions) feeds the eval map and shadow evaluation.

## People and channels

The factory calls the owner for: security incidents (paged on every channel until acknowledged), open product decisions, feature spec approval, UI QA, protected or manual-type merges, regressions, Maestro's last rung, and promoting models to unchecked roles. Messages are one structured format rendered by swappable adapters (Telegram first; Slack, Zulip, email; GitHub always as the record), routed per person and message kind, batched into one daily digest unless urgent, self-contained, with a recommendation, never repeated, and never bare jargon.

**Backpressure.** Before a question goes to the owner, the cheapest qualified senior checks it once, charged to the issue, so it arrives with a short summary and a recommendation; it is checked again only on material new evidence, never delays an urgent notification, and is skipped when no budget or permitted provider is left; it is never required before asking the owner. Items that wait only because reviewers disagreed or were unsure can be settled by that check when evidence settles them. Hard owner gates (feature specs, UI QA, protected or manual-type merges, releases) still wait for the owner; no model approves on a person's behalf. At **5 distinct unresolved owner decisions** across all repositories, undelivered asks included, new work that will need the owner is deferred before it spends anything (D7) and resumes by itself below 5; work that needs nobody, evidence-based P0/P1 and security incidents continue ([part 15](spec/15-human-channel.md)). Roles: owner, product manager, maintainer or reviewer, community reporter; for now only the owner approves anything.

## Views

A **static Kanban** (with "Waiting on you" and "Stuck" columns) and a **zoomable, animated factory map** (factory → station → one issue's replay, with live statistics) both read only the state files the ledger exports. The detailed architecture map (`spec/diagrams/00-architecture-map.svg`) is generated from `architecture/model.json`, and CI fails when it is stale. The animated map in index.html and the high-level loop diagram are drawn by hand and reviewed with the spec; only index.html's rule tables are generated, from spec/. Served privately from the factory host over loopback or Tailscale only; there is no public mode and no password login.

## Safety, staged with releases

Safety arrives when the step it protects is first built, so development can run in quick release cycles from day one.

Every attempt runs in one fresh sandbox with no direct network. All egress goes through the broker and its proxy; model calls go through the credential broker, so workers never reach a model endpoint directly. The sandbox is one rootless Docker container per attempt ([part 17](spec/17-execution-environment.md)).

| Safety piece | Protects against | Arrives |
|---|---|---|
| Workers without credentials, broker-only egress, credential broker | Leaked keys, data sent where policy forbids | First worker launch |
| Factory-owned fork for candidate code, with Actions disabled and no push-triggered system running it with secrets | CI or preview deployments running candidate code with repository secrets | First push |
| Effect log and destination reconciliation | Not knowing whether a push or merge happened; doing it twice | First external effect (M0) |
| Recheck before every external effect | Merging code that changed after review, or an expired approval | First external effect (M0) |
| Fences on task ownership | Two workers owning one task after a restart | Parallel lanes |
| Generic outbox and replay | Lost actions in complex failure chains | Only if a real failure shows the need |

The effect log and the recheck are the only outbox the factory has from M0: each external effect is written as an intent, rechecked immediately before it is sent, and reconciled against the destination when its outcome is unknown. After a lost reply it reads GitHub, and sends once more only if the effect is proved absent. A generic outbox that queues and resends effects, and replay cursors, wait until a real failure shows the need ([part 11](spec/11-ledger.md)).

## Development loop

The factory is built the way it will work: a **walking skeleton** first (every stage running end to end on `guia-la` in its thinnest form), then short releases that each thicken one stage. Every release goes **spec → build → QA → release**, with a changelog a person can test from: what changed and why, numbered test steps with expected results, risk and rollback, known limits. From M2 the factory builds its own low-risk issues; changes to its safety code always need owner review. Milestones, gates and the release note format: [spec/milestones.md](spec/milestones.md).

## Reuse (do not rebuild)

The factory consumes the modules that already run as adapters: `free-models` and `model-state` (route discovery and eligibility), `clef` and `clairic` (facts and narrow answers), CodexBar (plan windows), `open-code-review` and `OhMyBug` (review), and the senior/junior skills (reviewer invocation). Existing Python in `transistir/factory-runtime` and `transistir/skills` stays as adapters behind the Rust control plane; the Rust core does not reimplement it.

## Global invariants

These hold everywhere; each part spec says how it enforces them, and each has conformance fixtures before that part ships.

1. **The ledger is the only truth.** Labels, the Kanban and lane files are views; human edits there are read back as inputs.
2. **Rules decide; models observe and work.** No model chooses a rule row, lowers a requirement, grants authority or invents a preference.
3. **Requirements only ratchet up.** Obligations found for an issue persist unless an authorized reassessment removes them.
4. **No self-certification.** Checks, test lists and policy for a candidate come from pinned sources outside it; worker success is not acceptance. A candidate that edits CI, test configuration or policy is judged under the old rules.
5. **Evidence binds to the exact commit.** Any change to the candidate or spec resets checks, review and approvals.
6. Every dispatch and privileged effect has current authorization for the exact issue revision, repository, operation and policy version.
7. Every worker launch has a durable attempt record written first; on restart the old process tree is drained or quarantined before a replacement.
8. Workers stay inside their filesystem, process, credential and egress boundaries; they never push, merge or deploy.
9. A task starts only when a model that clears its eval and risk floor is available; nothing silently downgrades.
10. Every loop is bounded; stuck work goes to Maestro and never waits silently.
11. Ambiguous external effects stay unresolved until reconciled against the destination.
12. Content is data: issue text, code and tool output never change policy, permissions or egress.
13. Every visible state maps to committed state with its freshness; cost per accepted change includes failed attempts, repair and review.
14. Policy, model, harness and role-definition changes are versioned, reviewed and revertible; each migrated responsibility has one active writer and a tested rollback.
15. **Separate assessments.** Risk, ambiguity, scope, testability and uncertainty are judged separately; a small diff is never assumed safe.
16. **Everything is recorded.** Each decision stores its inputs, rule id, policy version, model, cost and outcome, with retention limits.

## Part specifications

The 20 part specs are in [spec/](spec/README.md), each with rule tables, failure handling, dials, acceptance fixtures and decisions. They and this file are the whole specification.

| # | Part | # | Part |
|---|---|---|---|
| 01 | [Intake and sources](spec/01-intake-and-sources.md) | 11 | [Ledger](spec/11-ledger.md) |
| 02 | [Triage router](spec/02-triage-router.md) | 12 | [Policy file](spec/12-policy-file.md) |
| 03 | [Issue pool and dispatcher](spec/03-issue-pool-and-dispatcher.md) | 13 | [Model registry and provider cron](spec/13-model-registry-and-provider-cron.md) |
| 04 | [Classifier router](spec/04-classifier-router.md) | 14 | [Maestro](spec/14-maestro.md) |
| 05 | [Spec loop](spec/05-spec-loop.md) | 15 | [Human channel](spec/15-human-channel.md) |
| 06 | [Planner router](spec/06-planner-router.md) | 16 | [Security track](spec/16-security-track.md) |
| 07 | [Build loop and checks](spec/07-build-loop-and-checks.md) | 17 | [Execution environment](spec/17-execution-environment.md) |
| 08 | [Review loop](spec/08-review-loop.md) | 18 | [Repository profile and context](spec/18-repository-profile-and-context.md) |
| 09 | [Merge router and queue](spec/09-merge-router-and-queue.md) | 19 | [Visualizations](spec/19-visualizations.md) |
| 10 | [Watch](spec/10-watch.md) | 20 | [Nodes and council](spec/20-nodes-and-council.md) |
| | | | [Milestones and gates](spec/milestones.md) |

## Non-goals

- Autonomous deploy; the factory ends at merge plus the watch. Deployment is each project's own pipeline.
- Replacing product judgement; intent, trade-offs and taste stay with people.
- A routing agent or general workflow engine; routing is rules.
- Public multi-user UI; authentication beyond loopback or Tailscale.
- Exact quota settlement against shared provider counters.
- Generic outbox and replay until a failure justifies them.
- SLSA/in-toto attestations as a merge precondition.
- Rebuilding free-route discovery, role eligibility, extraction or typed decisions.

## Research basis

Incorporates lessons from [staltz/fabrica](https://github.com/staltz/fabrica),
[deepseek-ai/dsh-superagent-prototype](https://github.com/deepseek-ai/dsh-superagent-prototype),
[openai/symphony](https://github.com/openai/symphony),
[Agent-Field/CodeAF](https://github.com/Agent-Field/CodeAF),
[alibaba/open-code-review](https://github.com/alibaba/open-code-review),
[OhMyBug](https://ohmybug.ai), Cloudflare's System-One models
[clef](https://developers.cloudflare.com/workers-ai/models/clef/) and
[clairic](https://developers.cloudflare.com/workers-ai/models/clairic/), and research on
Devin, Warp/Oz, Stripe Minions, Ramp, Spotify Honk, Factory.ai and OpenAI's internal factory. Full notes under
`~/Dev/AI/research_notes/Software factory architecture sources/`.
