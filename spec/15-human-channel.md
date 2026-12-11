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

People and their routing live in the factory repository (`people.toml`): each person's roles, repositories, channels per message kind (page, approval, question, QA, status, digest), quiet hours and language. Grants of approval rights to roles are dials in the policy file. Community reporters never see security items or other people's issues.

## Request kinds

| Kind | From | Reply shape |
| --- | --- | --- |
| Page | C1 security incident, P0 outage | Acknowledge, then free text |
| Questions | Spec S1, S3 | Numbered answers; one tap accepts all recommendations |
| Spec approval | Spec S5 and manual types | Approve, read, or comment |
| QA checklist | Review R3 | All good, or report a problem with a note |
| Merge approval | Merge M2, M3 | Approve, show change, hold |
| Regression | Watch W2, W4 | Merge revert, investigate, ignore with reason |
| Maestro summary | Maestro rung 6 | Pick an option or reply |
| Model promotion | Registry, unchecked roles | Approve or keep in canary |

## When the factory calls a person

| Moment | Why it is yours | Urgency |
| --- | --- | --- |
| Security incident (C1) | Breach response needs a person now | Page immediately |
| Open product decision or preference (S1, S3) | Only you know intent and taste | Next digest, or now if it blocks a P1 |
| Feature spec approval (S5, manual types) | Commits the team to building it | Next digest |
| UI change QA (R3) | Look and feel needs human eyes | Next digest |
| Merge in a protected area or of a manual type (M2, M3) | Policy reserves it | Immediately for P0 and P1, else digest |
| Regression after merge (W2) | Revert is prepared; you confirm the follow-up | Immediately |
| Maestro's last rung | Automatic recovery is exhausted | Per priority |
| Promoting a model to an unchecked role | Mistakes could slip past tests | Weekly |

## Message rules

1. **Self-contained:** what the issue is, why it matters now, what the factory already did, what is needed. Readable without opening anything.
2. **Plain words:** every code or label is explained on first use, for example "high priority (P1: users are affected now)".
3. **Recommendation first**, then one-tap options; free text always accepted.
4. **One message per issue per moment;** questions batched and numbered.
5. **Never repeated:** before sending, the channel checks recorded decisions; a semantically identical question is answered from the ledger.
6. **Deadlines and defaults:** low-stakes questions say what happens if unanswered and when; blocking questions say what is waiting.

## Behaviour

1. Urgent kinds (pages, P0 and P1 approvals, regressions) send at once; the rest queue for the digest at 09:00 local.
2. Quiet hours hold non-urgent messages.
3. Answers are parsed into `decision.recorded` or a grant bound to exact revisions; ambiguous answers get one clarifying follow-up.
4. Only authorized people can grant; who may approve what is in the policy file.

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

## Decisions

- Channels are swappable adapters with per-person routing; Telegram is first, Slack, Zulip and email follow.
- One daily digest across all repositories.
- Four roles: owner, product manager, maintainer or reviewer, community reporter. Only the owner approves for now.
- Pages go to every owner channel, loudly, until acknowledged.
