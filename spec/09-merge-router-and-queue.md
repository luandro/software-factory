# 09 Merge router and queue

Merge is where the lanes converge. The router decides whether each PR may land without a person, and the queue lands PRs one at a time, each re-tested on the newest main, so the parts are proven together.

## Responsibility

- **Owns:** the merge decision, merge approvals, the merge queue, docs and skills updates in the same PR, and merge reconciliation.
- **Does not own:** watching production after merge ([part 10](10-watch.md)).

## Inputs

Issue type and its automation level for this repository; protected paths touched; diff size; all obligations and their status; review completion on the exact commit; human grants; the state of main and of the PR on GitHub.

## Decision rules

The table is first-match and is walked again after each action ([part 12](12-policy-file.md)). Rows are listed in walking order, so every reason to ask a person is checked before autopilot. M4 sits just above M1 because updating a branch makes a new commit, which would void an approval: it applies only to changes that merge with no person. An approved change goes through the queue (M6), which tests it merged onto the newest main without changing the approved commit.

| Id | If | Then |
| --- | --- | --- |
| M0 | Any obligation open, or review not complete on this exact commit | Not eligible; back to the owning loop |
| M5 | Type in shadow for this repository | Record what autopilot would have done; the person merges |
| M6 | The owner approved this exact commit, and every check and review on it is still valid | Merge through the queue |
| M3 | Type set to manual (feature, vulnerability, incident) | The person's approval |
| M2 | A protected area is touched, the diff is over the autopilot limit (150 lines), or the change touches the factory's own safety code (policy, verifier, permits, merge) | The person's approval |
| M4 | Main moved since the checks | Update the branch, re-run the pinned checks, then walk again |
| M1 | Type on autopilot for this repository, nothing protected, diff within the limit, no safety code | Merge with no person |

No other row merges without a person.

## Behaviour

1. **One approval per issue.** For several lanes, one message covers all PRs, with what each does.
2. **Queue.** Approved PRs enter the factory's own serial merge queue in plan order; on repositories where GitHub offers its native merge queue (organization-owned public repos or Enterprise Cloud), the factory hands off to it. Each is tested merged onto the newest main (a merge group) before it lands, without changing the commit that was approved; a failure sends only that task back to Build.
3. **Destination guard.** The merge call binds the exact verified head (GitHub merge with expected SHA) and requires up-to-date branches or a merge queue; repositories without this are not eligible for autopilot. A check made by the factory before the call is not enough: GitHub itself must reject the merge if the base moved after verification. Branch protection must also forbid force-push and unauthorized bypass, take required checks only from approved app identities, dismiss stale approvals, require approval of the latest push, and treat skipped or neutral required checks as not passing. These settings are read again right before every merge; any drift makes the repository ineligible for autopilot until fixed.
4. **Docs and skills.** The PR includes user-guide, changelog and skill updates the spec required; the merge router checks they are present.
5. **One at a time.** Merges are serialized per repository; a second merge intent waits until the first is done, failed or reconciled. Reverts follow the same path.
6. **Reconcile.** After any merge, the factory reads GitHub to confirm what landed: merged head equals verified candidate, merge result tree equals what was verified. Anything else is recorded as externally modified and verified again.

## Outputs

`merge.eligible`, `merge.queued`, `grant.requested`, `grant.merge`, `merge.done` (head, tree, by whom), `merge.shadow` (what autopilot would have done), `merge.reconciled`.

## Who does the work

Rules and scripts only.

## People

M2, M3 approvals and M5 shadow merges. Urgent issues (P0, P1) notify at once; the rest go in the digest.

## Never

- Autopilot-merge a protected area, a manual type, a diff over the limit, or a change to the factory's own safety code (policy, verifier, permits, merge).
- Merge anything not re-tested on the newest main.
- Reuse a merge approval for a different commit.

## Failure and recovery

Merge call outcome unknown (timeout): record as unknown, block duplicates, reconcile from GitHub before any retry. Re-test fails after update: only that task returns to Build.

## Dials

Automation per type and repository (manual, shadow, autopilot); diff limit (150 lines); protected paths; whether shadow results are shown to the person per merge or weekly.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| MG1 | Maintenance, 64 lines, nothing protected, autopilot | M1 merge after M4 re-test |
| MG2 | Reproduced bug touching src/auth | M2 approval required |
| MG3 | Three feature PRs approved | One message; land in order, each re-tested |
| MG4 | Approval given, then a new commit is pushed | Approval no longer applies; new grant needed |
| MG5 | Merge request times out | State unknown; reconciled from GitHub; no double merge |
| MG6 | Type in shadow | Person merges; shadow decision recorded and compared |
| MG7 | Maintenance on autopilot, 180 changed lines | M2 approval required |
| MG8 | Reproduced bug on autopilot that edits the verifier | M2 approval required |
| MG9 | Feature approved by the owner on its current commit | M6: merges through the queue; M3 is not asked again |
| MG10 | Owner approves a protected change, then main moves | M6 still matches: the queue tests the merge onto the newest main; the approved commit is unchanged, so no new approval |
| MG11 | Maintenance in shadow 5 weeks with 6 decisions | Stays in shadow: fewer than 10 decisions |
| MG12 | 12 shadow decisions; one would have merged a change the owner rejected | Stays in shadow: an unsafe call resets the count |
| MG13 | Autopilot maintenance merge later linked to a regression | That type returns to shadow in that repository; the owner is told |

## Decisions

- The factory's serial merge queue lands PRs, handing off to GitHub's native merge queue where the repository supports it.
- Maintenance, reproduced bugs and dependency patches may run on autopilot in a repository only after 4 weeks in shadow there **and** at least 10 shadow decisions of that type, with zero unsafe calls (the factory would have merged a change the owner rejected). In a quiet repository, low-risk types (dependency patches, formatting) may count shadow decisions of the same type from the owner's other repositories. Features, vulnerabilities and security incidents stay manual.
- A regression found after an autopilot merge (watch W2, W3 or W4, or a later linked incident) moves that type in that repository back to shadow at once. The owner re-enables it with one click, or it earns its way back with 10 new clean shadow decisions.
- Changes to the factory's own safety code (policy, verifier, permits, merge) always need the owner's review, whatever their type.
