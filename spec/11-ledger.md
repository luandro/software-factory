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
| WorkSpec | The approved spec and its hashes ([part 05](05-spec-loop.md)) |
| Route decision | Chosen registry entry, every rejected candidate with its reason code, and the hash of the inputs, so the same inputs give the same decision ([part 13](13-model-registry-and-provider-cron.md)) |
| Evidence manifest | What ran on which candidate and with what result ([part 07](07-build-loop-and-checks.md)) |
| Automation authority | Per repository and type: the effective level, `automation.granted` (by the authenticated owner) and `automation.demoted` (the confirmed regression); the qualifying shadow decisions, each for one distinct PR on its exact candidate and recorded before the owner's comparable outcome; and the clean count, which an unsafe call resets ([part 09](09-merge-router-and-queue.md)) |
| Issue budget | The original allowance, each explicit increase and grace extension as separate entries, and reserved and actual use per provider window, cumulative across every attempt |

## Behaviour

1. **Append only.** Corrections are new events that supersede old ones.
2. **Intent before effect.** Every external action is written as an intent first; after a crash, intents without outcomes are reconciled from the destination (GitHub, Sentry) before anything is retried.
3. **Fences.** Each running task has an owner fence; a stale owner's writes are refused.
4. **Views.** After each change the ledger exports read-only state files (issues, lanes, stats, events) that the Kanban and the factory map read ([part 19](19-visualizations.md)), and rewrites GitHub labels and the lane plan file. Human label changes are read back as input events.
5. **Snapshots.** `next_action` reads a consistent snapshot; decisions record the snapshot hash so they can be replayed.
6. **Data minimization.** Model transcripts are stored by reference with retention limits; secrets never enter the ledger.
7. **Reserve before spend.** Before every permit that consumes quota, grace extensions included, the issue's allowance and the plan window's quota are reserved in one transaction, so parallel lanes cannot spend the same allowance twice; actual use is reconciled afterwards. Authorized actions that spend no quota stay allowed when a budget is used up.

## Storage details

- **SQLite settings.** WAL mode, foreign keys on, `synchronous=FULL` for commits that authorize a dispatch or an effect, versioned SQL migrations embedded in the binary. A database with a newer schema than the binary is refused. Migrations support a dry run, a verified backup first and a restore drill; a failed migration leaves the database unchanged.
- **One writer.** The control-plane daemon holds an exclusive lock; command-line actions that change state go through the same path.
- **State directory.** `~/.software-factory` holds `config/`, `state/`, `ledger/`, `runs/` and `logs/`. Directories are 0700 and files 0600. One dedicated control-plane user owns the ledger; at most one separate broker user holds upstream secrets. `factory doctor` fails if any of these paths is readable by the group or the world.
- **Event envelope.** Every event carries `schema_version`, `sequence` (the committed transaction), `ordinal` (its place inside the transaction), `event_id`, `kind`, `occurred_at`, the issue and task it concerns, the actor, the policy version and the payload. Duplicate event ids are ignored; an event with an unknown schema version is refused.
- **Diagnostics.** Errors use stable codes such as `AUTH_REVISION_MISMATCH`, `EGRESS_DATA_CLASS_DENIED` and `EFFECT_OUTCOME_UNKNOWN`. Each carries the code, the entity, the field, a safe detail, whether it can be retried and a reference to its evidence.
- **Unknown is a state.** An unknown outcome never counts as failed, succeeded, unused quota or safe to retry.

## Effect intent

Every external action is one intent record, written before the call:

| Field | Meaning |
| --- | --- |
| `effect_id`, `kind` | Identity and kind: candidate push, PR create or update, comment, label, merge, revert |
| `operation_id`, `attempt`, `retry_of` | The one effect on one target this intent performs, its attempt number, and the failed intent it retries, if any |
| `idempotency_key` | Derived from `operation_id` and `attempt`; carried to the destination so reconciliation can find the effect |
| Bindings | Exact inputs: candidate commit, base commit, spec hash, policy version, and the grant it uses |
| `preconditions` | What must still hold at the destination, for example "main is still at this commit" |
| `state` | held, authorized, sent, done, failed, unknown, reconciled |
| `destination_ref` | The destination's own id for the operation, once known |

Any change to an input or authorization invalidates the intent. An intent whose recheck fails becomes held and is never sent without a fresh recheck. Only the destination's answer moves an intent to done or failed; a timeout, lost reply or crash makes it unknown.

**Retries of an effect.**

- An unknown outcome is reconciled only once the first send can no longer land (its request has ended) by reading the destination's own check for that kind (table below). Found: the intent becomes done. Not found: it becomes reconciled, and a resend returns to authorized through a fresh permit recheck, then sent, with the same `effect_id` and `idempotency_key`.
- A definite failure (the destination answered that it did not apply the request) moves the intent to failed and ends it. Trying again is a new intent, linked to the failed one (`retry_of`), written in one transaction with the next attempt number for the same operation. Its key is derived from the operation id and that attempt number. The operation id names one effect on one target, for example the comment on issue 42 for task T7, never only the kind. These retries count against the issue's Maestro attempts ([part 14](14-maestro.md)).
- GitHub takes no idempotency key, so the key is made checkable at the destination:

| Effect | Check at the destination |
| --- | --- |
| Push | Compare-and-swap on the ref: the push names the commit it expects to replace |
| Comment | A hidden marker carrying the key in the comment body; reconciliation searches for it |
| Label | Setting a label twice changes nothing; reconciliation reads the labels |
| PR create or update | One PR per head branch; reconciliation looks it up by branch |
| Merge | The merge names the expected head commit; reconciliation reads whether and at which commit the PR merged |
| Revert | The revert branch name carries the key; reconciliation looks it up |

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

Crash: restart from the database; reconcile open intents; resume tasks from checkpoints. Corruption: restore from backup, then reconcile every effect since the backup from GitHub and Sentry (merges, PRs, comments, labels, reverts) before any dispatch or new effect resumes; watch windows that overlapped the gap are unobserved ([part 10](10-watch.md)). Disk full: stop dispatching, page the person.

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
| LG6 | Binary meets a ledger with a newer schema | Refused; nothing written |
| LG7 | Merge intent's recheck finds main moved | Intent held; never sent on restart without a fresh recheck |
| LG8 | Push outcome unknown; after its request ended, the fork ref still shows the old commit | Intent reconciled; resent once through a fresh recheck, same effect and key |
| LG9 | The comment on issue 42 for task T7 fails with a definite error (GitHub answers 422) | Intent failed; a retry is a new intent linked to it, keyed by that operation and attempt 2 |
| LG10 | A comment send times out; a later read finds the comment carrying its key marker | Intent done; nothing resent |

## Decisions

- Retention: events and decisions forever; model transcripts 90 days.
- One SQLite ledger for the whole factory, on the factory host, with a nightly backup to Cloudflare R2.
