# 10 Watch

The watch observes production and CI for 24 hours after each merge, links any new error to the PR that likely caused it, and prepares a revert. It is the safety net that makes autopilot merges acceptable.

## Responsibility

- **Owns:** the post-merge window, incident-to-PR linking, revert PRs, closing issues, and feeding outcomes back into routing statistics.
- **Does not own:** deployment, which is each project's own pipeline, or fixing the regression (a new issue does that).

## Inputs

Merged PRs with their files and merge time; deploy events if the project reports them; Sentry issues and their first-seen release; CI on main; the original issue's error fingerprint, for bugs; telemetry health: whether the project's Sentry and deploy feed sent anything during the window, and whether the factory's own heartbeat was received.

## Decision rules

First match wins, walked in the order below ([part 12](12-policy-file.md)): every regression is checked before the window may close, and silence is checked before it counts as clear.

| Id | If | Then |
| --- | --- | --- |
| W2 | A new error's top frames fall in files this PR changed, first seen after the window started (its deploy, or its merge where the project reports no deploys) | Open a revert PR, open a linked issue, tell the person |
| W4 | Main CI goes red after the merge | Bisect the queue's recent merges; revert the culprit as in W2 |
| W3 | The original bug's error returns | Reopen the issue at its old priority with the new evidence |
| W5 | Window ended without positive evidence: the factory host was down during it; or, where the project sends Sentry or deploy events, its telemetry sent nothing or a required deploy event is missing (behind a release gate, only in the window that starts at `release.published`); or, in a CI-only watch (a project that sends neither), main's CI has not finished a run since the merge | Mark unobserved; extend the window once; if still unobserved, ask the person; never close as clear |
| W6 | CI-only watch: window ended, main's CI ran after the merge and its latest finished run is green | Close the issue and its incident as `watch.clear` with `evidence: ci_only`; outside a release gate it earns no shadow or autopilot credit; behind one the issue closes only once the window that starts at `release.published` ends |
| W1 | Window ended with healthy telemetry, no new error linked to this PR, original error (for bugs) not seen again | Close the issue and its incident; behind a release gate, only once the window that starts at `release.published` ends |

## Behaviour

1. **Link incidents.** Every new Sentry issue during any watch window is matched to merged PRs by release (or, where the project reports no deploys, by being first seen after the merge) and by the files in its stack trace; the match and its confidence are recorded.
2. **Revert.** A revert PR is generated, verified and, for autopilot types, merged automatically when the policy allows it. Otherwise the person is asked, with the revert ready.
3. **Learn.** Each closed issue records its full route, cost, human minutes and outcome. Regressions count against the route that produced them: that type, ladder and model. A confirmed regression from an autopilot merge records `automation.demoted`: that type in that repository returns to shadow at once and its queued autonomous merges are held; a suspected link holds them until the owner decides ([part 09](09-merge-router-and-queue.md)). An explicitly authorized revert still merges, through the normal checks, protections and queue.
4. **Deploy-aware.** When deploy events exist, the window starts at deploy, not merge. Behind a release gate, one window starts at the merge and another at `release.published`, for every change in the batch. Between the two, new errors on staging and a red main are matched to the unpublished changes, and a match voids the batch's approval; an error from the live site is matched only to published changes. A missing deploy event does not make the first window unobserved, because no deploy is expected yet; only the second needs it. An issue closes only after the second window.
5. **Unobserved is not healthy.** "No new errors" counts only when telemetry shows it was working: events or a Sentry heartbeat received during the window, and the deploy event where the repository requires one. A window without that evidence is unobserved: the issue stays open. The one exception is a CI-only watch (W6), where green CI on main closes the issue. Shadow and autopilot records count a merge only once its watch closed clear on telemetry, never on `evidence: ci_only`; behind a release gate a CI-only watch counts when the simulated user also passed ([part 09](09-merge-router-and-queue.md#release-gate)).
6. **Independent heartbeat.** It starts with the first continuously running daemon, not with M4 (proposed 2026-12-22). It lives outside every node ([part 20](20-nodes-and-council.md)): the factory pings an external dead-man switch every 10 minutes. The ping carries no payload; the switch holds only a ping token, with no repository data, credentials or control over the factory. When pings stop, it alerts the owner on the human channel, because a dead host also stops its own watch. Every window that overlapped the outage is unobserved.

## Outputs

`watch.started`, `watch.unobserved`, `incident.linked`, `revert.opened`, `revert.merged`, `automation.demoted`, `watch.clear`, `issue.closed`, `issue.reopened`, `route.outcome`.

## Who does the work

Rules and scripts; a cheap model may summarize the regression for the person.

## People

W2 and W4 immediately, with the revert prepared, what broke and since when. W1, W3 and W6 appear in the digest; W6 is shown as closed on CI only.

## Never

- Close an issue that caused new errors.
- Edit main directly: reverts go through the normal checks and merge queue.
- Attribute a regression without evidence: the changed files plus the release or, where the project reports no deploys, plus an error first seen after the merge. A weak match is reported as suspected only.

## Failure and recovery

Sentry unavailable: the window is extended until data is available. Factory host down: the dead-man switch alerts the owner; on return, effects are reconciled from GitHub ([part 11](11-ledger.md)) before dispatch resumes, and overlapping windows are unobserved (W5). If attribution is uncertain, the person gets the candidates and the evidence rather than an automatic revert.

## Dials

Window length (24 hours); automatic revert on or off per type; match confidence needed for an automatic revert; whether deploy events are required; the minimum telemetry evidence; heartbeat interval (10 minutes); unobserved extension (24 hours).

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| WA1 | No new errors for 24 hours, telemetry healthy | Issue closed (W1) |
| WA2 | New error in a changed file, after deploy | Revert PR plus linked issue; person told (W2) |
| WA3 | Original fingerprint returns | Issue reopened (W3) |
| WA4 | New error in an unchanged file | Not linked; watch continues |
| WA5 | Main CI red after two queued merges | Culprit found by bisect; reverted |
| WA6 | Window ends; a project that uses Sentry sent no events and no Sentry heartbeat | Unobserved (W5); window extended once, then the person is asked; issue not closed |
| WA7 | Factory host down for 3 hours during a window | The dead-man switch alerts the owner; effects reconciled before dispatch; the window is unobserved (W5) |
| WA9 | Repository with no Sentry and no deploy events; main CI is green for the whole window | Closed clear with `evidence: ci_only` (W6); earns no shadow or autopilot credit outside a release gate |
| WA10 | CI-only watch; main's CI never ran after the merge, or the factory host was down during the window | Unobserved (W5); window extended once, then the person is asked; issue not closed |
| WA11 | Repository with Sentry but no deploy events; new error in a changed file, first seen after the merge | Revert PR plus linked issue; person told (W2) |
| WA8 | Deploy completes | Simulated user explores every feature-map flow; each break becomes an issue with its evidence bundle |
| WA12 | Release gate, CI-only watch; the batch is published | A new window starts for every change in it; the simulated user walks the live site's public pages without changing anything |
| WA13 | Release gate; a new error in a changed file appears on staging 3 days after the merge, before the batch is published | Linked to the change (W2); the batch's approval is void |
| WA14 | Release gate; the repository requires deploy events; 24 hours after the merge nothing is published yet | The merge window closes on its other evidence; it is not unobserved |

## Decisions

- guia-la reports no deploy events today, so its window starts at merge. Until it sends Sentry or deploy events it has a **CI-only watch**: main's CI must have run after the merge and be green when the window ends (W6). That closes the issue as `watch.clear` with `evidence: ci_only`, which never counts toward autopilot outside a release gate (proposed 2026-12-22).
- Reverts for autopilot types merge automatically when attribution meets the confidence threshold; reverts for manual types are prepared and the owner is asked. Both are dials in the policy file.
- After each deploy the simulated user explores the whole app, not only the changed flows (owner, 2026-12-14). Behind a release gate it does that on staging, and walks only the public pages of the live site (owner, 2026-12-31).
