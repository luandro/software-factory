# Goals

The one page that decides what the factory is for. When a design choice is unclear, the
higher goal wins. If a feature serves none of these, it does not ship.

## Main goals

1. **As simple as possible.** Fewest moving parts that still work. One host, one writer,
   one authority. Cut anything that no observed failure has justified.
2. **Easy for humans to understand.** One person holds the whole loop in their head. The
   loop is the product; the machinery underneath stays boring.
3. **As economic as possible.** Least tokens and money per accepted change. Free and cheap
   models first (clef / clairic / free routes); frontier spent sparingly — but seniors must
   gate, guide, decide.
4. **As autonomous as possible.** Humans decide intent and risky approvals; the factory runs
   the loop without a human in each turn. Issues arrive from people, Sentry, maintenance
   cycles and security alerts. clairic and clef gather facts; written rules decide type and
   priority. Human gates: feature ideas and specs, UI QA, protected or manual-type merges,
   regressions, and whatever Maestro cannot recover.
5. **Never sacrifice quality.** Speed is the release valve, not quality. Guardrails,
   automated QA, and every check run; escalate to stronger models/services by
   confidence/complexity. If the right model is busy, work waits — the queue grows, the
   floor does not drop. Non-stop, not fast.
6. **Small PRs, always (core).** Break every change into the smallest reviewable bits. Small
   easy work flows cheap and light; large complex work takes the heavy flow. Small PRs are
   what make autonomy and quality affordable at once.

## Other goals (extracted)

7. **Tiered flows, not one complex system.** S/M/L sized at intake; small easy tasks never
   pay the large-task tax. Each size has its own path, checks, and review depth.
8. **Escalation ladder for review.** Review rules decide who must review (an independent
   reviewer always, a specialist for protected areas, the owner for UI QA); the ladder
   open-code-review → sol → opus → fable → astra → OhMyBug is the ordered pool they draw from.
   clef answers questions at intake; it is not a reviewer. Never downgrade to hide a failure.
9. **Evals for every part.** Every stage has an eval that maps which model can do it safely.
   No model plays a role until its eval proves it clears the quality floor.
10. **Only act when a good-enough model is available.** A task starts only when a model that
    clears its floor is free. Small tasks let cheap models start on simple parts while better
    models recover.
11. **Reuse the modules we already run.** Consume `free-models`, model-state, `clef`,
    `clairic`, `codexbar`, `ocr`, and the senior/junior skills as adapters. Rebuild nothing.
12. **A quality floor, defined once.** "Good enough" = passes the repo's checks on the exact
    candidate **and** a reviewer at the right rung accepts the diff. Free/cheap routes must
    meet the floor; they never lower it.
13. **Autopilot earned per type.** Maintenance, reproduced bugs and dependency patches merge
    themselves after 4 weeks in shadow per repository, through the merge queue, re-tested on
    the newest main. Features, vulnerabilities, incidents and protected areas need the owner.
    The owner always audits what landed, and a 24-hour watch reverts regressions.
14. **Workers never touch the host.** A worker sees only its worktree, a throwaway HOME, time
    and memory caps — no `~/.ssh`, no cloud or subscription credentials.
15. **Worker success is not acceptance.** The control plane runs the repo's checks on base and
    candidate; the reviewer gets criteria + diff + check output, not the implementer's summary.
16. **Evidence binds to the exact commit.** Verdicts and results carry the head SHA. A new head
    means re-verify and re-review; a prior approval cannot carry a different commit.
17. **Bounded loops.** Up to 3 repairs with the same criteria, at most 2 CI rounds, then Maestro:
    retry, reroute, diagnose, change approach, re-plan, call the owner, always resuming from
    the last checkpoint. Work waits for the right model; it does not settle for a worse one.
18. **The human's queue is a first-class screen.** PRs waiting, comments flowing back, blocked
    questions, parked work — one place, with backpressure.
19. **Cost per accepted change is the metric.** Count failed attempts, repair, review — not
    coverage, benchmark rank, or a model's assertion.
20. **Fail visibly.** Blocked and unknown are explicit states with an owner and next action. A
    timed-out external effect stays unresolved until checked against the destination.

## Non-goals (v3)

- Autonomous deploy.
- Public multi-user UI, auth modes (loopback or Tailscale only).
- Exact quota settlement against shared provider counters.
- Generic outbox and replay until a failure justifies them (permits and fences arrive with the steps they protect).
- SLSA/in-toto attestations as a merge precondition.
- Rebuilding free-route discovery, role eligibility, extraction, or typed decisions.

## Added in v3

21. **Plans, not money.** Use 100% of every plan window: 30% reserved for urgent, evidence-based
    work, the rest soaked by maintenance and shadow evaluation near the window's end.
22. **Rules decide, models observe.** Every decision names the rule row that made it and can be
    replayed from the ledger.
23. **Safety staged with releases.** Each safety piece arrives with the step it protects, so
    development runs in quick, testable release cycles.
24. **Respect human time.** Few, batched, self-contained messages with a recommendation, through
    the channel each person chose; never bare jargon.
