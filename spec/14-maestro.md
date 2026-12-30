# 14 Maestro

Maestro is the watchdog that keeps every lane moving: it detects stuck or failed work from the ledger and climbs a fixed recovery ladder, cheapest rung first, resuming from checkpoints so no work is lost. It is the only part allowed to unstick work.

## Responsibility

- **Owns:** detecting stuck tasks, classifying the cause, choosing the ladder rung, resuming from checkpoints, and the final summary to a person.
- **Does not own:** ordinary failures a station's router handles (a red test is Build's B5, not Maestro's).

## What counts as stuck

| Trigger | Example |
| --- | --- |
| A running attempt past its own time limit, or no new ledger event past the stuck limit while no attempt is running | An attempt still open after its 30 minutes; a task waiting 30 minutes at P2 with nothing running |
| Provider fault | 429, 5xx, model removed from a free tier |
| CI rounds exhausted | Third CI round needed (G4) |
| Repair limit hit in review | Fourth repair on one task |
| Grill rounds exceeded in spec | Fourth round of questions |
| Attempts exhausted | The issue's attempts for its priority are used up |
| Budget exhausted | The issue's budget of attempts and minutes (set at spec approval or by policy default) is used up; it covers every repair, rung and re-planned task, and window resets, model switches, aging and re-planning never refill it |
| Orphaned work after restart | Lane with no live worker |

## The ladder

| Rung | Action | Used when |
| --- | --- | --- |
| 1 Retry | Same model, from the last checkpoint | Transient failure, first time |
| 2 Reroute | Equivalent model at the same tier | Provider fault only; skipped otherwise |
| 3 Diagnose | A cheap read-only agent reads logs, compares with main, names the cause | Retry failed and cause unknown |
| 4 Change approach | Different method, harness or a stronger model; the strongest is Astra 6.3 (`gpt-6.3-astra`, medium effort), for repeated failure on hard work | Cause is the task's difficulty |
| 5 Re-plan | Split, reorder or merge tasks (back to the planner) | Task shape is wrong |
| 6 Call a person | Summary of what was tried, the evidence, and 2 or 3 options with a recommendation | Ladder exhausted or attempts used up |

Rungs are skipped when they cannot help: a broken CI image is not fixed by rerouting; a rate limit is not fixed by retrying now. Diagnosis can also fix the environment (for example rebuild a warm image) when that is within its authority.

## Kinds of failure and who handles them

Failures are expected and handled by three mechanisms: checkpoints so no work is lost, Maestro so nothing waits silently, and the watch ([part 10](10-watch.md)) so a bad merge is caught and reverted.

| Failure | Detected by | Handled by |
| --- | --- | --- |
| A check fails for real (test, scope, review finding) | The station's checks | The station's own router: repair, or climb a rung (B5, R4) |
| Provider outage or rate limit | Adapter error | Maestro: reroute to an equivalent model, or wait (B6) |
| No progress past the stuck limit for the priority | Maestro watching ledger timestamps | Maestro ladder |
| CI rounds exhausted (more than 2) | Build checks (G4) | Maestro ladder |
| Attempts exhausted | Permit gate | Maestro: summarize and ask for more attempts or stop |
| Budget exhausted | Permit gate (D6, B7) | Maestro: straight to rung 6, asking once to raise the budget; no retry, diagnosis or re-plan. An evidence-based P1 asks at once and gets one automatic extension of its original budget from the reserve while the ask is pending, then parks; aging earns no extension; P0 and security incidents continue under their emergency limits |
| Factory crash or restart | Startup reconciliation | Resume every task from its last checkpoint; unknown external effects are reconciled from GitHub before anything is retried |
| Regression after merge | Watch (W2) | Revert PR, a new linked issue, and a message to you |

## Retry rules

- **One retry owner.** Maestro owns every retry of a stuck or faulted attempt; adapters and stations do not retry on their own, so retries never nest. Backoff times are persisted, so a restart keeps the schedule.
- **Two timeouts.** Every attempt has a wall-clock limit and an inactivity limit; a noisy but progressing attempt is not stalled.
- **By outcome** ([part 13](13-model-registry-and-provider-cron.md)): transient failures get a bounded retry or a reroute; capability failures climb through the build router as a new attempt that never brings more authority; input or approval needed waits as a recorded state with no retry; unknown outcomes are reconciled (process, provider, artifacts, usage) before any retry or release of claims. External effects follow the retry table in [part 11](11-ledger.md): Maestro never resends one itself, an unknown or reconciled one follows that table and otherwise waits for reads or the owner as a recorded state, and a new attempt starts only when every earlier attempt is final.
- **Workspaces.** A retry reuses a workspace only if it is fenced to the task and its base is verified. A workspace whose process state is unknown is never reused or removed. Cleanup archives the evidence first and keeps the workspace if archiving fails.

## Behaviour

1. Scan the ledger every minute for triggers.
2. Classify the cause: provider, environment, task, or plan. Environment problems seen on main are baseline problems and fixed once for all lanes.
3. Pick the lowest useful rung; record the rung, reason and expected effect.
4. Resume from the task's last checkpoint; never restart from scratch unless the checkpoint is invalid.
5. Count attempts against the priority's limit; at the limit, go to rung 6.

## Outputs

`maestro.detected` (trigger), `maestro.rung` (rung, reason), `maestro.resumed`, `maestro.fixed_env`, `maestro.escalated`.

## Who does the work

Rules for detection and rung choice; a cheap read-only agent for diagnosis; models chosen by the build ladder for retries.

## People

Rung 6 only, with a self-contained summary: what the task is, what was tried, what was found, options and a recommendation.

## Never

- Skip or weaken checks, merge, delete work, lower a priority, or edit the policy file.
- Climb a model rung for a provider or environment fault.
- Retry an external effect whose outcome is unknown or reconciled; it waits for reads or the owner.

## Failure and recovery

Maestro itself is restarted by the host supervisor; its state is the ledger, so a restart loses nothing.

## Dials

Stuck limits per priority while nothing is running (P0 10 min, P1 15, P2 30, P3 2 h); attempts per priority (8, 8, 6, 4); which environment fixes diagnosis may apply.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| MA1 | Lane C gets 429 | Rung 2 reroute; retry skipped; resumes from checkpoint |
| MA2 | Lane B at P2 has no attempt running and no event for 30 minutes | Rung 1 retry |
| MA9 | An attempt with a 60-minute limit has printed nothing to the ledger for 40 minutes at P2 | Nothing happens; only the attempt's own time and inactivity limits end it |
| MA3 | Retry hangs again; same hang on main | Rung 3 diagnose; environment fixed; resume |
| MA4 | Attempts exhausted | Rung 6 message with summary and options |
| MA5 | Factory restarts mid-task | Orphaned lane resumed from checkpoint |
| MA6 | Harness returns no reply to a start request | Outcome unknown; reconciled before any retry |
| MA7 | Attempt prints output but makes no progress past the inactivity limit | Stalled; fenced, then rung 1 |
| MA8 | Budgets run out on an evidence-based P1, a P1 reached by aging, and a P0 | Evidence-based P1: owner asked at once, one grace extension equal to its original budget, debited from the urgent reserve, then parks; aged P1: parks with no grace; P0: continues under its emergency limits |

## Decisions

Maestro may, without asking:

- Rebuild warm images and clear dependency and build caches.
- Restart runners and sandboxes.
- Bump a broken development tool version, through a normal PR with all checks, never directly to main.
- Use a frontier model for P3 work at rung 4 (change approach).
