# Handoff: plan the development of the Autonomous Software Factory

Read this file first. It gives a new session everything it needs to plan how the factory gets built, tested and released. **This session plans; it does not implement.**

Date of handoff: 10 December 2026. Owner: Luandro (GitHub `luandro`).

---

## 1. Kickoff prompt (paste into the new session with this folder attached)

> You are planning the development of the Transistir Autonomous Software Factory, in the repository `luandro/software-factory`. Read `v2/00-START-HERE.md` in full, then `v2/RECONCILE.md`, then `spec.md` (authoritative v3), then the spec doc it links for part detail. Then inspect the existing repositories listed in section 4 before proposing anything, because the code may have moved since this handoff.
>
> Produce a development plan in which every increment goes **spec → build → QA → release**, and every release ships a changelog a human can follow: what changed, why, exactly how to test it, what to expect, and how to roll back. Follow section 7 for what the plan must contain and section 8 for the changelog format.
>
> Do not write production code. Ask me one question at a time, only for real gaps the spec and code cannot answer, each with your recommendation. Explain any jargon or priority codes in plain words (for example "P1: users are affected now").

---

## 2. Sources of truth, in order

| # | Source | Where | Status |
| --- | --- | --- | --- |
| 0 | **`spec.md` (v3)** in `luandro/software-factory`: the authoritative general spec merging v1, v2 and the routing line | repository root | **Authoritative** |
| 1 | **Software Factory Specs** (Overview + 19 part specs, each ending in Decisions) | https://claude.ai/artifact/9RLW3A2M8D7nRXHRtwGTUW (Claude doc; read with docs tools, or export all tabs to Markdown from its ⋯ menu) | Current: detailed part specs. `spec.md` wins where they differ |
| 2 | This handoff (decisions summary, plan requirements) | this file | Current |
| 2a | **Root spec files** (`GOALS.md`, `GLOSSARY.md`, `specs/*.html`, `architecture/model.json`) and **`v2/RECONCILE.md`** | `luandro/software-factory` | `GOALS.md` and `GLOSSARY.md` are v3; the `specs/*.html` module contracts are the reference for reuse modules (clef, clairic, free-models, model-state, codexbar, open-code-review, OhMyBug); RECONCILE records the 15 differences and how the owner settled them on 10 Dec |
| 3 | **Factory issue journeys**: animated walk-through of five stories through every router, lanes splitting and rejoining, Maestro recovery, plus the background-loop board | https://claude.ai/artifact/5jmtrVv1gBptDCeUqdQ2CW (repository copy and main view: `../index.html`) | **Visual source of truth** for the flow; each part links to its spec and will link to its deeper diagram; numbers are illustrative |
| 4 | `SPEC-v3.2.md`: deep safety contracts (permits, grants, revision binding, reconciliation, verifier isolation, conformance fixtures in Appendix A, `next_action` sketch in Appendix C) | `v2/reference/` | Still valid **for its safety mechanics**; superseded where it conflicts with #1 (see 2.1) |
| 5 | `ROUTING-SPEC.md`: spec, development and review loops, transitions T1–T10, routing fixtures RF1–RF16 | `v2/reference/` | Valid for loop mechanics; tables in #1 win |
| 6 | `HANDOFF-M0-M1.md`, `REVIEW-v3.1.md`, `CHANGELOG-v3.2.md` | `v2/reference/` | History; M0–M1 tasks are a useful starting inventory |
| 7 | `architecture-review.md`, `SPEC-v3.md`, `CHANGELOG-v3.md` | `v2/reference/` | Background: why one deterministic policy replaced four routers |

### 2.1 Where the newer spec overrides SPEC-v3.2

- **Merging:** v3.2 said the factory never merges. Now some types merge on autopilot after 4 weeks in shadow, through the factory's own serial merge queue (GitHub's native merge queue where the repository offers it) with the exact verified head bound (v3.2's destination-guard rules still apply).
- **Budgets:** money budgets are replaced by **plan windows** (subscription quotas) with a 30% reserve and end-of-window soak.
- **Lanes:** no fixed cap; one lane per task, limited by quota, host capacity and file claims.
- **Kanban:** a static view rendered from ledger state files; it is never an input.
- **Data rules:** fully configurable per provider and repository data class; providers that train on inputs are allowed for public work.

---

## 3. The architecture in one page

The factory turns work from people, Sentry, a maintenance cron and security alerts into merged, verified changes, calling a person only when a decision is theirs.

**Route:** Sources → Triage ◆ → Issue pool (classified on entry ◆) → Spec ◆ → Planner ◆ → **lanes**: Build ◆ ↔ Review ◆ (one lane per task, in parallel) → Merge ◆ (lanes rejoin; merge queue, one PR at a time on newest main) → Watch ◆ (24 h after deploy) → Done. ◆ = a router: a rule table, first matching row wins.

**Always-on services:** Ledger (only source of truth, SQLite, append-only), Policy file (every dial, changed only by reviewed PR), Model registry and provider cron (which model may do which role now; quota via CodexBar), Maestro (stuck-work watchdog with a 6-rung recovery ladder), Human channel (swappable adapters, per-person routing).

**Core rules:** one pure decision function `next_action(snapshot)`; models gather facts and do work but never choose rule rows, lower requirements or approve; obligations only accumulate; nothing certifies its own work; every external effect is logged and reconciled from the first push, and gets a one-time permit rechecked just before it happens once merges stop needing the owner (`spec.md` safety table); candidate code is pushed only to a factory-owned fork; checkpoints make every task resumable.

**Parts (spec tabs 01–19):** Intake and sources · Triage router · Issue pool and dispatcher · Classifier router · Spec loop · Planner router · Build loop and checks · Review loop · Merge router and queue · Watch · Ledger · Policy file · Model registry and provider cron · Maestro · Human channel · Security track · Execution environment · Repository profile and context · Visualizations.

---

## 4. Existing code and context to inspect first

| Repository | Snapshot seen | What is there |
| --- | --- | --- |
| `transistir/factory-runtime` | `4f4cf14` | `work_ledger.py` (ledger prototype), `judge.py` |
| `transistir/skills` | `5c55333` | `infra/boundary`, `tdd-evidence-gate.py`, dispatch denylist, `quota-state-gen.py`, `router-shadow.py` (J1 floor rule), `AGENTS.md` |
| `luandro/software-factory` | `6d008fe` | v1 spec set, generated architecture map with CI drift check, free-model snapshots; v2 work under `v2/` |
| `luandro/guia-la` | not inspected | **Pilot repository**: public, reports deploy events, Sentry expected |

Rules from `transistir/skills/AGENTS.md` that the plan must respect:

- Infrastructure code goes through a junior harness with TDD evidence, then a senior merge gate.
- Architecture artifacts are refreshed after merges.
- Findings become GitHub issues.

The factory runs on **Hermes** (the owner's agent, reachable on Telegram, with a Kanban). Compare what exists against each part spec and mark it reuse, adapt or replace.

---

## 5. Decisions already taken (do not re-ask)

| Area | Decision |
| --- | --- |
| Pilot | `luandro/guia-la`, public, deploy events available |
| Hosting | One factory host: control plane, SQLite ledger (WAL, nightly backup to Cloudflare R2), Docker sandboxes (~2 CPU, 4 GB each) |
| Spend | Plans, not money: Anthropic, OpenAI, z.ai plans tracked with the CodexBar CLI; free models from OpenCode Go, OpenRouter, Kilo, NVIDIA NIM; guided onboarding configures CodexBar and free providers |
| Quota policy | 30% of each window reserved for evidence-based P0/P1; after 80% of a window elapses, unused quota runs maintenance, P3 and shadow evaluation; target 100% use |
| Data rules | Repository data class (public/internal/private/security); per-provider allowed classes, trains-on-inputs, retention; all in the policy file |
| Approvals | Only the owner approves anything for now; roles defined: owner, product manager, maintainer/reviewer, community reporter |
| Channels | One message format, swappable adapters (Telegram first; Slack, Zulip, email; GitHub always as record); per-person routing per message kind; one daily digest; pages go to every owner channel until acknowledged |
| Priority | P1 at 20 affected users/hour (Sentry); owner's label may grant evidence-based status |
| Lanes and pool | One global pool; one lane per task, no cap; P0 preemption off |
| Intake | Chat requests create GitHub issues automatically; cron may file up to 2 feature ideas/week (owner accepts) plus 10 findings/week |
| Triage | Known-noise list in the policy file; TR2 notes go to Sentry only |
| Spec | Ledger is truth; copy at `specs/<issue>.md` in the repo |
| Planner | Feature flags not assumed; feature branches allowed; feature plans shown to owner as information |
| Build | Harness chosen per registry entry and shadow-tested; must route model calls through the credential broker; "strong tests" = acceptance tests failing on main + line coverage of declared files (mutation later) |
| Review | Non-blocking advice filed as P3 follow-up issues; QA by owner |
| Merge | Factory's own serial merge queue on every repository, handing off to GitHub's native merge queue where the repository offers it; 4 weeks shadow per type before autopilot |
| Watch | 24 h from deploy; autopilot-type reverts merge automatically on confident attribution; manual types ask |
| Maestro | May rebuild images, clear caches, restart runners/sandboxes, bump a broken dev tool via normal PR, use frontier for P3 at rung 4 |
| Security | Vulnerability fixes in GitHub security-advisory private forks; incidents page all owner channels |
| Config | Policy and repository profiles in the factory repo, YAML validated by JSON Schema |
| Retention | Events forever; model transcripts 90 days |
| Visualizations | Static Kanban + zoomable animated factory map (factory → station → issue replay), both reading exported state files, served privately from the factory host |
| v3 reconciliation (10 Dec) | Rust-first control plane (Cargo workspace in `transistir/factory-runtime`, CLI `factory`), existing Python kept as adapters; hybrid classification (clairic/clef gather facts, rules decide); review rules draw reviewers from the ladder open-code-review → sol → opus → fable → astra → OhMyBug; up to 3 repairs then Maestro; v1 reflection step kept; factory map generated from `architecture/model.json`; safety staged with releases (see `spec.md`) |
| Development loop | Walking skeleton first on guia-la, then short releases that each thicken one stage; every release spec → build → QA → release with a testable changelog |
| Earlier grill decisions | Ledger is the only truth; policy file dials manual/shadow/autopilot per type and repo; small PRs straight to main, merged one at a time; security split three ways; Maestro rule-based ladder with graceful resume; checkpoints pushed as WIP branches to the factory fork; model promotion discovered → smoke → canary → production, automatic only for gate-protected roles; always give humans context, never bare jargon |

---

## 6. Milestones and gates (from the Overview)

| Milestone | Scope | Gate to move on |
| --- | --- | --- |
| M0 Foundations | Ledger, policy file + schema, repository profile, factory fork, effect log, credential broker, conformance fixtures | M0-scoped fixtures pass (every other fixture is assigned to the milestone that implements it); fork eligibility check green on guia-la |
| M1 Shadow routing | Intake, triage, classifier, pool live on guia-la; decisions recorded, no code changed; state files + static Kanban | Type and priority match the owner's labels on 90% of issues over 2 weeks |
| M2 Build and verify | One lane: build loop, checks, checkpoints, basic Maestro, CodexBar quota; PRs to the fork, owner merges | 80% of reproduced bugs get a verified PR; zero self-certification incidents |
| M3 Spec and review | Spec loop (grill, EGM), review loop, human channel with digest and Telegram adapter | 70% of PRs accepted without edits; under 5 human minutes per issue |
| M4 Lanes and merge queue | Parallel lanes, merge router in shadow, watch and revert, factory map | Shadow merge decisions match the owner's for 4 weeks; no lane collisions |
| M5 Autopilot | Autopilot for maintenance then reproduced bugs, model promotion, maintenance cron | Each new type joins autopilot only after 4 weeks in shadow with no escaped regression |

Gate numbers are proposals; the plan may refine them with reasons. The plan must also place the walking skeleton (`spec.md`, Development loop: every stage end to end on guia-la in its thinnest form, before any stage is thickened) in this sequence, and may resequence M0–M2 around it.

---

## 7. What the planning session must produce

0. **Start from v3:** reconciliation is done (`v2/RECONCILE.md`); `spec.md` is authoritative.
1. **Reuse map:** for each of the 19 parts, what exists in the repos (file, function), and whether to reuse, adapt or replace it.
2. **Work breakdown by milestone:** epics per part, then issues small enough to be one PR each. Every issue lists its spec tab, its acceptance fixtures (ids such as `BU3`, `MA1`) as definition of done, its dependencies and its declared files.
3. **The delivery loop for building the factory itself:**
   - **Spec:** which spec slice each release implements; how spec changes are proposed (PR to the doc or `specs/`), approved and versioned.
   - **Build:** TDD evidence required, the junior-harness and senior-merge-gate rule from `AGENTS.md`, branch and PR conventions.
   - **QA:** automated (fixtures, replay of recorded ledgers, shadow runs on guia-la) and human (a short checklist per release, under 15 minutes).
   - **Release:** versioning (semantic versions, tags), cadence, how a release is deployed to the factory host, rollback, and how the release note reaches the owner (digest and GitHub release).
4. **Dogfooding (decided):** from M2 the factory builds its own low-risk issues; changes to its safety code (policy, verifier, permits, merge) always need owner review. The plan sets the remaining limits.
5. **Test strategy:** unit, fixture conformance, ledger replay, sandbox isolation tests, end-to-end on guia-la, and the visualizations' own checks.
6. **Risk register:** the top risks (for example quota exhaustion, sandbox escape, flaky CI, merge-queue misconfiguration), each with a mitigation and an owner.
7. **Timeline:** a sequenced plan with milestones and gates; no calendar promises beyond what the owner confirms.
8. **Remaining questions:** only genuine gaps, asked one at a time.

Deliver the plan as a document plus GitHub-ready issue drafts (title, body, labels, fixtures), not as created issues until the owner approves.

---

## 8. Changelog format every release must use

Written for a person who did not follow development. One entry per change; plain words; jargon explained on first use.

```markdown
## v0.3.0: Build loop runs one lane on guia-la (2027-01-15)

**In one sentence:** the factory can now fix a reproduced bug in guia-la and open a verified pull request on its fork, which you merge.

### What changed
1. **Build loop (one lane).** Picks the cheapest qualified model when tests are strong, climbs to a stronger one after two real failures.
   - Why: saves frontier quota for urgent work.
   - Spec: tab 07, rules B1–B6. Fixtures: BU1–BU8.

### How to test (about 10 minutes)
1. Open a guia-la issue with the label `bug` and steps to reproduce.
   Expect: within 5 minutes the Kanban shows it in Build, lane A.
2. Wait for the PR on `factory-fork/guia-la`.
   Expect: a failing-then-passing test in the PR, the rule ids in its description, no changes outside the declared files.
3. Kill the worker container mid-build (`docker kill <lane>`).
   Expect: Maestro resumes from the last checkpoint within 30 minutes; no work lost.

### What you might notice
- A new "Stuck (Maestro)" column on the Kanban.

### Risk and rollback
- Risk: a model may produce a large diff; the scope judge vetoes it.
- Rollback: `factory release rollback v0.2.1` restores the previous version; the ledger is untouched.

### Known limits
- Only one lane; review is still manual.
```

---

## 9. Working conventions with the owner

- Messages and documents in plain language; every code or label explained (priority codes always with their meaning).
- Ask one question at a time, each with a recommendation; never ask what the code or this handoff already answers.
- Findings become GitHub issues.
- Prefer small, independently testable steps; nothing merges without verification.

## 10. Files in this folder

In `v2/`: `00-START-HERE.md` (this file) · `RECONCILE.md` · `README.md` · `factory-journeys.html` (redirects to the main view, `../index.html`) · `reference/` (`SPEC-v3.2.md`, `ROUTING-SPEC.md`, `HANDOFF-M0-M1.md`, `REVIEW-v3.1.md`, `CHANGELOG-v3.2.md`, `architecture-review.md`, `SPEC-v3.md`, `CHANGELOG-v3.md`). Paths in section 2 to the reference files live in `v2/reference/`.
