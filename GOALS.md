# Goals

The one page that decides what the factory is for. When a design choice is unclear, the
higher goal wins. If a feature serves none of these, it does not ship.

## 1. Safe

Never sacrifice quality. Speed is the release valve, not quality.

- **Escalate or wait, never downgrade.** If the right model is busy, work waits: the queue
  grows, the floor does not drop. Non-stop, not fast.
- **Small PRs, always.** Every change is the smallest reviewable, independently testable
  bit. Small easy work flows cheap and light; large complex work takes the heavy flow (S/M/L
  sizes, each with its own path, checks and review depth). Small PRs are what make autonomy
  and quality affordable at once.
- **A quality floor, defined once.** "Good enough" = passes the repo's checks on the exact
  candidate **and** the reviewers the rules require accept the diff. Free and cheap routes
  must meet the floor; they never lower it.
- **Worker success is not acceptance.** The control plane runs the repo's checks on base and
  candidate; the reviewer gets criteria + diff + check output, not the implementer's summary.
- **Evidence binds to the exact commit.** Verdicts and results carry the head SHA. A new head
  means re-verify and re-review; a prior approval cannot carry a different commit.
- **Review rules decide who reviews.** An independent reviewer always, a specialist for
  protected areas, the owner for UI QA; the ladder open-code-review → sol → opus → fable →
  astra (Astra 6.3, the top-tier senior) → OhMyBug is the ordered pool they draw from. clef answers questions at intake; it is
  not a reviewer.
- **Workers never touch the host.** A worker gets one fresh sandbox per attempt: its own
  checkout, a throwaway HOME, time and memory caps, no direct network (egress only through
  the broker), no `~/.ssh`, no cloud or subscription credentials.
- **Rules decide, models observe.** Every decision names the rule row that made it and can be
  replayed from the ledger. Models, clef included, gather facts and scores; they never pick
  the route or the risk.
- **Safety staged with releases.** Each safety piece arrives with the step it protects, and
  every external effect is rechecked right before it happens from the first one.
- **Fail visibly.** Blocked and unknown are explicit states with an owner and next action. A
  timed-out external effect stays unresolved until checked against the destination.

## 2. Autonomous

Humans decide intent and risky approvals; the factory runs the loop without a human in each
turn.

- **One loop for every source.** Issues arrive from people, Sentry, maintenance cycles and
  security alerts. clairic and clef gather facts; written rules decide type, priority and
  size.
- **Human gates are few and named.** Feature ideas and specs, UI QA, protected or
  manual-type merges, regressions, and whatever Maestro cannot recover.
- **Autopilot earned per type.** Maintenance and reproduced bugs merge
  themselves only after 4 weeks in shadow, at least 10 qualifying decisions, no unsafe call
  (would have merged what the owner rejected) and the owner's grant, per repository and type,
  through the merge queue, re-tested on the newest main. Once their ceiling is raised, only dependency patches may pool up
  to half their decisions from the owner's other repositories. An attributed regression
  returns that type to shadow at once; reactivation needs 2 fresh weeks, 10 new clean
  decisions and a fresh grant. Features, dependency patches (for now), vulnerabilities, incidents, protected areas, diffs over 150
  lines and the factory's own safety code always need the owner. A 24-hour watch reverts
  regressions.
- **Approve what goes live, not every merge.** Where a merge publishes nothing, the owner can
  turn on a release gate: 10 correct calls in a row earn autopilot, features included, and the
  owner approves each batch from one card with proof, pictures and a staging link.
- **Bounded loops.** Up to 3 repairs with the same criteria, at most 2 CI rounds, then
  Maestro: retry, reroute, diagnose, change approach, re-plan, call the owner, always resuming
  from the last checkpoint. Each issue has one budget, set by the owner at spec approval or
  by policy default, that covers every attempt and is never refilled; when it runs out, the
  issue parks and asks (evidence-based P1 gets one grace extension; P0 and security continue).
- **Evidence before trust.** No model plays a role until it passes a smoke test, and the
  independent verifier judges everything it builds. A role gets its own eval suite once a
  model or prompt change causes a regression the verifier missed (owner, 2026-12-22).
- **Only act when a good-enough model is available.** A task starts only when a model that
  clears its floor is free. Small tasks let cheap models start on simple parts while better
  models recover.

## 3. Economical

Least plan quota per accepted change.

- **Plans, not money.** Spend limits are subscription plan quotas. 30% of every plan window
  is reserved for urgent, evidence-based work; spare quota near the window's end may run
  eligible maintenance, security scans and shadow evaluation, or go unused. Keeping capacity
  busy never justifies making up work or weakening admission; a weekly grooming cron keeps
  self-generated work worth doing.
- **Cheapest qualified first.** Free and cheap models first (clef, clairic, free routes);
  frontier spent sparingly, but seniors gate, guide and decide where the rules require them.
- **Cost per accepted change is the metric.** A change counts as accepted only after its
  watch closed clear. Count failed attempts, repair and review, not
  coverage, benchmark rank, or a model's assertion.
- **Reuse the modules we already run.** Consume `free-models`, model-state, `clef`,
  `clairic`, `codexbar`, `ocr`, and the senior/junior skills as adapters. Rebuild nothing.

## 4. Respectful of human time

- **Few, batched, self-contained messages.** Each with a recommendation, through the channel
  each person chose; never bare jargon; never the same question twice.
- **Easy to understand.** One person holds the whole loop in their head. The loop is the
  product; the machinery underneath stays boring.
- **As simple as possible.** Fewest moving parts that still work: one lead at a time, one
  writer, one authority. Other machines only add hands and copies; the same program runs on
  all of them. An external dead-man switch notices when the whole factory is down. Cut anything that no observed failure has justified.
- **The human's queue is a first-class screen.** PRs waiting, comments flowing back, blocked
  questions, parked work: one place, with backpressure. One senior pre-check per waiting
  question; at 5 unresolved owner decisions new owner-bound work is deferred until fewer wait.

## 5. General

- **Any repository.** A repository joins with a profile and a policy entry and no code
  changes; everything specific to it is declared once.
- **Swappable parts.** Models, coding harnesses, chat channels, sandbox backends and Git
  hosting sit behind small adapters.
- **Any host.** Any Linux host that passes the isolation probe; lanes start at one per
  repository and grow only when measured waiting justifies it; plan quota, node capacity and
  file claims still limit them. A machine joins or leaves with one command.
- **Configurable data rules.** Which provider may see which work is set per provider and per
  repository data class.

## Non-goals

- Autonomous deploy.
- Public multi-user UI, auth modes (loopback or Tailscale only).
- Exact quota settlement against shared provider counters.
- Generic outbox and replay until a failure justifies them (permits and fences arrive with the steps they protect).
- SLSA/in-toto attestations as a merge precondition.
- Rebuilding free-route discovery, role eligibility, extraction, or typed decisions.
