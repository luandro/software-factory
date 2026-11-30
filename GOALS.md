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
4. **As autonomous as possible.** Humans create features and write specs; the factory runs
   the loop without a human in each turn. Issues arrive from people, Sentry, and maintenance
   cycles. Cheap models label and route; the only human gates are feature ideas and specs.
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
8. **Escalation ladder for review.** Start with open-code-review (automated review tool),
   escalate by risk: sol → opus → fable → astra → OhMyBug (specialist review service). clef
   decides at intake; it is not a reviewer. Never downgrade to hide a failure — escalate or wait.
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
13. **Auto-merge by default; human merge only when extreme.** A change merges itself once
    every required reviewer passes with no drift from spec and the base is unchanged. The owner
    is pulled in only for unresolved ambiguity, extreme risk, or a base-moving change, and
    always audits what landed.
14. **Workers never touch the host.** A worker sees only its worktree, a throwaway HOME, time
    and memory caps — no `~/.ssh`, no cloud or subscription credentials.
15. **Worker success is not acceptance.** The control plane runs the repo's checks on base and
    candidate; the reviewer gets criteria + diff + check output, not the implementer's summary.
16. **Evidence binds to the exact commit.** Verdicts and results carry the head SHA. A new head
    means re-verify and re-review; a prior approval cannot carry a different commit.
17. **Bounded loops.** One repair pass with the same criteria, then escalate or park. A parked
    item waits for the right model; it does not settle for a worse one.
18. **The human's queue is a first-class screen.** PRs waiting, comments flowing back, blocked
    questions, parked work — one place, with backpressure.
19. **Cost per accepted change is the metric.** Count failed attempts, repair, review — not
    coverage, benchmark rank, or a model's assertion.
20. **Fail visibly.** Blocked and unknown are explicit states with an owner and next action. A
    timed-out external effect stays unresolved until checked against the destination.

## Non-goals (v1)

- Parallel lanes inside one repo (parallel across issues is enough).
- Auto-merge for high-risk or base-moving changes; autonomous deploy.
- Public multi-user UI, auth modes (loopback or Tailscale only).
- Capability bands, learned routing, canary datasets.
- Exact quota settlement against shared provider counters.
- Generic outbox, replay cursors, epoch/fence/permit protocol.
- SLSA/in-toto attestations as a merge precondition.
- Rebuilding free-route discovery, role eligibility, extraction, or typed decisions.