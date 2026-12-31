# Milestones and gates

The factory is built the way it will work. A **walking skeleton** comes first: every stage running end to end on `luandro/guia-la` in its thinnest form. Short releases then thicken one stage at a time. Each milestone proves itself in shadow before it is allowed to act, and moves on only when its gate is met, measured from the ledger.

## Milestones

| Milestone | Scope | Gate to move on |
| --- | --- | --- |
| SK Walking skeleton | One labelled guia-la issue through the thinnest form of every stage: GitHub intake, ledger, one policy rule, one harness with one fixed model in a fresh sandbox, independent verifier running Vitest, permit-gated push and PR to the factory fork, owner merges by hand | The run reaches a verified PR, the owner's merge is recorded, the run replays from the ledger, and the safety fixtures of every slice pass (owner decision, 2026-12-14) |
| Ten issues | About 10 real guia-la issues picked by the owner go through the skeleton, one at a time and started by hand, at least one of them a planned phase slice. An item from M0 to M2 is pulled forward only when a run fails for lack of it (owner, 2026-12-22) | 10 issues walked; for each one that stopped short of a verified PR, the ledger says why; the failures decide the order of M0 to M2 |
| N1 Worker nodes | Join, drain, leave and remove with one fixed lead on an always-on machine; whole-run reservations; shared copies and limits per run; reused base result; fences in the protocol ([part 20](20-nodes-and-council.md)). May run beside the ten issues, because two of the first three live attempts stopped for lack of disk (proposed 2026-12-24) | A second machine joins with one command and builds a real issue; ND1 to ND7, ND16 to ND18, ND21, ND22 and ND27 pass; no run stops after its first model call because its node ran out of disk |
| N2 Node council | Scoring, the one approval question, three voters, replicated ledger, election, takeover | ND8 to ND13, ND19, ND20, ND23 to ND26, ND29, ND30 and ND32 pass on real machines, by switching them off and cutting their network; a week with no loss of ledger entries |
| N3 Council upkeep | Changing a seat, removing a compromised node | ND14, ND15, ND28 and ND31 pass |
| M0 Foundations | Ledger, policy file + schema, repository profile, role definitions, factory fork, effect log, permit gate with a recheck before every external effect, credential broker, conformance fixtures | M0-scoped fixtures pass (every other fixture is assigned to the milestone that implements it); fork eligibility check green on guia-la |
| M1 Shadow routing | Intake, triage, classifier, pool live on guia-la; decisions recorded, no code changed; state files + static Kanban | Triage, classifier, priority aging and Kanban are deferred until labelling by hand is a measured burden (owner, 2026-12-22); then type and priority match the owner's labels on 18 of the next 20 issues |
| M2 Build and verify | One lane: build loop, checks, checkpoints, basic Maestro, CodexBar quota; PRs to the fork, owner merges | 4 of the next 5 owner-picked issues reach a verified PR; zero self-certification incidents |
| M3 Spec and review | Spec loop (grill, EGM), review loop, human channel with digest and Telegram adapter | 70% of PRs accepted without edits; under 5 human minutes per issue |
| M4 Lanes and merge queue | Parallel lanes, merge router in shadow, watch and revert, factory map | Shadow merge decisions match the owner's for 4 weeks; no lane collisions; the lane rule ([part 03](03-issue-pool-and-dispatcher.md)) runs per repository and changes the lane limit on its own |
| M5 Autopilot | Autopilot for maintenance then reproduced bugs, model promotion, maintenance cron | Each type joins autopilot only through an owner grant after 4 weeks in shadow (no minimum behind a release gate, [part 09](09-merge-router-and-queue.md#release-gate)), 10 qualifying decisions and no unsafe call; a demotion is shown to work: an attributed regression returns the type to shadow at once, holds its queued autonomous merges, and reactivation is refused without 2 fresh weeks (outside a release gate), 10 new clean decisions and a fresh grant |

Work items are named by milestone and number (for example M2-04); the development plan numbers them all. These are already referenced by the spec:

| Item | What it decides or delivers |
| --- | --- |
| M2-04 Sandbox spike | Dropped (owner, 2026-12-22): the skeleton already runs one rootless Docker container per attempt, and [part 17](17-execution-environment.md) adopts it. |
| M2-06 guia-la runner adapter | Runs guia-la's Vitest suite through the factory's runner adapter ([docs/stack.md](../docs/stack.md)). |
| M2-18 Simulated user | Adopted 2026-12-11: a Playwright driver that walks the changed flows and produces the proof-of-work bundle (fixtures BU12, BU13). |

The walking skeleton is its own first milestone (SK). Ten real issues follow, and what they show decides what M0 to M2 thicken first. Gates use counts, not percentages over weeks, because guia-la gets too few issues for a percentage to mean anything. Gate numbers are defaults: the development plan may refine them with reasons, and the owner approves the change.

## Development plan

Before M0 starts, a development plan is written and approved by the owner. It is a document plus the text of GitHub-ready issues (title, body, labels, fixtures); issues are created only after the owner approves the plan. It must contain:

1. **Reuse map.** For each of the 20 parts, what already exists in the repositories (file, function) and whether to reuse, adapt or replace it.
2. **Work breakdown by milestone.** Epics per part, then issues small enough to be one PR each. Every issue lists its part spec, its acceptance fixtures (ids such as `BU3`, `MA1`) as its definition of done, its dependencies and its declared files.
3. **Delivery loop.** How each release goes spec, build, QA, release (see Releases below): which spec slice it implements, the TDD evidence required, the junior-harness and senior-merge-gate rule, branch and PR conventions, versioning (semantic versions and tags), cadence, how a release is deployed to the factory host and rolled back, and how the release note reaches the owner (digest and GitHub release).
4. **Test strategy.** Unit tests, fixture conformance, ledger replay, sandbox isolation tests, end-to-end runs on guia-la, and the views' own checks.
5. **Risk register.** The top risks (for example quota exhaustion, sandbox escape, flaky CI, merge-queue misconfiguration), each with a mitigation and an owner.
6. **Timeline.** A sequenced plan with milestones and gates, and the place of the walking skeleton in it; no calendar promises beyond what the owner confirms.
7. **Remaining questions.** Only genuine gaps, asked one at a time.

## Migrating existing modules

`transistir/skills` and the Python in `transistir/factory-runtime` are replaced one responsibility at a time, never all at once:

1. List the real consumers, launchers, timers, file formats and writers of the responsibility.
2. Extract it as a small piece with its contract and fault tests.
3. Run the new piece in shadow and compare its decisions and outcomes with the old one.
4. Hand over at one explicit checkpoint (`factory migrate <capability> active`); the old and new paths never dispatch the same issue.
5. Check every consumer on the new path, then archive the old path and update the skills' text to point at the shared state.

At every checkpoint each responsibility has exactly one active writer, and `factory migrate <capability> rollback` restores both the data and the ownership, not just a flag.

## Dogfooding

From M2 the factory builds its own low-risk issues. Changes to its safety code (policy, verifier, permits, merge) always need the owner's review.

## Success measures

Each gate uses these measures, read from the ledger.

| Measure | Why it matters | Target at M5 |
| --- | --- | --- |
| Human minutes per merged issue | Respecting human time | Under 5 |
| Share of each plan window used | Economic viability | All of it that eligible work can use, never made-up work; P0 and evidence-based P1 never wait for window quota while within their issue budget (P1: one grace extension, then parks) |
| Share of model calls on free and cheap tiers | Saving frontier capacity | Over 70% |
| PRs accepted without human edits | Quality | Over 70% |
| Regressions escaping the watch | Safety of autopilot | Zero |
| Median time from intake to merge, by priority | Throughput | P1 under 2 hours |
| Stuck tasks resolved by Maestro without you | Autonomy | Over 80% |
| Plan-window share per accepted change, by provider and task class | Whether cheap-first saves capacity; abandoned attempts count, a change is accepted only once its watch closed clear, and it is also read per parent issue so tiny PRs do not flatter it | Falling release over release |
| Senior quota on repair versus review | Whether junior models save net capacity or only move work to seniors | Repair below review |
| Self-generated issues closed versus opened, per repository over a rolling 4 weeks; closed means fixed or merged plus grooming closes, and a close reopened within 4 weeks does not count; reopen rate tracked alongside | Whether backlog grooming keeps generated work worth doing | At least 1 is healthy; a health signal only, never a gate |
| Per repository over a rolling 4 weeks: median wait of ready tasks with no declared-file overlap, share of ready tasks overlapping, and integration failures plus forced re-reviews per merge | Whether more lanes pay for themselves | Inputs to the lane rule (part 03) |

## Releases

Every release goes **spec → build → QA → release**:

- **Spec:** each release names the spec slice it implements; spec changes are proposed as pull requests to this repository and reviewed by the owner.
- **Build:** test-driven, with the evidence attached; infrastructure code goes through a junior harness and a senior merge gate.
- **QA:** automated (acceptance fixtures, replay of recorded ledgers, shadow runs on guia-la) and a short human checklist.
- **Release:** a release note a person who did not follow development can test from.

### Release note format

One entry per change; plain words; jargon explained on first use.

```markdown
## v0.3.0: Build loop runs one lane on guia-la (2027-01-15)

**In one sentence:** the factory can now fix a reproduced bug in guia-la and open a verified pull request on its fork, which you merge.

### What changed
1. **Build loop (one lane).** Picks the cheapest qualified model when tests are strong, climbs to a stronger one after two real failures.
   - Why: saves frontier quota for urgent work.
   - Spec: part 07, rules B1–B7. Fixtures: BU1–BU11.

### How to test (about 10 minutes)
1. Open a guia-la issue with the label `bug` and steps to reproduce.
   Expect: within 5 minutes the Kanban shows it in Build, lane A.
2. Wait for the PR on `factory-fork/guia-la`.
   Expect: a failing-then-passing test in the PR, the rule ids in its description, no changes outside the declared files.
3. Kill the lane's sandbox mid-build.
   Expect: Maestro resumes from the last checkpoint within 30 minutes; no work lost.

### What you might notice
- A new "Stuck (Maestro)" column on the Kanban.

### Risk and rollback
- Risk: a model may produce a large diff; the scope judge vetoes it.
- Rollback: `factory release rollback v0.2.1` restores the previous version; the ledger is untouched.

### Known limits
- Only one lane; review is still manual.
```
