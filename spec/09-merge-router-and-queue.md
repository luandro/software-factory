# 09 Merge router and queue

Merge is where the lanes converge. The router decides whether each PR may land without a person, and the queue lands PRs one at a time, each re-tested on the newest main, so the parts are proven together.

## Responsibility

- **Owns:** the merge decision, merge approvals, the merge queue, docs and skills updates in the same PR, and merge reconciliation.
- **Does not own:** watching production after merge ([part 10](10-watch.md)).

## Inputs

Issue type, its automation ceiling from the policy file and its effective level in the ledger for this repository (shadow, or autopilot under an owner grant); protected paths touched; diff size; all obligations and their status; review completion on the exact commit; human grants; the state of main and of the PR on GitHub.

## Decision rules

The table is first-match and is walked again after each action ([part 12](12-policy-file.md)). Rows are listed in walking order, so every reason to ask a person is checked before autopilot. M4 sits just above M1 because updating a branch makes a new commit, which would void an approval: it applies only to changes that merge with no person. An approved change goes through the queue (M6), which tests it merged onto the newest main without changing the approved commit.

| Id | If | Then |
| --- | --- | --- |
| M0 | Any obligation open, or review not complete on this exact commit | Not eligible; back to the owning loop |
| M5 | Type's effective level in this repository is shadow (autopilot ceiling, no active owner grant) | Record what autopilot would have done; the person merges |
| M6 | The owner approved this exact commit, and every check and review on it is still valid | Merge through the queue |
| M3 | Type set to manual (feature, vulnerability, incident) | The person's approval |
| M2 | A protected area is touched, the diff is over the autopilot limit (150 lines), or the change touches the factory's own safety code (policy, verifier, permits, merge) | The person's approval |
| M4 | Main moved since the checks | Update the branch, re-run the pinned checks, then walk again |
| M1 | Type has an active owner grant for autopilot in this repository, rechecked right before the merge call; nothing protected, diff within the limit, no safety code | Merge with no person |

No other row merges without a person.

## Behaviour

1. **One approval per issue.** For several lanes, one message covers all PRs, with what each does.
2. **Queue.** Approved PRs enter the factory's own serial merge queue in plan order. While a repository has one lane, GitHub's own rule that a branch must be up to date before merging is enough, and no queue is built. Each is tested merged onto the newest main (a merge group) before it lands, without changing the commit that was approved; a failure sends only that task back to Build.
3. **Destination guard.** The merge call binds the exact verified head (GitHub merge with expected SHA) and requires up-to-date branches or a merge queue; repositories without this are not eligible for autopilot. A check made by the factory before the call is not enough: GitHub itself must reject the merge if the base moved after verification. Branch protection must also forbid force-push and unauthorized bypass, take required checks only from approved app identities, dismiss stale approvals, require approval of the latest push, and treat skipped or neutral required checks as not passing. These settings are read again right before every merge; any drift makes the repository ineligible for autopilot until fixed.
4. **Docs and skills.** The PR includes user-guide, changelog and skill updates the spec required; the merge router checks they are present.
5. **One at a time.** Merges are serialized per repository; a second merge intent waits until the first is final (done, failed or cancelled; [part 11](11-ledger.md)). A reconciled merge is still open and waiting for the owner, so it keeps the queue blocked. Reverts follow the same path, with two exceptions: a revert goes ahead of every other merge, and an unresolved merge of an unrelated PR does not block it. If a revert does not apply cleanly, the factory never resolves the conflict itself: it holds all merges in that repository and pages the owner with the conflicting files.
6. **Reconcile.** After any merge, the factory reads GitHub to confirm what landed: merged head equals verified candidate, merge result tree equals what was verified. Anything else is recorded as externally modified and verified again.

## Outputs

`merge.eligible`, `merge.queued`, `automation.granted`, `grant.requested`, `grant.merge`, `merge.done` (head, tree, by whom), `merge.shadow` (what autopilot would have done), `merge.reconciled`.

## Who does the work

Rules and scripts only.

## People

M2, M3 approvals and M5 shadow merges. Urgent issues (P0, P1) notify at once; the rest go in the digest.

## Never

- Autopilot-merge a protected area, a manual type, a diff over the limit, or a change to the factory's own safety code (policy, verifier, permits, merge).
- Merge anything not re-tested on the newest main.
- Reuse a merge approval for a different commit.
- Merge on autopilot without an owner grant that is still active at the merge call.

## Failure and recovery

Merge call outcome unknown (timeout): record as unknown, block duplicates, reconcile from GitHub before any retry. Re-test fails after update: only that task returns to Build.

## Dials

Automation ceiling per type and repository (manual or autopilot; the effective level and grants live in the ledger); diff limit (150 lines); protected paths; whether shadow results are shown to the person per merge or weekly.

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
| MG14 | Shadow log holds two decisions on one PR, one on a protected-path candidate and one abstention; later an unsafe call | None of the four earns a qualifying decision; the unsafe call resets the clean count to zero |
| MG15 | (Once their ceiling is raised to autopilot) Dependency patches with 4 local and 6 pooled decisions; others with 5 local and 5 pooled from repositories with equivalent rules | 4 + 6 stays in shadow; 5 + 5 qualifies; maintenance or bugs with pooled decisions never qualify |
| MG16 | A type qualifies, runs on autopilot, then is demoted by a regression | First grant after 4 local weeks; after demotion, 2 fresh weeks; both need 10 new clean decisions and an owner grant; no type grants itself |
| MG17 | Autopilot merge queued when a regression of that type is confirmed; the owner authorized a corrective revert | The queued merge fails its authority recheck and is held; the revert stays eligible through the normal checks and queue |
| MG19 | A revert conflicts with a later merge | No merge lands in that repository; the owner is paged with the conflicting files; the factory does not resolve the conflict |
| MG20 | A revert is ready while an unrelated merge waits for the owner as reconciled | The revert goes ahead through its own checks |
| MG18 | Repository whose readiness report is weak (lint, types or test strength) | Stays suggest-only; no autopilot grant; onboarding run proposes the missing lint rules, feature map and tests |

## Decisions

- The factory's serial merge queue lands PRs once a repository has more than one lane. There is no hand-off to GitHub's native queue, which neither current repository can use (proposed 2026-12-22).
- **Authority.** The policy file sets each type's ceiling; the ledger records its effective level. Maintenance and reproduced bugs have an autopilot ceiling and start in shadow; features, vulnerabilities, security incidents and, for now, dependency patches stay manual and never enter shadow. Only an authenticated owner grant (`automation.granted`) moves a type in a repository to autopilot.
- **Qualification.** The first grant needs 4 local weeks in shadow, 10 qualifying decisions and zero unsafe calls (the factory would have merged a change the owner rejected). After a demotion, a fresh grant needs 2 fresh local weeks and 10 new clean decisions; nothing from before the regression carries over.
- **Counting.** A qualifying decision is one per distinct PR, on the exact candidate, for a change that would otherwise be eligible for autopilot, recorded before the owner's comparable outcome. Abstentions, cases the owner had to decide anyway, unresolved outcomes and duplicates earn nothing. An unsafe call resets the clean count.
- **Dependency patches.** Their ceiling is manual until the verifier can accept a lockfile change: such a change makes the evidence not comparable (BU9), so these PRs could never qualify (proposed 2026-12-22). The pooling rule below applies once the ceiling is raised.
- **Pooling.** Only dependency patches may count up to half the required decisions from the same owner's other repositories, under equivalent rules and the same evidence period; pooled decisions never offset an unsafe call.
- **Demotion.** A confirmed regression after an autopilot merge (watch W2, W3 or W4, or a later linked incident) at once records `automation.demoted`: the grant ends and queued autonomous merges of that type in that repository are held. A suspected, unconfirmed link holds them until the owner decides. A revert the policy or the owner explicitly authorized stays eligible, through the normal checks, protections and queue.
- Changes to the factory's own safety code (policy, verifier, permits, merge) always need the owner's review, whatever their type.
- Autopilot needs a strong readiness report; a weak repository gets a one-off onboarding run whose changes are proposed, never merged by the factory (owner, 2026-12-14).
