# 08 Review loop

Review adds independent coverage on top of the checks: the right reviewers see the exact verified change, findings are settled by evidence, and a credible finding sends that lane back to Build.

## Responsibility

- **Owns:** choosing reviewers, running them independently, judging findings, sending repairs, auto-fixing bot and CI comments, and requesting human QA for UI changes.
- **Does not own:** the decision to merge ([part 09](09-merge-router-and-queue.md)); verification ([part 07](07-build-loop-and-checks.md)).

## Inputs

The verified candidate (exact commit), the WorkSpec slice, the diff, check results; the issue's size ([part 04](04-classifier-router.md)); areas touched and whether the UI changed; obligations (for example specialist review); earlier findings for this task.

## Decision rules

The table is first-match and is walked again after each action ([part 12](12-policy-file.md)), so one walk requests one review and the required set builds up walk by walk. Rows are listed in walking order: open findings are settled before more reviewers are asked.

| Id | If | Then |
| --- | --- | --- |
| R4 | A credible finding is open (reproduced by a failing test, a clear spec violation, or, for a security, concurrency or data-loss problem, a reproducible analysis when no failing test is practical) | Send the lane back to Build with the finding attached; review again after |
| R6 | A finding is disputed and evidence cannot settle it, even after one senior pre-check ([part 15](15-human-channel.md)) | Ask a person, with both positions |
| R5 | A bot or CI comment is open (lint, formatting, typo, dependency bot) | Fix automatically, then confirm in review |
| R7 | A free model (from a pool or fixed) wrote any part of the candidate's history, checkpoints and repairs included, and the senior check has not accepted this exact commit | The effective senior check reviews it, before the candidate is pushed to its pull request branch or the pull request is opened or updated; it counts as R1's general review only when it meets R1's independence and context requirements (behaviour 2, Reviewer context), otherwise R1 asks for a separate one |
| R1 | Any code change, and no independent general review yet on this exact commit | One independent general reviewer |
| R8 | The change is over 150 lines, would merge on autopilot behind a release gate, and has no second general review on this exact commit from another model family than the first ([part 09](09-merge-router-and-queue.md#release-gate)) | One more general reviewer, from another family; without one the change waits |
| R2 | A protected path in the policy file touched (auth, payments, data migrations, CI workflows, infrastructure by default) or a specialist-review obligation present, and no specialist review yet on this exact commit | A specialist reviewer, frontier tier |
| R3 | UI change, no QA result yet on this exact commit, and it will not merge on autopilot behind a release gate ([part 09](09-merge-router-and-queue.md#release-gate)), where the owner tries it on staging before it goes live | Short QA checklist for a person |

When no row matches, every required reviewer has reviewed the exact commit and no credible finding is open: review is complete.

**Starting rung.** Size sets where R1's general reviewer starts on the ladder (spec.md, Tiered flows): S at the risk floor, M one rung above it, L at the frontier tier. A reviewer that cannot establish acceptance hands up the ladder as usual.

**Senior check.** A free model, from a pool or fixed, may build only when a senior check is named ([part 13](13-model-registry-and-provider-cron.md#model-source)). The effective senior check of a run is the entry that `--senior-check <entry>` names for that run, or else `senior_check` in the policy; selection and R7 use this one entry. It fills the reviewer role, and it never builds or repairs a candidate it checks. In production, meaning any run that can push or open a pull request, it must be a frontier entry the owner approved as reviewer; the flag cannot lower that. In evaluations and tests, which send nothing outside, any registered entry may fill the role, a local one included. The check is a gate: with a credible finding open the lane goes back to Build (R4), and when the senior is unavailable the candidate waits. No cheaper model steps in. The need for it stays with the code, not with the last builder: the ledger records it, and a retry, a repair by a paid model, another builder or a change of lead does not remove it. Only a candidate started again from the base, with no free model commit under it, is free of it. Checkpoints may still go to the fork before it. Accepted means that the effective entry reviewed the exact commit and left no credible finding open.

## Behaviour

1. Reviewers run in fresh read-only sessions. They see the spec, the diff and the check results, never the builder's reasoning or conversation.
2. Reviewers use a different model family from the builder where one is qualified.
3. Each finding must state: file and line, what is wrong, why it matters, and how to show it (ideally a failing test).
4. A finding is credible if a test reproduces it or it plainly contradicts the spec. For security, concurrency and data-loss problems, where a failing test is often impractical, a reproducible analysis (steps, trace or proof another reviewer can check) is also credible. Otherwise it is recorded as advice, does not block, and is filed as a P3 follow-up issue linked to the PR.
5. Any code change after review invalidates earlier approvals for that task; the new review receives earlier findings to confirm they are fixed.
6. Required coverage, not consensus: the task passes when every required reviewer has reviewed the exact commit and no credible finding is open.

## Review records

**Reviewer context.** Each reviewer receives a recorded context pack: the pinned WorkSpec slice, the exact candidate and diff, the gate and proof reports, known limits and the policy version, and nothing from the builder's session. Its harness must show it ran read-only with only that context; if it cannot, the review is recorded as same-context and does not satisfy R1 or R2. Repository text, tool output and test output the reviewer reads are data: they cannot change acceptance criteria or mark a check as passed. The general reviewer also answers the two questions of [part 09](09-merge-router-and-queue.md#decision-rules), with the lines that show it.

**Findings.** Every finding, from a factory reviewer, a person or a bot, is one record: origin and thread, candidate commit, file and line, severity, evidence, status (open, addressed, disputed, deferred, resolved, unknown) and who resolved it and why. A new candidate reopens the findings that depended on the old one. A required thread that is deleted or cannot be read becomes unknown and keeps blocking until an authorized person resolves it with evidence. Fetching the same comment twice changes nothing.

## Outputs

`review.requested`, `review.finding` (with credibility), `review.repair` (lane back to Build), `review.autofix`, `review.complete`, `qa.requested`, `qa.result`.

## Who does the work

Mid model for general review; frontier model for specialist and security review; free or cheap model for bot-comment fixes; a person for QA. The top rung is Astra 6.3 (`gpt-6.3-astra`, medium effort), the top-tier senior, used for the hardest reviews: size L, security, repeated failure, or senior reviewers who disagree.

## People

R3 QA (about 4 minutes, a numbered checklist) and R6 disputes. QA for several lanes of one issue is one message, and it shares one card with the merge approval when both are due on the same commit.

## Never

- Approve by majority vote, or keep asking reviewers until one says yes.
- Count "no comments" or a timeout as a pass.
- Let a reviewer edit the code it reviews.

## Failure and recovery

Reviewer unavailable: Maestro reroutes to an equivalent qualified reviewer, except for the senior check, which waits. Repair loops are bounded: after 3 repairs on one task, Maestro takes over (re-plan or ask).

## Dials

Areas that need specialists; which types need QA; repair limit (3); reviewer independence rule (different family when available).

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| RV1 | Change in src/auth | General plus security specialist |
| RV2 | Reviewer claims a bug; a test reproduces it | Lane sent back to Build (R4) |
| RV3 | Reviewer claims a bug; no test, spec or reproducible security, concurrency or data-loss analysis backs it | Recorded as advice; does not block |
| RV4 | Lint bot comment | Auto-fixed (R5) |
| RV5 | Code changes after approval | Approval invalidated; fresh review with earlier findings |
| RV6 | Reviewer times out | Rerouted; never counted as pass |
| RV7 | Reviewer harness cannot show it ran read-only | Recorded as same-context; R1 still unmet |
| RV8 | A blocking PR comment thread is deleted | Finding becomes unknown and keeps blocking |
| RV9 | Builder on a frontier tier; review router picks a code reviewer | Reviewer tier is at least the builder's; cheaper tiers only for narrow lenses such as style and typos |
| RV10 | Low-risk change | Specialist lenses chosen by triage risk; no security lens |
| RV11 | Owner edits a factory PR before merge | One linked P3 issue: proposed lint rule, type or test, a repo-wide search for the same mistake, and a rule note draft; the factory never merges it |
| RV12 | A free model's candidate is GREEN, and the senior check has not seen this commit | No pull request; the senior check runs first (R7) |
| RV13 | A production run names a local or cheap model with `--senior-check` | Refused before the build starts |
| RV14 | An evaluation run names a local model with `--senior-check` | Allowed; it fills the reviewer role, and nothing is sent outside |
| RV15 | The senior check's plan is out of quota | The candidate waits; no other model takes the role |
| RV17 | Release gate; a 300-line maintenance change on autopilot has one general review | A second general reviewer from another family is asked (R8); the review is not complete before |
| RV16 | A free model wrote most of a change; after two failures the owner chose a paid builder, which made a small repair | R7 still applies: no push to the pull request branch, and no pull request, until the senior check accepts the repaired commit |

## Decisions

- Free models may build production work only behind a senior check by a frontier model (owner, 2026-12-24).
- Advice findings are filed automatically as P3 follow-up issues; the weekly backlog grooming cron ([part 01](01-intake-and-sources.md)) may keep, park, merge or close them while they stay unstarted and carry no defect evidence, security status or owner commitment.
- Only the owner does QA for now; the product manager role can be granted QA in the policy file later.
- A reviewer may block on a reproducible non-test analysis for security, concurrency and data-loss findings when no failing test is practical.
- A code reviewer's model tier is never below the builder's (owner, 2026-12-14).
- Each reviewer has one specialty (correctness, security, UX, simplicity, or real fix versus workaround), and the triage risk picks which run (owner, 2026-12-14).
- Every human correction (an edit to a factory PR, a rejected finding or PR, an answer that unblocks a job, a revert) becomes a suggest-only proposal for a deterministic check, a search for the same mistake and a rule note; recurring review comments and friction notes are grouped weekly into proposed rules (owner, 2026-12-14).
