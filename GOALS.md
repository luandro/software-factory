# Goals

The one page that decides what the factory is for. When a design choice is unclear, the
higher goal wins. If a feature serves none of these, it does not ship.

## Main goals

1. **As simple as possible.** Fewest moving parts that still work. One host, one writer,
   one authority. Cut anything that no observed failure has justified.
2. **Easy for humans to understand.** One person can hold the whole loop in their head and
   explain it. The loop is the product; the machinery underneath stays boring.
3. **As economic as possible.** Spend the least tokens and money per accepted change.
   Use free providers first. Spend frontier/senior models sparingly — but seniors must
   gate, guide, and decide.

## Other goals (extracted)

4. **Prove one path before building a platform.** One authorized issue → one reviewable PR,
   economically, end to end. Every added capability earns its place with observed cost or
   failure data — not with a cited prior system.
5. **The human is the merge gate.** A worker never merges, pushes, or deploys. The loop ends
   at a PR that waits for the owner. Deploy stays in existing human-controlled CI.
6. **Workers never touch the host.** A tool-using worker sees only its worktree, a throwaway
   HOME, time and memory caps — no `~/.ssh`, no cloud or subscription credentials.
7. **Worker success is not acceptance.** The control plane runs the repo's checks on base and
   candidate; the reviewer gets criteria + diff + check output, not the implementer's summary.
8. **Evidence binds to the exact commit.** Verdicts and test results carry the head SHA. A new
   head means re-verify and re-review. A prior approval cannot carry a different commit.
9. **Bounded loops.** One repair pass with the same criteria, then escalate or park for the
   human. No unbounded retry.
10. **The human's queue is a first-class screen.** PRs waiting, review comments flowing back,
    blocked questions — one place, with backpressure (stop starting new work while PRs wait).
11. **Cost per accepted change is the metric.** Count failed attempts, repair, and review — not
    coverage, benchmark rank, or a model's assertion.
12. **Fail visibly.** Blocked and unknown are explicit states with an owner and next action. A
    timed-out external effect stays unresolved until checked against the destination.

## Non-goals (v1)

- Parallel lanes inside one repo (parallel across issues is enough).
- Auto-merge, autonomous deploy, effect reconciliation.
- Public multi-user UI, auth modes (loopback or Tailscale only).
- Capability bands, learned routing, canary datasets.
- Exact quota settlement against shared provider counters.
- Generic outbox, replay cursors, epoch/fence/permit protocol.
- SLSA/in-toto attestations as a merge precondition.