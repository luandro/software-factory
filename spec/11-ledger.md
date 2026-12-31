# 11 Ledger

The ledger is the factory's only source of truth: an append-only record of every event, decision, grant, effect and cost, from which every other view is rebuilt.

## Responsibility

- **Owns:** storage and ordering of events, current-state snapshots derived from them, idempotency, fences, and writing external views (labels, board, lane plan file).
- **Does not own:** any decision. It records them.

## Storage

SQLite in WAL mode with a single writer process (the control plane on the lead), backed up nightly to Cloudflare R2. Once there is a node council, every council node keeps a full copy, and an entry counts only once it is committed there; a council node writes its copy only by applying committed entries ([part 20](20-nodes-and-council.md)). Workers never write to it; they return observations that the control plane records.

## Core records

| Record | Holds |
| --- | --- |
| Event | id, time, issue, task, kind, payload, actor (rule, model, person), policy version, cost |
| Work item and issue | Source, content revision, type, priority, evidence-based flag, state |
| Obligation | Required check, who added it and why, status; never deleted, only satisfied or reassessed |
| Decision | Rule id, inputs snapshot hash, chosen action, reason |
| Attempt | Task, rung, model and harness version, the qualification key (entry id and content hash, role version, prompt variant) or, for a script with no model, the script and its version, checkpoint, whether its starting commit or its own work contains free model work ([part 08](08-review-loop.md)), result, tokens and plan-window share used |
| Grant | Kind, exact bindings (spec hash, commit), actor, expiry, durable or single-use, consumed-by |
| Effect intent | External action (push, comment, merge) persisted before it runs, with its state and outcome: done, failed, unknown, reconciled or cancelled, moving only as the retry table under [Effect intent](#effect-intent) says |
| Claim and lane | Declared files held by a running task; lane state |
| Human decision | Question, answer, who, when; reused instead of asking again |
| WorkSpec | The approved spec and its hashes ([part 05](05-spec-loop.md)) |
| Route decision | Chosen registry entry and its qualification key (none when a script does the work), every rejected candidate with its reason code, and the hash of the inputs, so the same inputs give the same decision ([part 13](13-model-registry-and-provider-cron.md)) |
| Eval result | Suite version, the qualification key of every configuration compared, result per task and run, plan-window share and time; scorer grades are stored apart, marked advisory ([part 13](13-model-registry-and-provider-cron.md)) |
| Evidence manifest | What ran on which candidate and with what result, with the reports themselves ([part 07](07-build-loop-and-checks.md)) |
| Automation authority | Per repository and type: the effective level, `automation.granted` (by the authenticated owner) and `automation.demoted` (the confirmed regression); the qualifying shadow decisions, each for one distinct PR on its exact candidate and recorded before the owner's comparable outcome; and the clean count, which an unsafe call resets ([part 09](09-merge-router-and-queue.md)) |
| Evaluation allowance | Per plan window: the share evaluation jobs may use, with reserved and actual use, and any rollback rerun recorded over it; never mixed with an issue's budget ([part 13](13-model-registry-and-provider-cron.md)) |
| Issue budget | The original allowance in attempts and minutes, each explicit increase and grace extension as separate entries, and reserved and actual use, cumulative across every attempt; tokens are recorded beside it but do not limit it |

## Behaviour

1. **Append only.** Corrections are new events that supersede old ones.
2. **Intent before effect.** Every external action is written as an intent first; after a crash, intents without outcomes are reconciled from the destination (GitHub, Sentry) before anything is retried.
3. **Fences.** Each running task has an owner fence; a stale owner's writes are refused.
4. **Views.** After each change the ledger exports read-only state files (issues, lanes, stats, events) that the Kanban and the factory map read ([part 19](19-visualizations.md)), and rewrites GitHub labels and the lane plan file. Human label changes are read back as input events.
5. **Snapshots.** `next_action` reads a consistent snapshot; decisions record the snapshot hash so they can be replayed.
6. **Data minimization.** Model transcripts are stored by reference with retention limits; secrets never enter the ledger.
7. **Reserve before spend.** Before every permit that consumes quota, grace extensions included, the issue's allowance (attempts and minutes, [part 12](12-policy-file.md)), the plan window's quota and the run's slots on its nodes ([part 20](20-nodes-and-council.md)) are reserved in one transaction, so parallel lanes cannot spend the same allowance twice; an evaluation job reserves against the evaluation allowance instead of an issue's; actual use is reconciled afterwards. Authorized actions that spend no quota stay allowed when a budget is used up.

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
| `effect_id`, `kind` | Identity and kind: candidate push, PR create or update, comment, label, preview or staging upload, merge, revert |
| `operation_id`, `attempt`, `retry_of` | The one effect on one target this intent performs (never only its kind), its attempt number, and the failed or cancelled intent it retries, if any |
| `idempotency_key` | Identifies one attempt of the operation: derived from `operation_id` and `attempt` (the first attempt is 1, each new attempt adds one, and an operation never has two intents with the same attempt). A resend of the same intent keeps it; a new attempt gets a new one |
| Bindings | Exact inputs: candidate commit, base commit, spec hash, policy version, the settings commit and host file hash ([part 12](12-policy-file.md#configuration-contract)), and the grant it uses |
| `preconditions` | What must still hold at the destination, for example "main is still at this commit" |
| `state` | held, authorized, sent, done, failed, unknown, reconciled, cancelled; done, failed and cancelled are final |
| `destination_ref` | The destination's own id for the operation, once known |

Any change to an input or authorization invalidates the intent, except that a change to the settings or the host file does so only when the action no longer meets the settings in force ([part 17](17-execution-environment.md)). An intent whose recheck fails becomes held (a resend goes back to reconciled) and is never sent without a fresh recheck. Only the destination's answer moves an intent to done or failed; a timeout, lost reply or crash makes it unknown.

**Retries of an effect.** GitHub takes no idempotency key, so after a lost reply the factory reads GitHub before it does anything else. It sends again only when the read proves the effect is absent and a fresh recheck passes, and only once; every other doubt goes to the owner (owner, 2026-12-22). Each kind is proved like this:

| Kind | Present when | Absent when |
| --- | --- | --- |
| Candidate push | The branch is at the candidate commit | The branch is missing, or still at the commit the intent expected |
| PR create | A PR, open or closed, goes from this intent's head branch to its intended base and was opened after the intent was recorded; a closed one counts, because a person may have closed it already | The full list of PRs for this head branch, closed ones included, is empty |
| PR update, label | The PR or issue holds the intended values | Never proved: a person may have changed it back, so the owner is asked |
| Comment | A comment by the factory carries this intent's `effect_id` in a hidden marker | Every page of the comments was read and none carries it |
| Merge, revert merge | The PR is merged at the expected head | The PR is open at the expected head |
| Preview or staging upload | The address of this commit serves its content hash | The address answers that it holds nothing; each commit has its own address, so a late upload never replaces another commit |

Every attempt gets a branch name of its own that is never used again, and one attempt has one PR create intent, so an earlier attempt's PR cannot stand in for a new one. A revert is two intents, a push and a PR create, each proved on its own. Anything else, for example a branch at a third commit, means the read cannot tell. After a change of lead, no intent is sent or resent, and no read proves an effect absent, until the wait in [part 20](20-nodes-and-council.md) is over, because an earlier lead could still send before that. An intent moves only as this table says:

| From | What happens | To |
| --- | --- | --- |
| (new) | Written in the transaction that records the decision; the permit recheck passes | authorized |
| (new), held or authorized, never sent | The permit recheck fails | held |
| held | A fresh recheck passes | authorized |
| authorized for a resend | The permit recheck fails | reconciled; any approval is voided and the owner is asked |
| held or authorized, never sent | The control plane drops it, for example when a new candidate replaces it or an earlier attempt is found to have landed | cancelled |
| authorized | Marked sent in one transaction before the call; that transaction consumes the resend approval, if any | sent |
| sent | The destination answers that it applied the request | done |
| sent | The destination answers that it did not apply it | failed |
| sent | Timeout, lost reply, or a restart that finds no recorded answer | unknown |
| unknown | After the settle delay, a read finds the effect | done |
| unknown, sent once | After the settle delay, a read proves the effect is absent | reconciled, then the recheck runs without asking (authorized, then sent). |
| unknown, sent twice or more | A read proves the effect is absent | reconciled; the owner is asked |
| unknown | A read succeeds but cannot tell | reconciled; the owner is asked |
| unknown | The destination cannot be read | unknown; reads repeat with backoff until the read window ends, then the owner is asked once to check by hand |
| reconciled | The owner approves a resend | The destination is read again: found makes it done; unreadable leaves it reconciled with the approval kept, and reads repeat with backoff until the read window ends, then the owner is told to check by hand; otherwise the recheck runs (authorized, then sent) |
| unknown or reconciled, read window ended | The owner asks for a fresh read | Reads start again for one more read window and follow the rows above |
| unknown or reconciled | The owner checked by hand and says it landed | done, with the owner's reference as evidence |
| unknown or reconciled | The owner declines | cancelled; reads stop |
| unknown, reconciled, or authorized for a resend | An earlier attempt of the operation is found to have landed, and a read proves this one absent | cancelled instead of resent; any approval is voided |

- Done, failed and cancelled are final. Nothing moves a final intent; a read that finds the effect after a cancel or a failure is recorded as an event, and from that event on the operation counts as done, with the intent unchanged: it gets no new attempt, and the issue goes on as if the effect had succeeded. If a later attempt is already open by then, it is never sent or resent: one that was never sent is cancelled, and one that was sent follows the table's rows for its answer or its reads, but is never resent. The transaction that marks an intent sent checks that no earlier attempt was found. (A find after a failure, and the rule for an open later attempt: proposed 2026-12-23.)
- A rejection that the same request would meet again, for example a 422 that names an invalid field, goes to the owner with GitHub's message. So does one whose reply does not make clear whether it would repeat. It starts no new attempt by itself and uses up no Maestro attempt (proposed 2026-12-23).
- The settle delay makes a late landing after an absent read unlikely, not impossible. For the automatic resend that risk is accepted: a push and a merge are bound to exact commits, GitHub allows one open PR per head and base (a second one is possible only if the first lands late and is closed before the resend; it shows the same commit and is accepted too), and a comment carries no approval and starts nothing in the factory. A second copy has the same text, but it can notify people again and reach other systems that read comments; that is part of the accepted risk. When a read finds more than one comment with the same `effect_id`, the one with the lowest comment id is the effect; the others are recorded as an event and change nothing else. The factory leaves them there, because deleting one would be another effect (proposed 2026-12-23).
- An approval that arrives while the intent is unknown is refused visibly and says why: the destination has not been read yet.
- When the grant an intent is bound to has expired, the intent cannot be resent. The exit is to decline it and start a new attempt under a new grant.
- Cancelling a merge that was sent accepts that it may still land. The queue moves on, and the next merge's recheck reads main first, so a late landing makes it stale instead of wrong.
- A resend keeps the same intent, `attempt` and `idempotency_key`. Its recheck accepts the grant that this same intent consumed (the grant's consumed-by names it) while that grant has not expired; an expired grant sends the intent back to reconciled, and the owner is asked again.
- A new attempt is a new intent whose `retry_of` names the latest attempt of the operation, which must be failed or cancelled, with the next `attempt` and a new key, all written in one transaction. It starts only when every earlier attempt of the operation is final, none is done and no later read found the effect, checked in that transaction. After a cancelled intent that had been sent, only an explicit request from the owner starts one, accepting that the earlier attempt may have landed.
- Resends and new attempts count against the issue's Maestro attempts ([part 14](14-maestro.md)). Waiting for reads or for the owner is a recorded state, not a stuck lane.

## Effect log, not a generic outbox

What exists from the first external effect (M0), and what waits:

| From M0 | Waits until a real failure shows the need |
| --- | --- |
| Effect intent written in the same transaction as the decision, before the call | A generic outbox that queues effects and resends them automatically |
| Permit recheck immediately before every external call ([part 17](17-execution-environment.md)) | Replay cursors and resumable event streams for effects |
| Outcome recorded as done, failed, unknown, reconciled or cancelled; an attempt that is not final blocks the next one | Coalescing or batching of effects |
| Reconciliation of unknown outcomes against the destination before any resend or new attempt | |

A held, unknown or reconciled intent is never resent just because the factory restarted: the table above applies, with its read and its recheck.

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

Crash: restart from the database; reconcile open intents; resume tasks from checkpoints. Corruption: restore from backup, then reconcile every effect since the backup from GitHub and Sentry (merges, PRs, comments, labels, reverts) before any dispatch or new effect resumes; watch windows that overlapped the gap are unobserved ([part 10](10-watch.md)). A restored ledger may have lost a demotion, a failed confirmation or a withdrawn grant, so it never brings authority back: the restore records `ledger.restored`, which ends every grant, every node's membership and trust ([part 20](20-nodes-and-council.md)), voids the fork-settings, connected-systems and repository-settings confirmations, returns every type to shadow and parks every issue that has a factory branch. The owner is asked once, with that list. Disk full: stop dispatching, page the person.

## Dials

Retention per record kind; backup frequency; which views are written. The settle delay and read window for effect reads are policy dials ([part 12](12-policy-file.md)).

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
| LG8 | Push outcome unknown after its first send; the read finds the fork ref unchanged | Intent reconciled, then resent once through a fresh recheck, same intent and key; the owner is not asked |
| LG9 | The comment on issue 42 for task T7 is rejected as invalid (GitHub answers 422 and names the field) | Intent failed; the owner is asked and no new attempt starts by itself; one the owner requests is a new intent linked to it, keyed by that operation and attempt 2 |
| LG10 | Comment outcome unknown; reconciliation finds the comment on the issue | Intent done; nothing resent |
| LG11 | Attempt 1 of an operation is reconciled and waiting for the owner; a retry of the same operation is requested | Refused; no attempt 2 while attempt 1 is open |
| LG12 | Reconciliation cannot read the destination (GitHub answers 5xx or times out) | Intent stays unknown and reads repeat; if the read window ends the owner is asked once; a read that finds the effect makes it done |
| LG13 | The reply to a sent comment is lost; a retry of the operation is requested | Intent unknown, never failed; the retry is refused |
| LG14 | The owner declines the resend of a reconciled intent | Intent cancelled; nothing sent; a later attempt needs an explicit request |
| LG15 | Attempt 1 of an operation failed and attempt 2 is done; a retry naming attempt 1 is requested | Refused; `retry_of` must name the latest attempt, and an operation with a done attempt gets no new one |
| LG16 | The owner approves the resend of a reconciled intent; the destination cannot be read | Intent stays reconciled with the approval kept; reads repeat until the read window ends, then the owner is told to check by hand |
| LG17 | Worker asks for past runs, decisions or transcripts | Refused; the worker's context holds only its task snapshot |
| LG18 | A push is resent once and its reply is lost again; the ref is still unchanged | Intent reconciled; the owner is asked; nothing is sent until they answer |
| LG19 | The automatic resend's recheck finds the issue edited or closed | Not sent; intent reconciled; the owner is asked |
| LG20 | A backup from before a demotion is restored | Every type is in shadow, no grant or confirmation counts, issues with a factory branch are parked, and the owner is asked once |
| LG21 | Attempt 1 of a comment is failed; a later read finds that comment on the issue | Recorded as an event; attempt 1 stays failed, the operation counts as done, and a new attempt is refused |
| LG22 | A comment is sent again after an absent read, and the first copy lands late: a read finds two comments with the same `effect_id` | The operation is done, with the lower comment id as its result; the other copy is recorded as an event; nothing is sent or deleted |
| LG23 | Attempt 1 of a comment failed and attempt 2 is authorized but not sent; a read finds the comment of attempt 1 | Recorded as an event; the operation counts as done; attempt 2 is cancelled and never sent |

## Decisions

- After a lost reply the factory reads GitHub and resends once by itself only if the effect is proved absent and the recheck passes (owner, 2026-12-22). The earlier rule asked the owner before every resend.
- Task fences (LG3) arrive with parallel lanes in M4; with one lane there is no second worker to fence off (owner, 2026-12-22). Remote worker nodes need them earlier, in N1 (proposed 2026-12-24).
- Retention: events and decisions forever; model transcripts 90 days.
- One SQLite ledger for the whole factory, written only by the lead, with a nightly backup to Cloudflare R2; council nodes hold copies of it, never a second ledger ([part 20](20-nodes-and-council.md), proposed 2026-12-24).
- Run history is for people: workers never read past runs, decisions or transcripts, and ledger fields are marked as agent-written or system-written for the owner's weekly retro bundle (owner, 2026-12-14).
