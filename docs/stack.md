# Software Factory stack

2026-12-11 · luandro · Living copy: [Software Factory stack](https://claude.ai/artifact/PEsdDtVLoHaVVb21y9QVwY)

The factory runs on one host of any size as a modular monolith in transistir/factory-runtime: a SQLite ledger, pure decision rules, disposable sandboxed workers, an independent verifier that also drives the app like a user, and Hermes on Telegram as the human front door. Everything else (models, coding harnesses, chat, Git hosting) sits behind small adapters so it can be swapped. The repository's spec.md (v3) is authoritative and merges the Software Factory Specs doc, which holds the detailed part specs; this doc picks the tools that implement them.

## Stack at a glance

Decided means the owner or the Specs doc already chose it. Recommended means this doc proposes it and it waits on a spike or an answer. Open means the owner must choose.

| Layer | Choice | Status |
| --- | --- | --- |
| Code repository | transistir/factory-runtime (code, policy, profiles); transistir/skills pinned for sandbox and verifier pieces | Decided |
| Language | Rust (stable, Cargo workspace) for the control plane; existing Python kept as adapters; TypeScript for views and target test drivers | Decided |
| Host | Any Linux host that passes the `factory doctor` isolation probe (unprivileged user namespaces, seccomp, cgroup v2 delegation; KVM only for microsandbox); capacity probe sets the lane ceiling; no fixed machine size | Decided |
| Supervision | systemd units and timers, journald | Recommended |
| Ledger | SQLite in WAL mode, one writer, append-only events, nightly backup to Cloudflare R2 | Decided |
| Config | Policy and repository profiles as YAML validated by JSON Schema | Decided |
| Contracts | JSON Schema for every boundary; Serde types checked against them | Recommended |
| Sandbox | microsandbox microVMs behind a sandbox adapter, after a spike; rootless Docker as fallback on hosts without KVM | Recommended (spike in M2-04) |
| Egress and secrets | Existing skills boundary egress proxy plus a small credential broker; workers hold no credentials | Decided |
| Coding harnesses | Production: Claude Code, Codex, OpenCode via existing adapters. Challengers in shadow: Pi, mini-swe-agent, fabro | Recommended |
| Model observers | Clef (decisions), Clairic (extraction), Jev (calibrated judgments) behind adapters, advisory only | Recommended |
| Quota | CodexBar read every 5 minutes; 30% reserve; soak the rest | Decided |
| Human channel | Hermes, Telegram first, GitHub as the permanent record; two role profiles (product manager, developer) | Decided (profiles recommended) |
| Verifier | Trusted verifier in its own sandbox; vitest adapter for guia-la; cargo tests for factory code | Decided |
| Proof of work | Simulated-user driver on Playwright: video, screenshots, trace, console errors in a hashed evidence bundle | Decided (M2-18) |
| Merge | Factory-run serial queue on every repo; GitHub's native merge queue where the repo supports it | Decided |
| Views | Static HTML pages built from ledger exports, served privately (Tailscale) | Decided |
| Backup | Nightly encrypted backup to Cloudflare R2 (decided); SQLite online backup API, restic and a restore drill as the tooling (recommended) | Decided (R2) |

## Control plane and data

The control plane is one Rust service: a Cargo workspace in transistir/factory-runtime with a few crates split only at trust boundaries (contracts, policy, ledger, runtime and permits, registry and quota, adapters, sandbox, verifier, effects, channel, CLI, web). The existing Python there (judge, model discovery, quota parsing, `eval-harness.sh`) stays as adapters behind typed contracts. `work_ledger.py` keeps working for Hermes callers only until its data moves into the Rust ledger; there is never a second writer.

- **Decision rules.** One pure function, `next_action(snapshot) -> Decision`, in its own crate. It reads no clock, file, database, network or model; time, policy revision, quota and evidence come in the snapshot. Each decision records its rule id and inputs, so any decision can be replayed from the ledger.
- **Ledger.** SQLite in WAL mode through rusqlite, one writer task, short transactions, foreign keys on, `synchronous=FULL` for authoritative commits, versioned SQL migrations. Events are kept forever; transcripts 90 days, stored outside the database by content hash. No second state in GitHub labels, Hermes memory or view files.
- **Effects.** Every external effect is written as an intent before it runs, bound to a permit (actor, repo, task revision, policy digest, candidate, expiry). An unclear outcome becomes `unknown` and is reconciled before any retry.
- **Libraries.** Rust stable, Tokio for process and network I/O, Serde and JSON Schema for every boundary, Clap for the CLI, Axum and reqwest with rustls for HTTP, `tracing` to JSONL. proptest for rule invariants, cargo-nextest for tests.
- **Not now.** No PostgreSQL, Redis, Kubernetes, vector store or workflow engine until a measured need shows up.

## Sandboxes and execution

Workers run in disposable sandboxes behind one sandbox adapter, so the backend can change per host. The verifier and the simulated user run in a separate sandbox from the builder.

| Backend | When | Notes |
| --- | --- | --- |
| [microsandbox](https://github.com/superradcompany/microsandbox) | Hosts with KVM, after the M2-04 spike | microVM isolation, per-sandbox network allowlist, snapshots; Python, Rust and TypeScript SDKs. Still beta and warns of breaking changes, so pin a version. |
| Rootless Docker | Hosts without KVM, and the first fallback | Reuses the skills boundary Dockerfile; weaker than a VM |
| gVisor | Only if a workload needs more than Docker and the host lacks KVM | Qualify before use |

Every backend must pass the same boundary proofs: non-root user, temporary HOME, no host credentials or Docker socket, CPU, memory, time and output limits, process-tree cleanup on cancel, and egress only to package registries and the broker. Images are pinned and rebuilt nightly and on lockfile change (the guia-la image is Node 24 with pnpm).

The credential broker hands each attempt a short-lived, scoped token and checks provider, model, data class and limits. It never exposes OAuth tokens or provider keys to workers. LiteLLM may serve as a transport behind it, never as the router.

## Coding harnesses

A harness is one entry in the model registry: model, harness, settings and environment together, qualified by smoke, then shadow, then production. The factory owns routing and evidence; harnesses only do bounded work.

| Harness | Role | Status |
| --- | --- | --- |
| [Claude Code](https://github.com/anthropics/claude-code) | Spec, planning, hard builds, independent review | Production, existing adapter (headless mode) |
| [Codex](https://github.com/openai/codex) | Senior builds and critique | Production, existing adapter |
| [OpenCode](https://opencode.ai/) | Junior builds on free and cheap routes | Production baseline, existing adapter |
| [Pi](https://pi.dev/) | Light local or cheap builds; has an RPC mode for process integration | Challenger in shadow from M2 |
| [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) v2 | Small bug fixes and maintenance; shell only, about 100 lines of core | Challenger in shadow from M2 |
| [fabro](https://github.com/fabro-sh/fabro) | A build loop with fix cycles inside one lane | Time-boxed spike; never the control plane, its graph engine would compete with the rules |
| Goose, OpenHands, Aider | General or larger agents | Research only |

All harnesses plug in through one adapter contract: `probe`, `start`, `observe`, `cancel`, `collect`, `usage`. Use ACP through the existing ACPX integration where it covers what is needed, the native RPC or a structured CLI otherwise. A worker's report is an untrusted claim; the verifier recomputes the evidence. Resume uses Git checkpoints, not a harness's own session.

The first harness experiment (H1) runs Pi and mini-swe-agent against OpenCode on the same model, tasks, sandbox, budget and verifier, and compares tokens, time and acceptance per accepted change. Forge stays retired.

## Models, routing and quota

The router picks the cheapest qualified way to do each step, and climbs only on evidence. Spend is governed by plans (Anthropic, OpenAI, z.ai) and free providers (OpenCode Go, OpenRouter, Kilo, NVIDIA NIM), not by money.

1. Deterministic tools first: scripts, Git, codemods, tests, static analysis.
2. Narrow observation models: [Clef](https://developers.cloudflare.com/changelog/post/2026-10-01-clef-workers-ai/) for typed decisions with confidence, Clairic for extraction, Jev for calibrated judgments. They are advisory inputs to the rules, never the rule.
3. Free and cheap coding routes for junior work.
4. Plan-based senior harnesses for hard builds and mandatory review.
5. Frontier models only when risk, capability or repeated failure calls for it.

Quota: CodexBar is read every 5 minutes and each window is tracked on its own; 30% is held for evidence-based P0 and P1 until the last 20% of a window, then the rest goes to maintenance, P3 and shadow runs, with a target of using 100% of every window. Stale or unknown quota counts as empty. Discovery tools (`free-models`, `model-state`) only propose entries; promotion goes smoke, shadow, production, and the owner approves roles that cannot be checked automatically (reviewers, planners). No paid fallback happens silently.

Local inference (llama.cpp with llama-swap) is optional and best kept on a separate machine so it does not compete with builds.

## Human channel

[Hermes](https://github.com/NousResearch/hermes-agent) is the front door, Telegram is the first channel, and GitHub stays the permanent record. Messages use one format and go out through swappable channel adapters, so Slack, Zulip or email can follow. Only the owner approves anything for now.

| Hermes profile | For | Can do | Starts |
| --- | --- | --- | --- |
| `factory-product-manager` | Owner as product manager | Intake, spec questions with a recommendation, QA checklists and evidence bundles, product approvals | M1 read-only and intake; full loop in M3 |
| `factory-dev` | Owner as maintainer | Health, failed checks, Maestro dossiers, bounded recovery requests | M1 read-only; bounded actions in M2 and M3 |
| `factory-product-support` | End users of a product | Answers from released docs, structured bug reports | Not before v1.0; end users report through GitHub issues until then |

Profiles are separate Hermes homes provisioned from templates in `integrations/hermes/` in factory-runtime; recent Hermes releases (0.22.x in October 2026) add a profile builder, but provisioning stays scripted so it is reviewable. A profile is a configuration split, not a security boundary: each one gets its own bot token, service account and narrow factory API, with no shell, no repository write, no merge and no credentials. Approvals go through an authenticated confirmation bound to the exact revision or candidate; a bot message or the profile's memory never counts as approval. Maestro has no chat agent of its own; it talks through the developer profile and the same request record.

## Verification and proof of work

Nothing certifies its own work. The trusted verifier runs a pinned plan on the exact candidate in its own sandbox, compares it with the pinned base, and binds the report to candidate, base, spec, policy and environment.

| Target | Checks |
| --- | --- |
| Factory code (Rust) | cargo nextest, Clippy, rustfmt; the evidence gate needs a Rust runner adapter for its red then green runs (pytest stays for the Python adapters) |
| guia-la (TypeScript, pnpm, Expo) | `pnpm check`, Vitest through a new runner adapter (M2-06), ESLint, `tsc`, plus the repo's own CI |
| Simulated user (M2-18) | A Playwright CLI driver starts the Expo web build and walks every flow in the profile feature map that the change touches, plus the WorkSpec flows |
| Cross-cutting, where the repo already has them | CodeQL, TruffleHog or Gitleaks, OSV-Scanner, axe for accessibility |

The simulated user produces the proof-of-work bundle: a video, screenshots at 390 px width, a Playwright trace and console errors, listed in a manifest with content hashes and stored by reference like transcripts. The bundle is linked from the PR and the Kanban card, and reviewers and the owner look at it first. A failed flow, a console error, or a UI change with no bundle blocks the review route. The M3 QA checklist remains the fallback when no flow covers a change.

Review follows the Specs doc's ordered pool, mapped to registry entries rather than model names. Reviewers see the spec, the diff and the evidence, never the builder's reasoning. A reviewer may block on a reproducible analysis of a security, concurrency or data-loss problem even when no failing test is practical.

## GitHub, CI and merge

The factory acts on GitHub through a GitHub App with scoped installation tokens, held only by the trusted effects runner. Candidate code is pushed to a factory-owned fork; workers never see a GitHub credential. Webhooks are signature-checked, with polling as a backup, and every effect is reconciled against GitHub before a retry.

Before the first push to a repo, an admission check reads its CI: required checks, whether `merge_group` is handled, and risky patterns such as `pull_request_target` or `issue_comment` workflows with secrets (guia-la's `review.yml` is one).

Merge: the factory runs its own small queue in the effects runner. It takes one accepted PR at a time, updates it on the newest main, runs the required checks, and merges only if the exact verified candidate still passes. On repos where GitHub's native merge queue is offered (organization-owned public repos or Enterprise Cloud), the same queue step hands off to it instead. Only maintenance, reproduced bugs and dependency patches can reach autopilot, each after 4 weeks in shadow in that repository. Features, vulnerabilities and security incidents, protected areas, diffs over 150 lines and changes to the factory's own safety code (policy, verifier, permits, merge) always need the owner (see `spec.md`). No autonomous deploys.

## Operations, views and backup

- **Deploy.** A pinned release installed as systemd services with their own service accounts; rollback to the previous release, never against an incompatible ledger migration.
- **Host capacity.** At startup and hourly, a probe records CPUs, memory, disk and Docker or KVM presence (cgroup limits win) as a `host_capacity` event. Per-sandbox cost and headroom are policy values; the lane ceiling is derived from them. Browser runs for the simulated user need a bigger envelope than plain build lanes.
- **Views.** Static HTML and TypeScript pages (Kanban, waiting on you, stuck work, the factory map from `architecture/model.json`) built from ledger exports, phone first, served privately over Tailscale. They never write state.
- **Logs and metrics.** Structured JSONL logs to journald first; OpenTelemetry export later with sensitive content left out. Cost and time are recorded per job from M1.
- **Backup.** SQLite online backup API, restic to Cloudflare R2 (encrypted) nightly, and a scripted restore drill that replays GitHub reconciliation.
- **Break glass.** A manual CLI and an emergency stop that work without Hermes or the running daemon.

## Left out on purpose

A public admin UI, autonomous deploys, free agent-to-agent orchestration, a general workflow engine (Temporal, Restate, fabro as orchestrator), Redis, Kubernetes, PostgreSQL, a vector database, a custom universal LLM gateway, and training models. Each can come back only with a measured need and an owner decision.

## Decisions and changes from the first draft

The first draft could not read the Specs doc. spec.md (v3) stays the authority and merges the Specs doc; this doc follows the Specs doc's part specs where spec.md is silent, and spec.md wins where they differ. All owner questions are answered and carried over: the Specs doc (tabs 08 and 09, Overview) and the issue drafts (Rust paths, new M0-22, M4-03 rewritten) were updated on 2026-12-11.

| # | Draft said | Now | Status |
| --- | --- | --- | --- |
| 1 | Rust modular monolith in a new `harness-manager` workspace | Rust, as a Cargo workspace inside transistir/factory-runtime; the issue drafts now use Rust crate paths, and M0-22 adds a cargo runner to the evidence gate | Resolved by the owner, 2026-12-11 |
| 2 | Block merge autopilot on the personal pilot repo | Factory-run serial queue everywhere, native merge queue where offered (it is not offered on personal-account repos) | Resolved by the owner, 2026-12-11; Specs doc tab 09 and Overview updated |
| 3 | Aim for useful plan use, not 100% | Target 100% of every window, as the Specs doc says | Resolved by the owner, 2026-12-11 |
| 4 | Public product support profile as an optional extension | Specs doc keeps every interface private; the community reporter role exists but has no public bot | Resolved by the owner, 2026-12-11: no public bot before v1.0 |
| 5 | Reviewers may block on credible non-test evidence | Specs doc tab 08 (rule R4, fixture RV3) now allows it | Resolved by the owner, 2026-12-11: yes, for security, concurrency and data-loss findings |
| 6 | Code in luandro/software-factory plus `harness-manager` | transistir/factory-runtime holds code, policy and profiles | Resolved by the owner, 2026-12-10 |
| 7 | Host sizing tiers (4, 8, 16 cores) | No fixed host; capacity probe sets the lane ceiling | Resolved by the owner, 2026-12-10 |
| 8 | Rootless Docker, gVisor later | microsandbox spike first, Docker fallback | Recommended by the related-repos review |
| 9 | No simulated user or proof-of-work bundle | Playwright simulated-user verifier with video and screenshots in M2 | Resolved by the owner, 2026-12-11 (M2-18) |
| 10 | Pi and mini-swe-agent as the only challengers | fabro added as a lane harness spike | Recommended by the related-repos review |

## Sources

Checked on 2026-12-11. Versions are pinned at install after a smoke test, not here.

- Project: [Software Factory Specs](https://claude.ai/artifact/9RLW3A2M8D7nRXHRtwGTUW), [Factory development and release plan](https://claude.ai/artifact/Erw8QbhTWHoHtbFHjx6B3v), [industry learnings](https://claude.ai/artifact/D63rW2zpwDWpfjEF9Bb3sK), the owner's first stack draft, and the related-repos comparison in the project files.
- [GitHub docs: merging with a merge queue](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-a-pull-request-with-a-merge-queue): organization-owned public repos or Enterprise Cloud only.
- [microsandbox](https://github.com/superradcompany/microsandbox): beta, needs KVM on Linux, SDKs for Python, Rust and TypeScript.
- [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent): v2 line, 2.4.1 on [PyPI](https://pypi.org/project/mini-swe-agent/2.4.1/).
- [Pi coding agent](https://pi.dev/): interactive, JSON, RPC and SDK modes.
- [fabro](https://github.com/fabro-sh/fabro): Rust, MIT, DOT-graph workflows with Git checkpoints.
- [Hermes Agent](https://github.com/NousResearch/hermes-agent) and its [profile builder coverage](https://dev.to/docdavkitty/nous-research-ships-hermes-agent-profile-builder-identity-model-skills-and-mcp-servers-in-one-2emi); 0.22.4 reported as of October 2026 by secondary sources.
- [Clef on Workers AI](https://developers.cloudflare.com/changelog/post/2026-10-01-clef-workers-ai/), [Clairic on OpenRouter](https://openrouter.ai/cloudflare/clairic) (preview), [Jev evaluation preprint](https://arxiv.org/pdf/2609.37647).
- [OpenCode](https://opencode.ai/), [Codex](https://github.com/openai/codex), [Claude Code](https://github.com/anthropics/claude-code).
