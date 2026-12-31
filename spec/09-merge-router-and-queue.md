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
| M5 | Type's effective level in this repository is shadow (autopilot ceiling, no active owner grant), and the owner has not approved this exact commit | Record what autopilot would have done; the person merges |
| M6 | The owner approved this exact commit, and every check and review on it is still valid | Merge through the queue |
| M3 | Type set to manual (feature, vulnerability, incident) | The person's approval |
| M2 | A protected area is touched, the diff is over the autopilot limit (150 lines; 400 behind a [release gate](#release-gate)), the change touches the factory's own safety code (policy, verifier, permits, merge), or it adds or updates third-party code, collects personal data or adds tracking, fixes a security problem, or weakens or removes a test | The person's approval |
| M4 | Main moved since the checks | Update the branch, re-run the pinned checks, then walk again |
| M1 | Type has an active owner grant for autopilot in this repository, rechecked right before the merge call; nothing protected, diff within the limit, no safety code | Merge with no person |

No other row merges without a person.

**How M2 knows.** Fixed checks come first: protected paths, line count, a changed dependency manifest or lockfile, the issue's type and security status, and the `test_weakened` result, which the weakened-test check records even when it passes ([part 07](07-build-loop-and-checks.md)). Personal data, tracking and third-party code copied into the repository have no fixed check, so the general reviewer must answer two questions in every review (does it collect personal data or add tracking; does it copy in third-party code), with the lines that show it. A missing or unsure answer counts as yes.

## Release gate

> **Not built yet.** It waits for the ten guia-la issues and M0-10 ([development plan](../docs/development-plan.md)). Until then the owner merges every change by hand.

In some repositories a merge publishes nothing: visitors see a change only after a separate publish step. There the owner approves what goes live instead of every merge. The owner turns this on for a repository in the host file (`release_gate = true`, [part 12](12-policy-file.md#where-settings-live)); a repository cannot turn it on for itself. The gate is off while the profile lists a system that publishes on a push to the default branch. When the gate goes off, every grant earned behind it ends, queued autopilot merges are held, the types return to shadow under the ordinary rules, and decisions that counted only because of the gate no longer count. Without it, every rule in this part applies as written. With it:

1. **Trial.** Maintenance, reproduced bugs and features may earn autopilot. Each needs 10 qualifying decisions in a row with no unsafe call, in place of the 4 weeks, and then the owner's grant, one tap per type. During the trial every change has its own card and the owner merges it. The owner still approves each feature's spec before it is built ([part 05](05-spec-loop.md)).
2. **What counts.** A decision qualifies when the owner made the same choice, main's CI stayed green through the watch, and the simulated user passed on staging every flow the change touches. Credit comes when the watch window after the merge ends; it does not wait for the batch to be published. When a credited change is later held as broken or linked to a confirmed regression, the type's count starts again at zero and any open grant card for it is void; the count is checked again when the owner taps Grant. This also holds in a CI-only watch, which earns nothing elsewhere ([part 10](10-watch.md)).
3. **Size.** The autopilot limit is 400 changed lines. Over 150, a second reviewer from another model family than the first must also accept the change. Whether a second reviewer is needed follows the real diff, not the size the issue had at the start. Tasks are still planned at 150 lines or fewer.
4. **Batch.** Every merge, by the owner during a trial or on autopilot, collects on `main`. The factory puts one exact commit of `main` on staging, at an address of its own, and runs the simulated user over every flow. When it fails, no card is sent: the change that broke it is found and handled as a regression (W2, [part 10](10-watch.md)), and the owner is told. When it passes, the owner gets one card for the batch ([part 15](15-human-channel.md#the-approval-card)), at most once a week, or at once for a P0, a P1 or the revert of a published change. A card sent again for the same batch does not count toward that limit. A later merge does not void the card: it stays about its own commit. A newer publish card replaces the older one, which can then approve nothing. This card is also the UI check (R3) for the batch: its pictures, link and steps cover every changed screen. The card lists every change since the last published commit, those the owner merged included.
5. **Hold.** The owner can hold one change and say why. The factory reverts it through the normal checks, puts the new commit on staging, and sends a new card for the rest. The revert is clean only when it applies without a conflict, main's CI is green and staging passes again. Otherwise the whole batch waits, other merges go on (unlike the revert of a regression, Behaviour 5), and the card says which changes depend on each other. The owner then holds the dependent changes too, or withdraws the hold; either one leads to a new card. A revert that fails its checks never lands. No publish card is sent, and `factory publish` refuses, for any commit that still contains a held change or one linked to a regression, until it is reverted or fixed, or the owner withdraws the hold or ignores the regression with a reason. "Broken or not as planned" is an unsafe call and returns that type to shadow; "changed my mind" does not.
6. **Publish.** The tap approves one exact commit. The card then shows `factory publish <repository>`, and the owner runs it. It checks out the approved commit in a clean folder and runs there the publish command that the profile names, with the owner's own sign-in. What it uploads was built from that commit in a sandbox with no key; the ledger holds the hash of the built files, and the command refuses files that do not match it, checked on a copy no agent can write. The publish command, every script and configuration file it runs, and the files they load are protected paths, so no change to them merges without the owner. It uses the newest approval only, and refuses a commit older than the last one published, so a publish never rolls the live site back. It refuses any other commit, so later merges cannot slip in. The approval is void, and the command refuses, once a change in the batch is held, reverted or linked to a regression; it reads the staging errors and main's CI again just before it starts. On success it records `release.published` with the commit; a tap alone never counts as published. The factory never holds a credential for the live site, and the owner confirms at onboarding that no agent can use one, recorded as `publish_access.confirmed` only with the owner's password, and asked again when the publish command or its sign-in changes. The sign-in is given for that one run and is never saved where an agent can read it. A repository without that confirmation has no release gate. While a repeated confirmation waits, the gate stays on, but nothing is published and autopilot merges are held; grants and counts are kept.
7. **After publishing.** `release.published` counts as a deploy: a new watch window starts, and the simulated user walks the live site's public pages without changing anything. The walk over every flow happens on staging.
8. **After a regression.** One confirmed regression returns the type to shadow, as elsewhere. It needs 10 new clean decisions and a fresh grant, with no waiting weeks.

## Behaviour

1. **One approval per issue.** For several lanes, one message covers all PRs, with what each does. When a UI check (R3) and a merge approval are due on the same commit, one card asks for both.
2. **Queue.** Approved PRs enter the factory's own serial merge queue in plan order. While a repository has one lane, GitHub's own rule that a branch must be up to date before merging is enough, and no queue is built. Each is tested merged onto the newest main (a merge group) before it lands, without changing the commit that was approved; a failure sends only that task back to Build.
3. **Destination guard.** The merge call binds the exact verified head (GitHub merge with expected SHA) and requires up-to-date branches or a merge queue; repositories without this are not eligible for autopilot. A check made by the factory before the call is not enough: GitHub itself must reject the merge if the base moved after verification. Branch protection must also forbid force-push and unauthorized bypass, take required checks only from approved app identities, dismiss stale approvals, require approval of the latest push, and treat skipped or neutral required checks as not passing. These settings are read again right before every merge; any drift makes the repository ineligible for autopilot until fixed.
4. **Docs and skills.** The PR includes user-guide, changelog and skill updates the spec required; the merge router checks they are present.
5. **One at a time.** Merges are serialized per repository; a second merge intent waits until the first is final (done, failed or cancelled; [part 11](11-ledger.md)). A reconciled merge is still open and waiting for the owner, so it keeps the queue blocked. Reverts follow the same path, with two exceptions: a revert goes ahead of every other merge, and an unresolved merge of an unrelated PR does not block it. If the revert of a regression does not apply cleanly, the factory never resolves the conflict itself: it holds all merges in that repository and pages the owner with the conflicting files.
6. **Reconcile.** After any merge, the factory reads GitHub to confirm what landed: merged head equals verified candidate, merge result tree equals what was verified. Anything else is recorded as externally modified and verified again.

## Outputs

`merge.eligible`, `merge.queued`, `automation.granted`, `grant.requested`, `grant.merge`, `merge.done` (head, tree, by whom), `merge.shadow` (what autopilot would have done), `merge.reconciled`, `release.ready` (commit and changes), `release.approved`, `release.held` (change and reason), `release.published`, `publish_access.confirmed`.

## Who does the work

Rules and scripts only.

## People

M2, M3 approvals and M5 shadow merges; behind a release gate, one card per batch. Urgent issues (P0, P1) notify at once; the rest go in the digest.

## Never

- Autopilot-merge a protected area, a manual type, a diff over the limit, or a change to the factory's own safety code (policy, verifier, permits, merge).
- Merge anything not re-tested on the newest main.
- Reuse a merge approval for a different commit.
- Merge on autopilot without an owner grant that is still active at the merge call.
- Publish to a live site, or hold a credential that can.

## Failure and recovery

Merge call outcome unknown (timeout): record as unknown, block duplicates, reconcile from GitHub before any retry. Re-test fails after update: only that task returns to Build.

## Dials

Automation ceiling per type and repository (manual or autopilot; the effective level and grants live in the ledger); diff limit (150 lines; 400 behind a release gate); the release gate per repository, its trial length and how often its card may come; protected paths; whether shadow results are shown to the person per merge or weekly.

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
| MG21 | Release gate; bug fixes on autopilot; a 176-line fix, nothing protected, second reviewer from another family accepts | Merges with no person; joins the next batch |
| MG22 | A 60-line fix deletes two assertions from an existing test the WorkSpec does not name | The weakened-test check rejects it; if the WorkSpec names the test, M2 asks the owner |
| MG23 | The general reviewer does not say whether a change collects personal data | M2: the owner is asked |
| MG24 | The owner holds one of six changes as broken; its revert is clean | The other five return in a new card; that type is back in shadow |
| MG25 | The held change's revert applies, but its checks on the newest main fail because a later change uses it | The whole batch waits; the card names both changes; nothing is published |
| MG26 | The owner approved commit A; three more changes merged; the owner runs the publish command | Commit A is published, or the command refuses; never the newer main |
| MG27 | The owner approved a batch but has not run the publish command | Not published; no watch window starts |
| MG28 | `.factory/policy.toml` sets `release_gate = true` | Refused as an unknown key |
| MG30 | The owner approved a batch on Tuesday; on Wednesday one of its changes is linked to a regression; on Friday the owner runs `factory publish` | Refused; a new card follows without that change |
| MG31 | The host file turns the gate on, but the profile lists a system that publishes on a push to the default branch | The gate stays off; the owner is told why |
| MG32 | A 90-line change adds `public/vendor/lib.js` | The reviewer names it as third-party code; M2 asks the owner |
| MG35 | A weekly card for commit A is open when an urgent card for the later commit B arrives; the owner publishes B and then taps A | A approves nothing; B stays live |
| MG36 | Maintenance earned its grant behind the gate; the profile then gains a system that publishes on a push to the default branch | The gate goes off, the grant ends, and maintenance is in shadow under the ordinary rules |
| MG37 | A held change could not be reverted; a week later a newer commit of `main` still contains it | No publish card; `factory publish` refuses |
| MG33 | A 20-line maintenance change edits a script that the publish command runs | M2: the owner is asked before the merge |
| MG34 | A repository with a new gate; the owner has merged 10 maintenance trial changes, each choice matched, CI stayed green and staging passed; nothing is published yet | Maintenance qualifies for a grant |
| MG29 | Release gate; a type has 10 correct calls in 9 days | It qualifies; the owner gets one card to grant it |

## Decisions

- **Release gate.** Where a merge publishes nothing, the owner approves each batch before it goes live, not each merge. Trial of 10 correct calls in a row with no minimum weeks, features included; limit of 400 lines with a second reviewer over 150; one bad change does not stop the others; the owner runs the publish command (owner, 2026-12-31).
- **What always asks.** Protected areas, safety code, third-party code, personal data and tracking, security fixes and weakened tests ask before the merge in every repository (owner, 2026-12-31). Spending, credentials, domains, app stores and real data are never the factory's to do.
- The factory's serial merge queue lands PRs once a repository has more than one lane. There is no hand-off to GitHub's native queue, which neither current repository can use (proposed 2026-12-22).
- **Authority.** The policy file sets each type's ceiling; the ledger records its effective level. Maintenance and reproduced bugs have an autopilot ceiling and start in shadow; features, vulnerabilities, security incidents and, for now, dependency patches stay manual and never enter shadow. Only an authenticated owner grant (`automation.granted`) moves a type in a repository to autopilot. Behind a [release gate](#release-gate), features have an autopilot ceiling too.
- **Qualification.** The first grant needs 4 local weeks in shadow, 10 qualifying decisions and zero unsafe calls (the factory would have merged a change the owner rejected). After a demotion, a fresh grant needs 2 fresh local weeks and 10 new clean decisions; nothing from before the regression carries over.
- **Counting.** A qualifying decision is one per distinct PR, on the exact candidate, for a change that would otherwise be eligible for autopilot, recorded before the owner's comparable outcome. Abstentions, cases the owner had to decide anyway, unresolved outcomes and duplicates earn nothing. An unsafe call resets the clean count.
- **Dependency patches.** Their ceiling is manual until the verifier can accept a lockfile change: such a change makes the evidence not comparable (BU9), so these PRs could never qualify (proposed 2026-12-22). The pooling rule below applies once the ceiling is raised.
- **Pooling.** Only dependency patches may count up to half the required decisions from the same owner's other repositories, under equivalent rules and the same evidence period; pooled decisions never offset an unsafe call.
- **Demotion.** A confirmed regression after an autopilot merge (watch W2, W3 or W4, or a later linked incident) at once records `automation.demoted`: the grant ends and queued autonomous merges of that type in that repository are held. A suspected, unconfirmed link holds them until the owner decides. A revert the policy or the owner explicitly authorized stays eligible, through the normal checks, protections and queue.
- Changes to the factory's own safety code (policy, verifier, permits, merge) always need the owner's review, whatever their type.
- Autopilot needs a strong readiness report; a weak repository gets a one-off onboarding run whose changes are proposed, never merged by the factory (owner, 2026-12-14).
