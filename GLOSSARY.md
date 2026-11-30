# Glossary

Every model, tool, and module the factory uses, in plain language. When a name appears in
the spec or the diagram, it is defined here. No acronyms.

## Models

| Name | What it is | Where the factory uses it |
|---|---|---|
| **clairic** | Cloudflare System-One *extraction* model. Reads text or images and returns typed fields (text, number, date, list, estimate, forecast) with a confidence for each — no prose. | Intake: pulls severity, component, error class, and affected files out of a GitHub issue, Sentry event, or maintenance log. |
| **clef** | Cloudflare 27B *decision* model. Answers typed questions — yes/no (`noul`), pick-one (`choice`), weighted rating (`score`) — with a probability for each option. | Intake: decides size (small/medium/large), route, and risk from clairic's fields. **Not a reviewer.** |
| **free routes** | Model routes published at zero price (OpenRouter `:free`, OpenCode Zen, Ollama, Token Harbor). | Build: the default place a small task starts. |
| **sol** | `gpt-6.2-sol` via Codex — first senior reviewer. | Review ladder, rung 1. |
| **opus** | Anthropic Opus — senior escalation reviewer. | Review ladder, rung 2. |
| **fable** | Deeper senior review model. | Review ladder, rung 3. |
| **astra** | Final senior review model. | Review ladder, rung 4. |
| **specialized services** | Purpose-built reviewers (below). | Review ladder, last resort. |
| **EGM** | Elephant-Goldfish Model — the spec-creation method the Spec creator uses to turn an issue into a specification. | Spec creator (stage 2). |

## Tools and services

| Name | What it is | Role |
|---|---|---|
| **free-models** | `~/.local/bin/free-models` — builds a live shortlist of strong free routes (free feeds + Artificial Analysis + models.dev). | Route discovery: which free routes are actually strong. |
| **model-state** | `agent-harnesses/scripts/model-state.py` — role eligibility and freshness, refreshed twice daily. | Router: which harness can run which route, and how fresh. |
| **codexbar** | Per-provider usage and quota pace. | Router: available capacity and headroom. |
| **open-code-review** | Alibaba's review tool: deterministic pipeline + agent, ~1/9 the tokens of a general agent, line-level comments. | Review ladder, rung 0 (automated first pass). |
| **OhMyBug** | Cloud bug-hunting service; `$0` if clean, top bug recall on ReviewBench. | Review ladder, specialist last resort. |
| **Sentry** | Error and performance monitoring. | Intake: a source of proposed issues. |
| **GitHub** | Issue tracker and pull-request host. | Intake source and merge destination. |

## Factory modules

| Module | Owns |
|---|---|
| **Intake** | Authorizes the exact issue revision; runs clairic + clef; sizes and routes. |
| **Spec creator (EGM)** | Turns an authorized issue into one small pull request and its spec, using EGM (Elephant-Goldfish). |
| **Router** | Picks the cheapest qualified model that clears the role's eval; escalates only if needed; waits if none qualify. |
| **Sandbox** | Runs the build in isolation — worktree, throwaway home, time and memory caps, no host credentials. |
| **Verifier** | Runs the repository's checks on the exact candidate. |
| **Review** | Independent model review, starting at the rung the risk requires. |
| **Effects** | Reconciles the GitHub merge and confirms what landed. |
| **Reflection** | Updates AGENTS.md and skills (context), improves documentation, and cleans up worktrees and sandboxes. |
| **Observe** | Publishes the cost and quality scorecard that feeds route health and the eval map. |
| **Dashboard** | Shows what is waiting, who owns the next action, and cost per accepted change. |

## Operating rules

- **Cheapest first, escalate only if needed.** The router takes the cheapest model that clears
  the role's evaluation and risk bar, and escalates to a stronger one only when the cheaper
  one cannot establish acceptance.
- **Auto-merge by default.** A change merges itself once every required reviewer passes with no
  drift from spec. The human merge gate is rare — only for unresolved ambiguity, extreme risk,
  or a base-moving change.
- **Never downgrade to hide a failure.** If no qualified model is free, the work waits; it does
  not settle for a weaker one.
- **Evidence binds to the exact commit.** Checks and review carry the head SHA; any change to
  the candidate resets both.
- **One repair pass, then escalate or park.** No unbounded retry.