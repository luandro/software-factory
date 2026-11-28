# Software Factory — General Specification

- **Status:** Decomposed into module specifications; pending owner review
- **Date:** 2026-11-27
- **Scope:** Single Linux host; Rust-first control plane; GitHub issue intake; local/public UI; incremental replacement of `transistir/skills`
- **Executable module:** `~/Dev/AI/harness-manager` (planned; not implemented)
- **Index/contract hub:** `~/Dev/AI/software-factory`
- **Shared state:** `~/.software-factory`

## Purpose

Build a software factory that discovers and validates coding harnesses, observes model routes and subscription capacity, classifies models into factory roles, plans authorized issues as parallel lanes, executes qualified adapters safely, and carries exact verified results through merge and deployment policy.

The detailed contracts live in the linked HTML specifications. Those module specs are normative; this file is the architecture summary, global invariant set, and reading map. Conflicts fail documentation/contract CI rather than being resolved by silently preferring one file.

## Resolved decisions

1. Rust owns performance, isolation, concurrency, process control, and long-running state.
2. Discovery proposes candidates; explicit setup review enables harnesses, accounts, routes, and repositories.
3. SQLite is the sole mutable authority. JSON snapshots and UI events are projections.
4. Capability-first routing precedes efficiency, pins, and cost.
5. GitHub admission requires allowlisted repositories and exact-revision authorization by a trusted identity.
6. Planner models propose DAGs; deterministic code validates claims, leases, concurrency, and integration.
7. Free-models-junior remains sole writer of its catalogue, probe state, credentials file, manifest, and timers.
8. CodexBar remains credential/provider-fetch authority; the manager reads allowlisted inventory and usage only.
9. Every untrusted worker and verifier runs in an enforceable sandbox with broker-only egress and scoped credentials.
10. No routine per-run human approval. Setup, EGM, and high-complexity/low-confidence checkpoints remain explicit.
11. Human-only merge is the MVP policy. Later automatic merge/deploy requires exact candidate/result/artifact preconditions at the destination and authoritative reconciliation.
12. The dashboard is loopback by default; public exposure requires TLS plus strong authentication or Tailscale.
13. Migration is capability-by-capability with exactly one active writer/dispatcher and tested rollback.

## Topology

```text
GitHub issues
  -> exact-revision admission and EGM
  -> planner-proposed lane DAG
  -> deterministic claims, leases, quota, and route selection
  -> qualified adapter inside worker sandbox
  -> trusted verifier sandbox and independent exact-candidate review
  -> single integration lane
  -> destination-bound merge/deploy effects
  -> sanitized dashboard, CLI, and audit projections

SQLite authority anchors every transition, intent, reservation, event, and recovery path.
```

## Global invariants

1. Every dispatch and privileged effect has current authorization for the exact issue revision, repository, operation, and policy generation.
2. Every worker launch has a committed attempt, fence, owner epoch, one-time permit, immutable input-manifest digest, and complete reservations.
3. Parallel attempts hold compatible path and semantic-domain claims; accepted outputs belong to the current graph and integrated candidate.
4. Reservations and debits consume headroom exactly once; exact-ledger unproven inclusion blocks dispatch, upper-bound windows count unsettled debits pessimistically, and cumulative observations never reduce a high-water mark.
5. Every assignment passes hard gates and is reproducible from immutable, versioned inputs.
6. Workers and verifiers remain inside assigned filesystem, process, credential, data-classification, and inspected egress boundaries.
7. Acceptance and release evidence applies to the exact candidate and merge/deploy result that will land.
8. Ambiguous external effects remain unresolved until authoritative destination reconciliation establishes the outcome.
9. Every visible UI state maps to a committed sequence and accurately represents freshness, lag, and uncertainty.
10. Each migrated responsibility has exactly one active writer/dispatcher and a tested rollback path.

## Module specifications

| Module | Specification | Owns |
|---|---|---|
| 00 · Architecture | [00-architecture.html](specs/00-architecture.html) | Topology, trust zones, ownership, invariants, simplicity budget |
| 01 · Contracts and state | [01-contracts-state.html](specs/01-contracts-state.html) | IDs, schemas, SQLite, reducer, outbox, recovery, replay, migrations |
| 02 · Registry and discovery | [02-registry-discovery.html](specs/02-registry-discovery.html) | Candidates, capability matrices, setup review, configuration generations |
| 03 · Observations | [03-observations.html](specs/03-observations.html) | Source normalization, freshness, provenance, conflicts, telemetry |
| 04 · Quota and budget | [04-quota.html](specs/04-quota.html) | Windows, reservations, debits, headroom, host/review capacity |
| 05 · Intake and EGM | [05-intake-egm.html](specs/05-intake-egm.html) | GitHub authorization, WorkSpec, triage, EGM, human decisions |
| 06 · Planning and scheduling | [06-planning-scheduling.html](specs/06-planning-scheduling.html) | DAGs, conflict domains, leases, retries, integration, worktrees |
| 07 · Roles and routing | [07-roles-routing.html](specs/07-roles-routing.html) | Role rights, capability bands, pure evaluator, pins, fallback, canaries |
| 08 · Harness adapters | [08-adapters.html](specs/08-adapters.html) | Generic headless contract, outcomes, conformance, served-model evidence |
| 09 · Sandbox and egress | [09-sandbox-egress.html](specs/09-sandbox-egress.html) | Linux isolation, cgroups, broker, data guard, credentials |
| 10 · Execution and evidence | [10-execution-evidence.html](specs/10-execution-evidence.html) | Manifests, verification strategy, gates/proofs, independent review |
| 11 · Merge and deploy effects | [11-effects.html](specs/11-effects.html) | Intents, destination preconditions, idempotency, reconciliation, rollback |
| 12 · Interface and operations | [12-interface-operations.html](specs/12-interface-operations.html) | Dashboard, CLI, replay, health, attention, public access |
| 13 · Migration and assurance | [13-migration-assurance.html](specs/13-migration-assurance.html) | Ownership transfer, shadow comparison, compatibility, delivery gates |

Each HTML specification includes its own SVG diagram, scope, ownership, inputs/outputs, invariants, workflows, failure/recovery behavior, security/economy notes, acceptance tests, source lessons, and open questions.

## Reading paths

### Owner review

1. [Architecture](specs/00-architecture.html)
2. [Intake and EGM](specs/05-intake-egm.html)
3. [Planning and scheduling](specs/06-planning-scheduling.html)
4. [Roles and routing](specs/07-roles-routing.html)
5. [Execution and evidence](specs/10-execution-evidence.html)
6. [Merge and deploy effects](specs/11-effects.html)
7. [Migration and assurance](specs/13-migration-assurance.html)

### Implementation foundations

1. [Contracts and state](specs/01-contracts-state.html)
2. [Registry and discovery](specs/02-registry-discovery.html)
3. [Observations](specs/03-observations.html)
4. [Quota and budget](specs/04-quota.html)
5. [Harness adapters](specs/08-adapters.html)
6. [Sandbox and egress](specs/09-sandbox-egress.html)
7. [Interface and operations](specs/12-interface-operations.html)

## Research basis

The module specs incorporate lessons from the requested repositories, videos, and additional primary research. Detailed notes are outside this repository under:

`~/Dev/AI/research_notes/Software factory architecture sources/`

The cross-source report is at:

`~/Dev/AI/reports/Software factory architecture sources.md`

Requested sources reviewed:

- [staltz/fabrica](https://github.com/staltz/fabrica)
- [deepseek-ai/dsh-superagent-prototype](https://github.com/deepseek-ai/dsh-superagent-prototype)
- [openai/symphony](https://github.com/openai/symphony)
- [addyosmani/factory](https://github.com/addyosmani/factory)
- [Agent-Field/CodeAF](https://github.com/Agent-Field/CodeAF)
- [Cognition software-factory talk](https://youtu.be/U92J5mCDLMc)
- [Warp software-factory talk](https://youtu.be/nKjPBAw_N_0)
- [“12 Rules” software-factory talk](https://youtu.be/-NFMsM2y0Vk)
- [Elephant–Goldfish walkthrough](https://youtu.be/xxf6D9jynFw)

Additional primary research includes the Elephant–Goldfish Model, Temporal/XState/Step Functions concepts, Git worktrees, AWS retry guidance, Bubblewrap/gVisor/Firecracker/systemd, TLS/OAuth, SLSA/in-toto, GitHub protected branches, RouterBench/RouteLLM/HELM, and provider quota/cache/accounting docs.

## Non-goals

- Distributed or multi-host scheduling.
- Arbitrary shell execution as a first-class adapter.
- Scraping credentials from CodexBar or harness configuration.
- Automatically enabling every discovered executable.
- Treating model names, aliases, benchmark scores, or catalogue entries as proof of identity or fitness.
- Replacing GitHub, CodexBar, or free-models-junior in the first implementation.
- Training or hosting models.
- A general-purpose web application platform.
