# 11 Ledger

The ledger is the factory's only source of truth: an append-only record of every event, decision, grant, effect and cost, from which every other view is rebuilt.

## Responsibility

- **Owns:** storage and ordering of events, current-state snapshots derived from them, idempotency, fences, and writing external views (labels, board, lane plan file).
- **Does not own:** any decision. It records them.

## Storage

SQLite in WAL mode with a single writer process (the control plane), on the factory host, backed up nightly to Cloudflare R2. Workers never write to it; they return observations that the control plane records.

## Core records

| Record | Holds |
| --- | --- |
| Event | id, time, issue, task, kind, payload, actor (rule, model, person), policy version, cost |
| Work item and issue | Source, content revision, type, priority, evidence-based flag, state |
| Obligation | Required check, who added it and why, status; never deleted, only satisfied or reassessed |
| Decision | Rule id, inputs snapshot hash, chosen action, reason |
| Attempt | Task, rung, model and harness versions, checkpoint, result, tokens and plan-window share used |
| Grant | Kind, exact bindings (spec hash, commit), actor, expiry, durable or single-use, consumed-by |
| Effect intent | External action (push, comment, merge) persisted before it runs, with its outcome: done, failed or unknown |
| Claim and lane | Declared files held by a running task; lane state |
| Human decision | Question, answer, who, when; reused instead of asking again |

## Behaviour

1. **Append only.** Corrections are new events that supersede old ones.
2. **Intent before effect.** Every external action is written as an intent first; after a crash, intents without outcomes are reconciled from the destination (GitHub, Sentry) before anything is retried.
3. **Fences.** Each running task has an owner fence; a stale owner's writes are refused.
4. **Views.** After each change the ledger exports read-only state files (issues, lanes, stats, events) that the Kanban and the factory map read ([part 19](19-visualizations.md)), and rewrites GitHub labels and the lane plan file. Human label changes are read back as input events.
5. **Snapshots.** `next_action` reads a consistent snapshot; decisions record the snapshot hash so they can be replayed.
6. **Data minimization.** Model transcripts are stored by reference with retention limits; secrets never enter the ledger.

## Effect log, not a generic outbox

What exists from the first external effect (M0), and what waits:

| From M0 | Waits until a real failure shows the need |
| --- | --- |
| Effect intent written in the same transaction as the decision, before the call | A generic outbox that queues effects and resends them automatically |
| Permit recheck immediately before every external call ([part 17](17-execution-environment.md)) | Replay cursors and resumable event streams for effects |
| Outcome recorded as done, failed or unknown; unknown blocks duplicates | Coalescing or batching of effects |
| Reconciliation of unknown outcomes against the destination before any retry | |

A held or unknown intent is never resent on restart; it is rechecked or reconciled first.

## Outputs

Views and query APIs for the digest, dashboards, evaluation scripts and the animated journeys.

## Who does the work

The control plane only.

## People

Never asked. People read it through the digest and dashboards.

## Never

- Accept writes from workers or models directly.
- Rewrite or delete history (except retention expiry, itself recorded).
- Treat an external view as state.

## Failure and recovery

Crash: restart from the database; reconcile open intents; resume tasks from checkpoints. Corruption: restore from backup and replay GitHub and Sentry reconciliation. Disk full: stop dispatching, page the person.

## Dials

Retention per record kind; backup frequency; which views are written.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| LG1 | Crash after push intent, before outcome | Outcome reconciled from GitHub; no second push |
| LG2 | A person changes a priority label | Recorded as an input event; state files re-exported |
| LG3 | Stale worker writes after its fence changed | Refused |
| LG4 | Replay a decision from its snapshot hash | Same action and rule id |
| LG5 | Model output contains a token-like string | Never stored in the ledger |

## Decisions

- Retention: events and decisions forever; model transcripts 90 days.
- One SQLite ledger for the whole factory, on the factory host, with a nightly backup to Cloudflare R2.
