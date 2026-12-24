# Part specs

The detailed specification of each part of the factory. [spec.md](../spec.md) is the entry point: purpose, goals, architecture summary and the global invariants every part upholds. The files here hold each part's rule tables, failure handling, dials, acceptance fixtures and decisions. Milestones and gates are in [milestones.md](milestones.md).

Changes to these files go through a pull request reviewed by the owner.

## Parts

Each part owns one decision or one service, reads from the ledger, and writes its results back as events. No part calls another part's internals.

| # | Part | Owns | Writes | May never |
| --- | --- | --- | --- | --- |
| 01 | [Intake and sources](01-intake-and-sources.md) | One front door for people, Sentry, the maintenance cron and security alerts | `intake.*` | Start work without a ledger record |
| 02 | [Triage router](02-triage-router.md) | Turning machine signals into issues, notes or nothing | `triage.*` | Create a code issue without evidence; drop a person's issue |
| 03 | [Issue pool and dispatcher](03-issue-pool-and-dispatcher.md) | The queue, priority aging, lane allocation, file claims | `pool.*`, `lane.*`, `claim.*` | Start two tasks that claim the same files |
| 04 | [Classifier router](04-classifier-router.md) | Type, priority and size | `classify.done` | Lower a rule-set priority; let a model guess unlock the frontier reserve |
| 05 | [Spec loop](05-spec-loop.md) | An approved, testable spec with acceptance tests | `spec.*`, `decision.recorded` | Guess a product decision; start a feature before its spec is approved |
| 06 | [Planner router](06-planner-router.md) | Tasks, lanes, ordering, declared files | `plan.created` | Plan overlapping files into parallel lanes |
| 07 | [Build loop and checks](07-build-loop-and-checks.md) | Candidate code per lane and proof it works | `build.*`, `verify.*`, `checkpoint.*`, `scope.veto`, `ci.round` | Skip, weaken or delete a test; judge its own work |
| 08 | [Review loop](08-review-loop.md) | Independent review, findings, repair routing, human QA | `review.*`, `qa.*` | Approve by vote or by retrying reviewers |
| 09 | [Merge router and queue](09-merge-router-and-queue.md) | Whether and when each PR lands; docs and skills updates | `merge.*`, `grant.*` | Autopilot-merge protected areas; merge anything not re-tested on newest main |
| 10 | [Watch](10-watch.md) | 24-hour post-merge watch, incident links, reverts | `watch.*`, `revert.*`, `incident.linked`, `issue.*` | Close an issue that caused new errors |
| 11 | [Ledger](11-ledger.md) | Events, snapshots, obligations, grants, costs, state-file exports | everything, append-only | Be edited by a worker |
| 12 | [Policy file](12-policy-file.md) | Every dial and data rule, and the rule rows generated from the part specs | changes only through a reviewed PR | Change itself |
| 13 | [Model registry and provider cron](13-model-registry-and-provider-cron.md) | Which model may do which role, now; role definitions, eval suites and scorers | `model.*`, `provider.*`, `eval.completed`, `eval.scored` | Send a task to a provider whose data rules do not allow its class |
| 14 | [Maestro](14-maestro.md) | Detecting stuck work and recovering it | `maestro.*` | Skip checks, merge, delete work, lower priority, edit policy |
| 15 | [Human channel](15-human-channel.md) | Every message to and from people | `ask.*`, `answer.*` | Ask the same question twice; ask what the code can answer |
| 16 | [Security track](16-security-track.md) | Incidents, private vulnerabilities, dependency patches | `security.*` | Discuss a vulnerability in public before a fix ships |
| 17 | [Execution environment](17-execution-environment.md) | Sandboxes, warm images, the factory fork, permits, secrets | `permit.*`, `effect.*`, `sandbox.*` | Give a worker push rights or secrets |
| 18 | [Repository profile and context](18-repository-profile-and-context.md) | Per-repo rules, commands, protected paths, tool sets | profile versions | Let repository content change policy |
| 19 | [Visualizations](19-visualizations.md) | Static Kanban and the zoomable, animated factory map | nothing; reads state files only | Change any state |
| 20 | [Nodes and council](20-nodes-and-council.md) | Machines that join and leave, capacity slots, the elected lead, ledger copies | `node.*`, `slot.*`, `council.*`, `lead.*`, `run.expired` | Have two leads; let a model vote on the lead |

## How each part spec is written

Part specs use these sections, in this order, so they can be compared and reviewed side by side. A part leaves out a section that does not apply to it (for example, a service with no rule table has no Decision rules):

1. **Responsibility**: what it owns and what it does not.
2. **Inputs**: what it reads.
3. **Decision rules**: its rule table and how it is walked (routers: first matching row wins, walked again after each action; part 12 lists the exceptions).
4. **Behaviour**: how it works, step by step.
5. **Outputs**: the ledger events it writes.
6. **Who does the work**: rules, scripts or model tiers.
7. **People**: when it calls a human.
8. **Never**: what it must not do, and how that is enforced.
9. **Failure and recovery**.
10. **Dials**: what the policy file controls.
11. **Acceptance fixtures**: tests that must pass before it ships.
12. **Decisions**.

Each spec ends with the decisions taken for it. Numbers not covered by a decision are defaults, set in the policy file ([part 12](12-policy-file.md)).

## Worked examples

Three issues on their way through the factory, with the rule ids that decide each step. The same stories are animated in [index.html](../index.html); names and numbers are illustrative.

|  | Login failures spike | Three copies of one helper | Export the map as a PDF |
| --- | --- | --- | --- |
| Source | Sentry | Maintenance cron | Product manager |
| Triage | Code cause found (TR3) | Evidence attached (TR3) | Skipped: written by a person (TR0) |
| Type, priority and size | Bug, P1 from Sentry counts; size L because login code is protected; specialist review required (C2, C3, C8, SZ1) | Maintenance, P3; size S (C4, SZ3) | Feature, P2; size M: 3 modules, nothing protected (C5, SZ2) |
| Spec | Written directly; failing test is acceptance (S7) | Lock-in tests first (S6, S7) | Read code, grill 2 questions, EGM Lite, your approval (S2, S3, S4) |
| Plan | A senior plans; one small change, so one lane (P1) | One lane (P1) | Three lanes; C waits for A (P2, P3) |
| Build | Frontier from reserve (B2) | Free model; scope judge veto, then pass (B3, G3) | Free models, since size M with strong tests (B3); lane B climbs (B5); Maestro reroutes C on 429 and unsticks B |
| Review | Frontier general reviewer (size L) plus security specialist (R1, R2) | General review starting at open-code-review (size S); bot comment auto-fixed (R1, R5) | General review one rung above the floor (size M); finding on A sends it back; your QA check (R1, R3, R4) |
| Merge | Your approval: protected area (M2); the queue lands it (M6) | Branch updated, then autopilot (M4, M1) | Your approval once; the queue lands three PRs in order (M3, M6) |
| Messages to you | 1 | 0 | 4 |
