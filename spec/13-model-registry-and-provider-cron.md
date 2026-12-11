# 13 Model registry and provider cron

The registry knows which model may do which role right now; the provider cron keeps it current by checking health and quotas, discovering new free models, and testing them on real work in shadow before they are trusted.

## Responsibility

- **Owns:** the list of models and harness configurations, their tier and qualified roles, health, quotas and cost, data rules per provider, promotion and demotion, and shadow evaluation.
- **Does not own:** choosing which model builds a given task (build router), which reads from it.

## Registry entry

| Field | Meaning |
| --- | --- |
| `model`, `provider`, `harness` | Exact identity, including harness and configuration version |
| `tier` | free, cheap, mid or frontier |
| `roles` | Per role (builder, investigator, scope judge, reviewer, critic, planner): discovered, smoke, canary or production |
| `data_ceiling` | data classes it may receive, whether it trains on inputs, retention; all set in the policy file's data rules |
| `health` | Last check, error rate, rate-limit state |
| `quota` | Remaining requests or tokens, reset time |
| `cost` | Plan-window share or free-tier allowance each call uses, measured |
| `stats` | Pass rate, cost and time per task type, from shadow and real work |

## Tiers

Tiers are classes of capability, not vendors; which models fill them changes weekly and lives in the registry.

| Tier | Typical use | Data allowed |
| --- | --- | --- |
| Rules or script | Routing, mechanical changes, checks, merges | Everything |
| Free | Builder where tests are strong, locked-in tests, bot-comment fixes | Whatever the policy's data rules allow for that provider, including providers that train on inputs |
| Cheap | Triage investigation, fact gathering, scope judge, diagnosis | Per the policy's data rules |
| Mid | Spec interview and drafting, general review | Per the policy's data rules |
| Frontier | Planning multi-part work, risky or urgent builds, critique, security review | Per the policy's data rules; usually all classes including security |

## Promotion ladder per role

| Stage | Entry | What it may do |
| --- | --- | --- |
| Discovered | Found by the cron | Nothing |
| Smoke | Passes a fixed smoke suite in a sandbox | Shadow runs only |
| Canary | Shadow pass rate at least that of the current cheapest rung, over 20 tasks | Up to 10% of real tasks in that role |
| Production | Canary holds for 2 weeks with no escaped regression | Normal use |

Promotion is automatic only for roles where tests catch mistakes (builder, investigator). Reviewers, critics and planners need a person's approval, because their mistakes can slip past tests. Demotion is automatic on regression or failure-rate spikes.

## Provider cron

1. Every 5 minutes: health and quota per provider; mark rate-limited or down.
2. Daily: discover new free models from provider catalogs; add them as discovered.
3. Continuously: replay a small sample (about 5%) of completed real tasks on candidate models in sandboxes, judged by the same pinned checks. Shadow runs never touch the real task.
4. Weekly: report in the digest what was promoted, demoted, and what each tier cost.

## Plans, quota and onboarding

Spend is measured in plan windows, not money, and the factory aims to use 100% of every window.

| Provider | Kind | Window read from |
| --- | --- | --- |
| Anthropic | Subscription plan (session and weekly windows) | CodexBar CLI |
| OpenAI | Subscription plan (Codex windows) | CodexBar CLI |
| z.ai | Subscription plan (5-hour and weekly windows) | CodexBar CLI |
| OpenCode Go, OpenRouter, Kilo, NVIDIA NIM | Free or free-tier models | Provider APIs, or CodexBar where it supports them |

1. **Quota reading.** The CodexBar command-line tool runs on the factory host every 5 minutes and returns each window's remaining share and reset time as JSON; the registry records it per provider.
2. **Reserve.** 30% of each window is held for evidence-based P0 and P1 work until the window's last 20%.
3. **Soak.** Once 80% of a window has elapsed, unused quota (including the unused reserve) is offered to maintenance, P3 work and shadow evaluation, so nothing expires unused.
4. **Exhaustion.** A tier with no window left is skipped by the routers; work waits for the next reset or uses another allowed provider at the same tier.
5. **Onboarding.** A guided setup on the factory host installs and configures CodexBar for the plan accounts, collects free-provider keys into the credential broker, sets each provider's data rules in the policy file, and runs the smoke suite so new models start as discovered or smoke.

## Who does the work

Scripts; sandboxed models under test.

## People

Approving promotion for reviewer, critic and planner roles; the weekly model report.

## Never

- Send a task to a provider whose policy data rules do not allow that task's data class.
- Promote a model on a provider's claims or benchmarks alone.
- Let a shadow run push, comment or affect a real task.

## Failure and recovery

A provider failing health checks is removed from selection until it recovers; Maestro reroutes affected tasks. If no qualified model exists for a role and tier, the build router climbs to the next tier that has one.

## Dials

Shadow sample rate (up to 5%, paid from soak quota); canary share (10%); promotion thresholds; data rules per provider (policy file); roles requiring human promotion.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| MR1 | New free model discovered | Discovered; no real work |
| MR2 | Free model passes 20 shadow builds | Canary for builder, automatically |
| MR3 | Free model qualifies as reviewer in shadow | Waits for a person's approval |
| MR4 | Private repository task | Only providers whose policy allows the private class are eligible |
| MR5 | Provider returns 429 for 10 minutes | Marked rate-limited; tasks rerouted |

## Decisions

- First registry: Anthropic, OpenAI and z.ai plans; free models from OpenCode Go, OpenRouter, Kilo and NVIDIA NIM.
- Plan windows are tracked with CodexBar, with guided onboarding for CodexBar and the free providers.
- Free models, including those that train on inputs, are allowed wherever the policy's data rules allow them.
- Shadow evaluation runs mainly on soak quota, up to 5% of completed tasks.
