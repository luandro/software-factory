# Software Factory — General Specification

- **Status:** v1 architecture; module files retained as detailed / deferred reference. **v2 work (owner decisions of 7–10 Dec 2026) is in [v2/](v2/README.md); see [v2/RECONCILE.md](v2/RECONCILE.md) for the differences to settle.**
- **Date:** 2026-11-30
- **Scope:** Single Linux host; Rust-first control plane; GitHub issue intake; local UI; incremental replacement of `transistir/skills`
- **Executable module:** `~/Dev/AI/harness-manager` (planned; not implemented)
- **Index/contract hub:** `~/Dev/AI/software-factory`
- **Shared state:** `~/.software-factory`
- **Goals:** [GOALS.md](GOALS.md) · **Glossary:** [GLOSSARY.md](GLOSSARY.md) · **Diagram (high level):** [specs/diagrams/00-architecture-v2.svg](specs/diagrams/00-architecture-v2.svg) · **Map (detailed, generated):** [specs/diagrams/00-architecture-map.svg](specs/diagrams/00-architecture-map.svg) — source of truth: [architecture/model.json](architecture/model.json)

## Purpose

Build an autonomous software factory that turns authorized issues into small, verified pull
requests and merges them without a human in each turn. It discovers and validates coding
harnesses, observes model routes and subscription capacity, labels and sizes issues with cheap
models, plans one small change at a time, builds it in a sandbox on the cheapest qualified
model, verifies it with the repository's own checks, reviews it with escalating senior models,
and reconciles the merge. Humans create features and write specs; the factory runs the loop.

## Goals (the tie-breakers)

1. **As simple as possible.** One host, one writer, one authority.
2. **Easy for humans to understand.** One person holds the whole loop.
3. **As economic as possible.** Free and cheap models first; seniors spent sparingly but they gate.
4. **As autonomous as possible.** Issues come from people, Sentry, and maintenance; cheap models label.
5. **Never sacrifice quality.** Speed is the release valve. Escalate or wait — never downgrade.
6. **Small pull requests, always.** The smallest reviewable bit; small work flows light.

Full list and extracted goals in [GOALS.md](GOALS.md).

## The loop (v1)

<!-- BEGIN GENERATED:loop -->
```text
people / Sentry / maintenance crons
  -> 1 Intake: clairic extracts fields; clef decides size, tier, risk
  -> 2 Spec creator: drafts the spec using EGM (human gate for proposed specs)
  -> 3 Router: cheapest qualified model; escalate only if needed
  -> 4 Sandbox build: isolated worker; no host credentials
  -> 5 Verifier: repository checks on the exact candidate (base + candidate)
  -> 6 Independent review: escalation ladder, by risk
  -> 7 Auto-merge: reviewers pass, no drift, base unchanged
  -> 8 Effects: reconcile the GitHub merge
  -> 9 Reflection: propose context/doc updates; cleanup
  -> 10 Observe: cost + quality scorecard feeds the eval map
  -> dashboard: waiting, owner, next action, cost per accepted change

SQLite authority anchors every transition, intent, reservation, event, and recovery path.
```
<!-- END GENERATED:loop -->

## Tiered flows

Size is decided once at intake; small work never pays the large-task tax.

| Size | Spec creator (EGM) | Build | Review | Merge |
|---|---|---|---|---|
| **Small** | direct spec | cheapest free route | open-code-review | auto |
| **Medium** | spec + dependencies | cheapest qualified | one rung above the risk floor | auto |
| **Large** | senior splits scope | stronger qualified model | full ladder as needed | auto, human only if extreme |

## Intake cascade

- **clairic** (extraction model) pulls typed fields — severity, component, error class, affected files, confidence — out of an issue, Sentry event, or maintenance log.
- **clef** (decision model) answers typed questions — size, tier, risk — with a probability per option. It is **not** a reviewer.
- Intake owns authorization of the exact issue revision, including machine-proposed issues. A cheap label never lowers the quality floor; a low-confidence label escalates.

## Routing and the eval map

- The router picks the **cheapest model that clears the role's evaluation and risk bar**, and escalates to a stronger model **only** when the cheaper one cannot establish acceptance.
- If no qualified model is free, the work **waits** and the dashboard shows why. It never silently downgrades.
- **Every stage has an eval.** A model may play a role only after its eval proves it clears the floor on real past issues. The eval map is the gate that makes autonomy and quality compatible.

## Review ladder

<!-- BEGIN GENERATED:ladder -->
`open-code-review` (automated first pass) `sol` → `opus` → `fable` → `astra` → `OhMyBug`. Review starts at the rung the risk requires and advances when a reviewer cannot establish acceptance. A change that drifts from spec resets checks and review on the new commit.
<!-- END GENERATED:ladder -->

## Merge policy

Auto-merge is the default: a change merges itself once every required reviewer passes with no drift from spec and the base is unchanged. The human merge gate is rare — only for unresolved ambiguity, extreme risk, or a base-moving change. The owner always audits what landed via the dashboard.

## Reuse (do not rebuild)

The factory consumes the modules that already run as adapters: `free-models` and `model-state` (route discovery and eligibility), `clef` and `clairic` (decisions and extraction), `codexbar` (usage), `open-code-review` and `OhMyBug` (review), and the senior/junior skills (reviewer invocation). It rebuilds none of them.

## Global invariants

1. Every dispatch and privileged effect has current authorization for the exact issue revision, repository, operation, and policy generation.
2. Every worker launch has a durable attempt record written before launch; on restart the old process tree is drained or quarantined before a replacement.
3. Workers and verifiers remain inside their assigned filesystem, process, credential, and inspected-egress boundaries; workers never hold host credentials and never merge, push, or deploy.
4. Worker success is not acceptance: the control plane runs the repository's checks on base and candidate, and the reviewer receives criteria, diff, and check output — not the implementer's summary.
5. Acceptance and release evidence bind to the exact candidate commit; any change to the candidate resets checks and review.
6. A task starts only when a model that clears its eval and risk floor is available; otherwise it waits. No stage silently downgrades to hide a failure.
7. Ambiguous external effects remain unresolved until authoritative destination reconciliation establishes the outcome.
8. Every visible dashboard state maps to committed state and represents freshness, lag, and uncertainty accurately; cost per accepted change includes failed attempts, repair, and review.
9. Each migrated responsibility has exactly one active writer and a tested rollback path.

## Module specifications (detailed / deferred reference)

The HTML modules below are the full contracts. v1 implements the spine above; the heavier
mechanisms in these modules (parallel lanes, capability bands, exact quota settlement, outbox
and replay, the full launch protocol, public access) are deferred until an observed failure
justifies them.

| Module | Specification | Owns |
|---|---|---|
| 00 · Architecture | [00-architecture.html](specs/00-architecture.html) | Topology, trust zones, ownership, invariants, simplicity budget |
| 01 · Contracts and state | [01-contracts-state.html](specs/01-contracts-state.html) | IDs, schemas, SQLite, recovery, migrations |
| 02 · Registry and discovery | [02-registry-discovery.html](specs/02-registry-discovery.html) | Candidates, capability, setup review |
| 03 · Observations | [03-observations.html](specs/03-observations.html) | Source normalization, freshness, provenance |
| 04 · Quota and budget | [04-quota.html](specs/04-quota.html) | Windows, reservations, headroom |
| 05 · Intake and EGM | [05-intake-egm.html](specs/05-intake-egm.html) | Authorization, triage, specification |
| 06 · Planning and scheduling | [06-planning-scheduling.html](specs/06-planning-scheduling.html) | Plans, claims, leases, retries |
| 07 · Roles and routing | [07-roles-routing.html](specs/07-roles-routing.html) | Role rights, cheapest-qualified routing, pins |
| 08 · Harness adapters | [08-adapters.html](specs/08-adapters.html) | Typed invocation, outcomes, attestation |
| 09 · Sandbox and egress | [09-sandbox-egress.html](specs/09-sandbox-egress.html) | Linux isolation, broker, credentials |
| 10 · Execution and evidence | [10-execution-evidence.html](specs/10-execution-evidence.html) | Manifests, checks, independent review |
| 11 · Merge and deploy effects | [11-effects.html](specs/11-effects.html) | Intents, preconditions, reconciliation |
| 12 · Interface and operations | [12-interface-operations.html](specs/12-interface-operations.html) | Dashboard, CLI, health, attention |
| 13 · Migration and assurance | [13-migration-assurance.html](specs/13-migration-assurance.html) | Ownership transfer, shadow, rollback |

## Reading paths

### Owner review

1. [Goals](GOALS.md) · [Glossary](GLOSSARY.md) · [Diagram](specs/diagrams/00-architecture-v2.svg)
2. [Architecture](specs/00-architecture.html)
3. [Intake and EGM](specs/05-intake-egm.html)
4. [Roles and routing](specs/07-roles-routing.html)
5. [Execution and evidence](specs/10-execution-evidence.html)
6. [Merge and deploy effects](specs/11-effects.html)

### Implementation foundations

1. [Contracts and state](specs/01-contracts-state.html)
2. [Registry and discovery](specs/02-registry-discovery.html)
3. [Observations](specs/03-observations.html)
4. [Quota and budget](specs/04-quota.html)
5. [Harness adapters](specs/08-adapters.html)
6. [Sandbox and egress](specs/09-sandbox-egress.html)
7. [Interface and operations](specs/12-interface-operations.html)

## Non-goals (v1)

- Parallel lanes inside one repository (parallel across issues is enough).
- Auto-merge for high-risk or base-moving changes; autonomous deploy.
- Public multi-user UI; authentication modes (loopback or Tailscale only).
- Capability bands, learned routing, canary datasets.
- Exact quota settlement against shared provider counters.
- Generic outbox, replay cursors, epoch/fence/permit protocol.
- SLSA/in-toto attestations as a merge precondition.
- Rebuilding free-route discovery, role eligibility, extraction, or typed decisions.

## Research basis

Incorporates lessons from [staltz/fabrica](https://github.com/staltz/fabrica),
[deepseek-ai/dsh-superagent-prototype](https://github.com/deepseek-ai/dsh-superagent-prototype),
[openai/symphony](https://github.com/openai/symphony),
[Agent-Field/CodeAF](https://github.com/Agent-Field/CodeAF),
[alibaba/open-code-review](https://github.com/alibaba/open-code-review),
[OhMyBug](https://ohmybug.ai), and Cloudflare's System-One models
[clef](https://developers.cloudflare.com/workers-ai/models/clef/) and
[clairic](https://developers.cloudflare.com/workers-ai/models/clairic/). Full notes under
`~/Dev/AI/research_notes/Software factory architecture sources/`.