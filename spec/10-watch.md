# 10 Watch

The watch observes production and CI for 24 hours after each merge, links any new error to the PR that likely caused it, and prepares a revert. It is the safety net that makes autopilot merges acceptable.

## Responsibility

- **Owns:** the post-merge window, incident-to-PR linking, revert PRs, closing issues, and feeding outcomes back into routing statistics.
- **Does not own:** deployment, which is each project's own pipeline, or fixing the regression (a new issue does that).

## Inputs

Merged PRs with their files and merge time; deploy events if the project reports them; Sentry issues and their first-seen release; CI on main; the original issue's error fingerprint, for bugs.

## Decision rules

First match wins, walked in the order below ([part 12](12-policy-file.md)): every regression is checked before the window may close.

| Id | If | Then |
| --- | --- | --- |
| W2 | A new error's top frames fall in files this PR changed, first seen after its deploy | Open a revert PR, open a linked issue, tell the person |
| W4 | Main CI goes red after the merge | Bisect the queue's recent merges; revert the culprit as in W2 |
| W3 | The original bug's error returns | Reopen the issue at its old priority with the new evidence |
| W1 | Window ended, no new error linked to this PR, original error (for bugs) not seen again | Close the issue and its incident |

## Behaviour

1. **Link incidents.** Every new Sentry issue during any watch window is matched to merged PRs by release and by the files in its stack trace; the match and its confidence are recorded.
2. **Revert.** A revert PR is generated, verified and, for autopilot types, merged automatically when the policy allows it. Otherwise the person is asked, with the revert ready.
3. **Learn.** Each closed issue records its full route, cost, human minutes and outcome. Regressions count against the route that produced them: that type, ladder and model. A regression from an autopilot merge returns that type in that repository to shadow ([part 09](09-merge-router-and-queue.md)).
4. **Deploy-aware.** When deploy events exist, the window starts at deploy, not merge.

## Outputs

`watch.started`, `incident.linked`, `revert.opened`, `revert.merged`, `watch.clear`, `issue.closed`, `issue.reopened`, `route.outcome`.

## Who does the work

Rules and scripts; a cheap model may summarize the regression for the person.

## People

W2 and W4 immediately, with the revert prepared, what broke and since when. W1 and W3 appear in the digest.

## Never

- Close an issue that caused new errors.
- Edit main directly: reverts go through the normal checks and merge queue.
- Attribute a regression without evidence (release plus files); a weak match is reported as suspected only.

## Failure and recovery

Sentry unavailable: the window is extended until data is available. If attribution is uncertain, the person gets the candidates and the evidence rather than an automatic revert.

## Dials

Window length (24 hours); automatic revert on or off per type; match confidence needed for an automatic revert; whether deploy events are required.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| WA1 | No new errors for 24 hours | Issue closed (W1) |
| WA2 | New error in a changed file, after deploy | Revert PR plus linked issue; person told (W2) |
| WA3 | Original fingerprint returns | Issue reopened (W3) |
| WA4 | New error in an unchanged file | Not linked; watch continues |
| WA5 | Main CI red after two queued merges | Culprit found by bisect; reverted |

## Decisions

- guia-la reports deploy events, so its window starts at deploy.
- Reverts for autopilot types merge automatically when attribution meets the confidence threshold; reverts for manual types are prepared and the owner is asked. Both are dials in the policy file.
