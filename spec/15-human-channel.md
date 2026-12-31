# 15 Human channel

The human channel is the only way the factory talks to people: every request is necessary, self-contained, batched, answerable in under a minute, and never repeated.

## Responsibility

- **Owns:** composing, deduplicating, batching, sending and tracking requests; parsing answers into decisions and grants; the daily digest; defaults after deadlines.
- **Does not own:** deciding when a person is needed. The routers decide; the channel delivers.

## Channels

Every message is one structured record (kind, issue, summary, context, recommendation, options, deadline, default). Swappable adapters render it for each channel, with buttons where the channel supports them and numbered replies where it does not. Adding a channel means adding an adapter; nothing else changes.

| Adapter | In | Out |
| --- | --- | --- |
| Telegram (Hermes), first | Requests, answers, commands | Every message kind |
| Slack, Zulip | Same as Telegram | Same as Telegram |
| Email | Requests and parsed replies | Digest, status, approvals, pages |
| GitHub | Issues, labels, comments | The permanent record of every request and answer; always on |

## Roles and what they see

| Role | Can do | Receives | Approvals now | Can be granted later |
| --- | --- | --- | --- | --- |
| Owner | Everything, including policy PRs | Pages, every approval, regressions, Maestro summaries, model promotions, digest | All | Not applicable |
| Product manager | File requests; answer spec questions on their requests | Questions and status on their issues; feature plans | None | Feature spec approval, QA, accepting cron ideas |
| Maintainer or reviewer | File issues; comment on reviews | Disputes and regressions in their repositories | None | Merge approval in their repositories, settling review disputes |
| Community reporter | File bugs and ideas through GitHub or chat | Status of their own items only: accepted, fixed, released | None | Nothing |

People and their routing live in the host file on the factory machine, never in a repository, because they hold contacts and quiet hours ([part 12](12-policy-file.md#where-settings-live)): each person's roles, repositories, channels per message kind (page, approval, question, QA, status, digest), quiet hours and language. Grants of approval rights to roles are dials in the policy file. Community reporters never see security items or other people's issues.

## Request kinds

| Kind | From | Reply shape |
| --- | --- | --- |
| Page | C1 security incident; security track SE1 and SE5; a P0 set by a person | Acknowledge, then free text |
| Questions | Spec S1, S3 | Numbered answers; one tap accepts all recommendations |
| Spec approval | Spec S5, features and manual types | Approve, read, or comment |
| QA checklist | Review R3 | All good, or report a problem with a note |
| Merge approval | Merge M2, M3; shadow merges (M5) | Approve, show change, hold |
| Ready to publish | A batch behind a release gate ([part 09](09-merge-router-and-queue.md#release-gate)) | Approve all, or hold one with a reason |
| Dispute | Review R6 | Pick a position, or reply |
| Repository approval | Onboarding: profile and fork-safety ([parts 17](17-execution-environment.md) and [18](18-repository-profile-and-context.md)) | Approve, or edit first |
| Regression | Watch W2, W4 | Merge revert, investigate, ignore with reason |
| Maestro summary | Maestro rung 6 | Pick an option or reply |
| Budget increase | Issue budget used up (D6, B7) | Raise it by an amount, or stop |
| Autopilot grant | A type qualifies in a repository ([part 09](09-merge-router-and-queue.md)) | Grant, or keep in shadow |
| Model promotion | Registry: the first roster of any role or variant, or a new one after a full demotion, and every promotion except builder and investigator | Approve, or keep it where it is |
| Role change | A role PR that passed its check, or a rollback | Merge or hold |

## When the factory calls a person

| Moment | Why it is yours | Urgency |
| --- | --- | --- |
| Security incident or leaked secret (C1, SE1, SE5) | Breach response needs a person now | Page immediately |
| Open product decision or preference (S1, S3) | Only you know intent and taste | Next digest, or now if it blocks a P1 |
| Feature spec approval (S5, features and manual types) | Commits the team to building it | Next digest |
| UI change QA (R3) | Look and feel needs human eyes | Next digest |
| A batch is ready to publish ([part 09](09-merge-router-and-queue.md#release-gate)) | You decide what visitors see | At most weekly; at once for P0, P1 and the revert of a published change |
| Merge in a protected area or of a manual type (M2, M3) | Policy reserves it | Immediately for P0 and P1, else digest |
| Merge of a type still in shadow (M5) | You merge while autopilot is being earned | Next digest |
| Review dispute evidence cannot settle (R6) | Both positions are reasonable; you decide | Next digest, or now if it blocks a P1 |
| New repository profile and fork-safety result (parts 17, 18) | Nothing runs on a repository until you approve | Next digest |
| External effect whose outcome stays unclear: approve or decline a second resend, or check by hand after the read window ([part 11](11-ledger.md)) | GitHub could not settle it | Immediately for a merge or a P0 and P1, else digest |
| Reconfirm the factory fork's settings or the connected systems ([part 17](17-execution-environment.md)) | The factory cannot read them | Only after a relevant change or a failed drift review |
| Repository settings change that weakens a protection or changes what counts as proof ([part 12](12-policy-file.md#where-settings-live)) | It could let bad work pass unseen | Next digest, or now if it blocks the repository |
| Regression after merge (W2, W4) | Revert is prepared; you confirm the follow-up | Immediately |
| Maestro's last rung | Automatic recovery is exhausted | Per priority |
| Issue budget used up (D6, B7) | Only you decide to spend more | Immediately for evidence-based P1, else digest |
| Promoting a model to an unchecked role | Mistakes could slip past tests | Weekly |

## The approval card

> **Not built yet.** It waits for the ten guia-la issues ([development plan](../docs/development-plan.md)). Until then the factory posts its card on GitHub, without pictures, link or buttons.

Every merge and publish approval is one card that can be judged on a phone in under a minute. It holds, in this order:

1. **Recommendation** in one sentence, and why this needs the owner.
2. **What changes** for a person who uses the product, in plain words.
3. **Proof:** for a bug, which test failed before and passes now; for a feature, its acceptance tests; for a migration, the check its spec names; for maintenance, that behaviour did not change. Then the result of the whole suite and what the reviewers found.
4. **Look:** screenshots of each changed screen, before and after, and a short video when steps or movement changed.
5. **Try it:** a link to a preview or to staging that serves this exact commit, with the steps to try. When there is none, the card says so and why.
6. **Check yourself:** what the factory could not check. Never left out: "nothing" is written when it is nothing.
7. **Undo:** how to take it back.
8. **Buttons:** Approve, and Hold with "broken or not as planned" or "changed my mind".

A publish card has 2 to 5 for each change in the batch. A card is sent only when its proof is complete for the exact commit. A new commit on the pull request voids a merge card, and the old buttons then do nothing. A publish card stays about its own commit when `main` moves, and is void when a change in its batch is held, reverted or linked to a regression.

**A tap is an approval** once the ledger records it as `decision.recorded`. The adapter accepts it only from the owner's Telegram account id, from a button made for one exact commit that works once. No sandbox or coding agent may read the bot's credential, which can send cards but cannot tap for the owner. A tap never accepts a settings change that needs the password ([part 12](12-policy-file.md#where-settings-live)).

## Message rules

1. **Self-contained:** what the issue is, why it matters now, what the factory already did, what is needed. Readable without opening anything.
2. **Plain words:** every code or label is explained on first use, for example "high priority (P1: users are affected now)".
3. **Recommendation first**, then one-tap options; free text always accepted.
4. **One message per issue per moment;** questions batched and numbered.
5. **Never repeated:** before sending, the channel checks recorded decisions; a semantically identical question is answered from the ledger. A voided decision never answers a new question.
6. **Deadlines and defaults:** low-stakes questions say what happens if unanswered and when; blocking questions say what is waiting.

## Backpressure

When decisions pile up, waiting gets worse: PRs go stale as main moves, re-tests and re-reviews cost quota, and a wall of requests gets rushed approvals.

1. Before a question goes to the owner, the cheapest qualified senior reviewer checks it once per candidate and question, charged to the issue's budget and repeated only on material new evidence; it may settle a blocker only through evidence, never delays an urgent notification, and leaves a short summary and a recommendation. The check is optional: it is skipped when the issue has no budget left or no permitted qualified senior exists, and it is never a prerequisite for asking the owner, including for a budget increase.
2. Items that wait only because reviewers disagreed or were unsure may be settled by the stronger reviewers.
3. Hard owner gates still wait: feature specs, UI QA, protected or manual-type merges, batches ready to publish. No model approves on a person's behalf.
4. At 5 distinct unresolved owner decisions across all repositories (policy dial), asks not yet delivered included, new work that will need the owner is deferred before it spends anything (D7, [part 03](03-issue-pool-and-dispatcher.md)) and resumes automatically below 5. Work that needs no owner decision, evidence-based P0 and P1 and security incidents continue. The same limit stops the model registry from starting evaluations or role proposals that would need the owner ([part 13](13-model-registry-and-provider-cron.md)).

## Behaviour

1. Urgent kinds (pages, P0 and P1 approvals, regressions) send at once; the rest queue for the digest at 09:00 local.
2. Quiet hours hold non-urgent messages.
3. Answers are parsed into `decision.recorded` or a grant bound to exact revisions; ambiguous answers get one clarifying follow-up.
4. Only authorized people can grant; who may approve what is in the policy file. Only the authenticated owner grants autopilot for a type (`automation.granted`).

## Command line

The `factory` command line is the operator's direct way in. It works without Hermes, and `stop` works without the running daemon. Every verb that changes state goes through the same single writer and audit path as the daemon.

| Verb | Does |
| --- | --- |
| `factory setup`, `factory discover` | Guided onboarding; propose registry and repository entries for review |
| `factory confirm settings <repository>` | Accept the settings changes that wait for the owner, with the owner's password ([part 12](12-policy-file.md#where-settings-live)) |
| `factory observe [source]` | Refresh readings (quota, health, catalogs) |
| `factory triage <issue>`, `factory route <task>`, `factory run <task>` | Run one station for one item, under the same rules and permits |
| `factory plan <issue\|task\|effect> [--estimate-only]` | Read only: show the next actions, the chosen entry, reservations, effect intents and blockers with reason codes |
| `factory tick`, `factory daemon` | Run one decision cycle, or run continuously |
| `factory status`, `factory doctor` | Health: baseline checks on main, harness and sandbox qualification, stale claims, unknown effects, export lag, each with an explicit clean or unknown result |
| `factory stop`, `factory resume` | Emergency stop and resume (below) |
| `factory reconcile`, `factory rebuild` | Reconcile unknown effects with their destinations; rebuild state files from the ledger |
| `factory migrate <capability> <shadow\|active\|rollback>` | Move one responsibility between the old and new implementation ([milestones](milestones.md)) |
| `factory release rollback <version>` | Restore the previous factory release; the ledger is untouched |
| `factory publish <repository>` | Behind a release gate, run by the owner: publish the approved commit and no other ([part 09](09-merge-router-and-queue.md#release-gate)) |
| `factory ui` | Serve the views over loopback |

**Output.** Standard output carries one JSON envelope with `ok`, `settled`, the exit namespace and the result (run id, attempt id, sequence, evidence hash, tokens, plan share used, model, what it is blocked on, anything unknown); diagnostics go to standard error. `ok` and `settled` are separate, and an unknown outcome never maps to success or to not started.

| Verbs | Exit codes |
| --- | --- |
| `status`, `doctor` | 0 healthy, 1 runtime unavailable or duplicate owner, 2 degraded component, 3 setup required |
| `plan` | 0 nothing to do, 2 actions pending, 1 error or blocked |
| All other verbs | 0 done, 1 could not start, 2 incomplete or unchecked, 3 policy or resource limit, 4 required input missing |

**Stop and resume.** `factory stop` atomically marks the factory stopped, blocks new model calls, launches and external effects, revokes permits and broker grants, and ends every tracked worker and verifier sandbox. If the daemon does not answer, the CLI stops the service, revokes the broker's grants, takes the ledger lock itself and records the same stop. Effects already sent are reconciled, not assumed cancelled. `factory resume` allows new work; held effects stay held until each is rechecked.

**Decisions are typed.** An answer or approval from any channel or the CLI is recorded with who gave it, when, and the exact revision or commit it applies to. A duplicate, stale or mismatched answer is refused visibly. Receiving a message never grants authority by itself.

## Outputs

`ask.sent`, `ask.deduplicated`, `answer.received`, `decision.recorded`, `grant.*`, `default.applied`, `digest.sent`.

## Who does the work

Templates and rules; a cheap model may draft the plain-language summary, which is checked against required fields before sending.

## Never

- Send a request without context, or with unexplained jargon.
- Ask something a recorded decision or the code already answers.
- Treat a chat message as approval unless it comes from an authorized person and matches a pending request.

## Failure and recovery

A channel unavailable: the message goes to the person's next configured channel, and always to GitHub. Pages go to every channel the owner has until acknowledged. No answer: reminders at the deadline, then the default (low-stakes) or the digest (blocking).

## Dials

Digest time (one digest, 09:00 local); quiet hours per person; urgency per kind; default deadline (48 hours); approval rights per role; channels per person and kind.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| HC1 | Two spec questions for one issue | One message, numbered, with recommendations |
| HC2 | Same question asked last month | Answered from the ledger, not sent |
| HC3 | Merge approval drafted with "P1" only | Rejected by the template check until explained |
| HC4 | Unauthorized user replies "approve" | Ignored and recorded |
| HC5 | Low-stakes question unanswered 48 hours | Default applied and reported in the digest |
| HC6 | `factory stop` while the daemon is hung | Stop recorded, sandboxes ended, grants revoked |
| HC7 | `factory resume` with a merge intent held | Merge stays held until rechecked |
| HC8 | Approval given for a commit that is no longer the candidate | Refused visibly; a new approval is requested |
| HC9 | 5 owner decisions pending; a new feature reaches spec approval | Feature parks before spec; autopilot maintenance keeps running |
| HC10 | Merge waits only because two reviewers disagreed | One pre-check by the cheapest qualified senior, charged to the issue; the owner sees it only if evidence does not settle it; not repeated without new evidence |
| HC11 | Owner answers a question in a way that can be read two ways | One follow-up with a summary to confirm; workers get only the confirmed summary |
| HC12 | Owner answers "yes", picks an option, or gives a clear value | Recorded as given, with no confirmation step; workers get the question and the answer word for word |
| HC13 | The owner taps Approve on a card whose commit has been replaced | Nothing is approved; a card for the new commit follows when its proof is complete |
| HC14 | Someone else in the chat taps Approve, or a coding agent calls the adapter with the owner's name | Refused and recorded |
| HC15 | A UI change has no preview link, because the upload failed | The card is not sent as complete; the factory retries, then says there is no link and why |

## Decisions

- Channels are swappable adapters with per-person routing; Telegram is first, Slack, Zulip and email follow.
- One daily digest across all repositories.
- Four roles: owner, product manager, maintainer or reviewer, community reporter. Only the owner approves for now.
- Pages go to every owner channel, loudly, until acknowledged.
- Owner answers reach workers word for word. Only an ambiguous answer is turned into a summary, and the owner confirms that one; an unconfirmed rewording never reaches a worker (owner, 2026-12-22), replacing the 2026-12-14 rule that confirmed every answer.
- Until a second person joins, only the owner role and the GitHub and Telegram adapters are built (proposed 2026-12-22).
- Until a second person joins, the owner has one Hermes profile per project, `factory-owner`, for product and maintainer work together; only one project for now (owner, 2026-12-30).
- Until the ledger records Telegram answers as `decision.recorded`, a Telegram tap or message answers questions but approves nothing; a request that needs an approval shows the exact text to post on GitHub, not an Approve button; for a repository's settings it shows the `factory confirm settings` command instead. The owner approves on GitHub: a label on an issue lets work on it start and approves no commit, and a change is approved by merging it or, except on a pull request the factory opened, by a comment naming its exact commit; there the factory takes an owner's comment as feedback to work on. `factory confirm` covers only the fork's settings, the connected systems, a repository's settings and the publish access of a release gate; the last two also need the owner's password ([part 12](12-policy-file.md#where-settings-live)). Agents share the owner's GitHub account for now, so these show what was done, not who did it, and no automatic merge (M6) or autopilot grant may rest on them; an agent never posts an approval or applies an approving label on its own (owner, 2026-12-30).
- A tap in Telegram by the owner approves the exact commit on the card, once the ledger records it; every approval is one card with proof, pictures and a link to try (owner, 2026-12-31).
