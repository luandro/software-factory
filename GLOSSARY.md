# Glossary

Every model, tool, and module the factory uses, in plain language. When a name appears in
the spec or the diagram, it is defined here. No acronyms.

## Models

| Name | What it is | Where the factory uses it |
|---|---|---|
| **clairic** | Cloudflare System-One *extraction* model. Reads text or images and returns typed fields (text, number, date, list, estimate, forecast) with a confidence for each — no prose. | Intake: pulls severity, component, error class, and affected files out of a GitHub issue, Sentry event, or maintenance log. |
| **clef** | Cloudflare 27B *decision* model. Answers typed questions — yes/no (`noul`), pick-one (`choice`), weighted rating (`score`) — with a probability for each option. | Intake: answers narrow typed questions about size and risk from clairic's fields; written rules decide type, priority and size. **Not a reviewer.** |
| **free routes** | Model routes published at zero price (OpenRouter `:free`, OpenCode Zen, Ollama, Token Harbor). | Build: the default place a small task starts. |
| **sol** | `gpt-6.2-sol` via Codex — first senior reviewer. | Review ladder, rung 1. |
| **opus** | Anthropic Opus — senior escalation reviewer. | Review ladder, rung 2. |
| **fable** | Deeper senior review model. | Review ladder, rung 3. |
| **astra** | Astra 6.3 (`gpt-6.3-astra`, medium effort): the top-tier senior model, reserved for the hardest work (size L, security, repeated failure, senior disagreement). | Review ladder, rung 4, the top; top of the frontier tier. |
| **specialized services** | Purpose-built reviewers (below). | Review ladder, last resort. |
| **EGM** | Elephant-Goldfish Model — the spec-creation method the Spec creator uses to turn an issue into a specification. | Spec creator (stage 2). |

## Tools and services

| Name | What it is | Role |
|---|---|---|
| **free-models** | `~/.local/bin/free-models` — builds a live shortlist of strong free routes (free feeds + Artificial Analysis + models.dev). | Route discovery: which free routes are actually strong. |
| **Model source** | A separate program that writes a versioned file of facts about free models. The factory reads the file, never runs the program, and decides which model builds ([part 13](spec/13-model-registry-and-provider-cron.md#model-source)). | Where the free builder pool comes from. |
| **model-state** | `agent-harnesses/scripts/model-state.py` — role eligibility and freshness, refreshed twice daily. | Router: which harness can run which route, and how fresh. |
| **Freehand** | Microsoft's minimal agent harness: one `bash` tool, a short descriptive prompt, model-managed context. | Preferred harness for frontier-tier registry entries; runs only inside the attempt sandbox. |
| **codexbar** | Per-provider usage and quota pace. | Router: available capacity and headroom. |
| **open-code-review** | Alibaba's review tool: deterministic pipeline + agent, ~1/9 the tokens of a general agent, line-level comments. | Review ladder, rung 0 (automated first pass). |
| **OhMyBug** | Cloud bug-hunting service; `$0` if clean, top bug recall on ReviewBench. | Review ladder, specialist last resort. |
| **Sentry** | Error and performance monitoring. | Intake: a source of proposed issues. |
| **GitHub** | Issue tracker and pull-request host. | Intake source and merge destination. |

## Factory modules

| Module | Owns |
|---|---|
| **Intake and triage** | Authorizes the exact issue revision; triage turns machine signals into issues only with evidence; clairic + clef gather facts and rules set type, priority and size. |
| **Spec creator (EGM)** | Turns an authorized issue into one small pull request and its spec, using EGM (Elephant-Goldfish). |
| **Planner and router** | Splits work into tasks, one lane each; picks the cheapest qualified model; climbs on real failure; waits if none qualify. |
| **Sandbox** | Runs each attempt in its own fresh sandbox: its own checkout, throwaway home, time and memory caps, no host credentials and no direct network (egress only through the broker). The backend is rootless Docker. |
| **Verifier** | Runs the repository's checks on the exact candidate. |
| **Review** | Rules decide the required reviewers; the ladder supplies them. |
| **Merge queue** | Lands PRs one at a time on the newest main; autopilot per type after shadow and the owner's grant; owner for protected and manual types. |
| **Release gate** | For a repository where a merge publishes nothing: the owner approves each batch on staging before it goes live, instead of each merge. Turned on by the owner in the host file. |
| **Approval card** | The one message that asks for an approval: recommendation, what changes, proof, pictures, a link to try, what to check, how to undo, and the buttons. |
| **Effects and watch** | Reconciles the GitHub merge; watches 24 hours after deploy and reverts regressions. A window with no telemetry is **unobserved**, not clear. |
| **Reflection** | Proposes updates to AGENTS.md and skills (context) and documentation, and cleans up worktrees and sandboxes; a docs- or context-only PR makes no further proposals. |
| **Observe** | Publishes the cost and quality scorecard that feeds route health and the eval map. |
| **Backlog grooming** | Weekly cron over open, unstarted, self-generated P3 work with no defect evidence, security status or owner commitment: merges duplicates into one issue, parks or closes what is not worth pursuing (clairic facts, clef score, policy thresholds); uncertain items stay unchanged; every change can be undone; never creates work. |
| **Kanban and factory map** | Read-only views from ledger state files: what waits on you, what is stuck, and a zoomable animated map with live statistics. |
| **`.factory/` folder** | A target repository's own settings: `profile.toml` (its facts) and `policy.toml` (its policy entry). Read from the default branch only, always protected, changed only through the owner's review. |
| **Host file** | `/etc/factory/host.toml` on the factory machine: the repositories this factory works on, their automation ceilings and data-class minimums, people routing and provider accounts. Never in a repository; only the owner changes it, by hand, and the factory can only read it. |
| **Maestro** | Watchdog for stuck work: retry, reroute, diagnose, change approach, re-plan, call the owner, resuming from checkpoints. |

## Operating rules

- **Cheapest first, escalate only if needed.** The router takes the cheapest model that clears
  the role's evaluation and risk bar, and escalates to a stronger one only when the cheaper
  one cannot establish acceptance.
- **Autopilot per type.** Maintenance and reproduced bugs merge themselves
  after 4 weeks in shadow, at least 10 qualifying decisions, no unsafe call and the owner's
  grant, and return to shadow at once after an attributed regression (reactivation: 2 fresh
  weeks, 10 new clean decisions, a fresh grant); features, vulnerabilities, security incidents, protected areas, diffs over
  150 lines and the factory's own safety code (policy, verifier, permits, merge) always need the owner.
  Behind a release gate the owner approves what goes live instead of each other merge; everything
  on the high-risk list, protected areas and safety code included, still asks before the merge (part 09).
- **Never downgrade to hide a failure.** If no qualified model is free, the work waits; it does
  not settle for a weaker one.
- **Evidence binds to the exact commit.** Checks and review carry the head SHA; any change to
  the candidate resets both.
- **Up to 3 repairs, then Maestro.** Same criteria each time; no unbounded retry.

## Process terms

| Term | Meaning |
|---|---|
| **Type** | What kind of work: bug, maintenance, feature, dependency, security incident, vulnerability. Sets how much automation is allowed. |
| **Priority** | P0 emergency (outage or breach), P1 users affected now, P2 normal, P3 whenever capacity is spare. Always shown with its meaning. |
| **Size** | S, M or L, set by the classifier's size rules from facts; picks the light or heavy flow. Uncertain facts move work up a size, never down. |
| **Evidence-based** | A priority proven by hard facts (Sentry counts) or granted by the owner's label; only these use the urgent reserve. |
| **Router** | The rule table before a stage; first matching row wins. |
| **Work item** | Anything that enters the factory: an alert, a finding or a request. Becomes an issue if triage accepts it. |
| **Issue** | One unit of intent, with a type, a priority and a spec. May produce several tasks. |
| **Task** | The smallest testable change, delivered as one small PR. |
| **Station** | A stop on the main route of index.html: onboard, sources, triage, issue pool, classify, spec, plan, build, review, merge, watch, reflection, done. The ones with rule tables are routers. |
| **Model tier** | Free, cheap, mid or frontier. Tiers are capability classes, not vendors. |
| **Frontier reserve** | 30% of each plan window, kept for evidence-based P0 and P1 work. |
| **Obligation** | A check that must pass for this issue, for example a security review. Obligations only accumulate. |
| **Scope judge** | A check that the diff only touches what the spec asked for. |
| **Autopilot / shadow / manual** | Automation levels per type and repository. The policy sets the ceiling (manual or autopilot); the ledger holds the effective level. Autopilot merges without a person, only under the owner's grant; shadow records what autopilot would do while the person merges; manual asks a person at each gate and never enters shadow. |
| **EGM Lite** | EGM with one critic instead of two. |
| **Grill** | A short interview that asks only the questions the code cannot answer. |
| **Lane** | Where one task is built and reviewed in its own copy of the code; lanes rejoin at the merge queue. Each repository starts with one; the lane rule adds one at a time when independent work waits and drops one when integration failures rise. |
| **Ledger** | The SQLite record of every event and decision; the only truth. |
| **Node** | A machine that has joined the factory. A worker node runs sandboxes; a council node also keeps a copy of the ledger and votes; the lead is the one council node that dispatches and sends effects ([part 20](spec/20-nodes-and-council.md)). |
| **Factory host** | Where a part says this, it means the lead node. The factory host is down when no lead is working. |
| **Slot** | CPU, memory and disk reserved on a node while a run needs them. A lane holds files; a slot holds hardware. |
| **Policy file** | Every dial and data rule, plus the rule rows the running factory loads, generated from the part specs that own them, in TOML validated by JSON Schema, changed only by reviewed PR. |
| **Role definition** | The versioned files that say what a model is asked to do in one role: its prompt, inputs, output and pinned skills. Changed only by reviewed PR. |
| **Eval suite** | The repeatable test of one role: real tasks on pinned commits with a check or a known answer. A changed prompt or a new model must pass it. |
| **Scorer** | A model that grades a sample of finished work against a written rubric. Advisory only: it never accepts a change, promotes a model or decides a route. |
| **Plan window** | A subscription's usage period (for example 5 hours or a week), read with CodexBar. |
| **Shadow** | The factory does the work and records what it would decide, but a person acts. |
| **Checkpoint** | A work-in-progress commit on the factory fork, so a task resumes without losing work. |
| **Data class** | public, internal, private or security; decides which providers may see the work. |
| **Walking skeleton** | Every stage running end to end in its thinnest form, thickened one release at a time. |
