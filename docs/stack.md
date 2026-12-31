# Software Factory stack

The factory runs as one program, a modular monolith in transistir/factory-runtime, on one or more Linux nodes with one lead at a time ([part 20](../spec/20-nodes-and-council.md)): a SQLite ledger, pure decision rules, disposable sandboxed workers, an independent verifier (proposed: one that also drives the app like a user), and Hermes on Telegram as the human front door. Everything else (models, coding harnesses, chat, Git hosting) sits behind small adapters so it can be swapped. The specification in this repository (`spec.md` and the pages it links) is the single source of truth; this doc picks the tools that implement it, and where the two differ, the specification wins.

## Stack at a glance

Decided means the specification or the owner already chose it. Recommended means this doc proposes a tool within what the specification allows, and it waits on a spike or an answer. Proposed means this doc suggests a change to the specification itself; it is not adopted until its spike passes and the specification changes through a pull request the owner reviews. Open means the owner must choose.

| Layer | Choice | Status |
| --- | --- | --- |
| Code repository | transistir/factory-runtime (code, policy, profiles); transistir/skills pinned for sandbox and verifier pieces | Decided |
| Language | Rust (stable, Cargo workspace) for the control plane; existing Python kept as adapters; TypeScript for views and target test drivers | Decided |
| Host | Any Linux host that passes the `factory doctor` isolation probe (unprivileged user namespaces, seccomp, cgroup v2 delegation; KVM only for microsandbox); capacity probe feeds slot reservations; no fixed machine size | Decided |
| Supervision | systemd units and timers, journald | Recommended |
| Ledger | SQLite in WAL mode, one writer, append-only events, nightly backup to Cloudflare R2 | Decided |
| Config | Policy file, model registry, repository profiles, people routing, role definitions and eval suites as TOML validated by JSON Schema | Decided |
| Contracts | JSON Schema for every boundary; Serde types checked against them | Recommended |
| Sandbox | One fresh sandbox per attempt behind the sandbox adapter; no direct network. One rootless Docker container per attempt ([17 Execution environment](../spec/17-execution-environment.md)) | Decided (owner, 2026-12-22) |
| Egress and secrets | Existing skills boundary egress proxy plus a small credential broker; broker-only egress, so workers hold no credentials and never reach a model endpoint directly | Decided |
| Coding harnesses | Frontier-tier entries: [Freehand](https://github.com/microsoft/FreeHand) wherever the provider allows it, inside the attempt sandbox. Other tiers and Claude plan accounts: Claude Code, Codex, OpenCode via existing adapters. Challengers in shadow: Pi, mini-swe-agent, fabro | Recommended (Freehand enters at smoke) |
| Model observers | Clef (decisions), Clairic (extraction), Jev (calibrated judgments) behind adapters, advisory only | Recommended |
| Quota | CodexBar read every 5 minutes; 30% reserve; soak the rest | Decided |
| Human channel | Hermes, Telegram first, GitHub as the permanent record; one owner profile until a second person joins (`factory-owner`), then one per role; one for end-user support is deferred until v1.0 | Decided (profiles recommended) |
| Verifier | Trusted verifier in its own sandbox; vitest adapter for guia-la; cargo tests for factory code | Decided |
| Proof of work | Simulated-user driver on Playwright: video, screenshots, trace, console errors in a hashed evidence bundle | Proposed (M2-18) |
| Merge | One at a time; the factory's own serial queue once a repo has more than one lane | Decided |
| Views | Static HTML pages built from ledger exports, served over loopback or Tailscale only | Decided |
| Backup | Nightly encrypted backup to Cloudflare R2 (decided); SQLite online backup API, restic and a restore drill as the tooling (recommended) | Decided (R2) |

## Control plane and data

The control plane is one Rust service: a Cargo workspace in transistir/factory-runtime with a few crates split only at trust boundaries (contracts, policy, ledger, runtime and permits, registry and quota, adapters, sandbox, verifier, effects, channel, CLI, web). The existing Python there (judge, model discovery, quota parsing, `eval-harness.sh`) stays as adapters behind typed contracts. `work_ledger.py` keeps working for Hermes callers only until its data moves into the Rust ledger; there is never a second writer.

- **Decision rules.** One pure function, `next_action(snapshot) -> Decision`, in its own crate. It reads no clock, file, database, network or model; time, policy revision, quota and evidence come in the snapshot. Each decision records its rule id and inputs, so any decision can be replayed from the ledger.
- **Ledger.** SQLite in WAL mode through rusqlite, one writer task, short transactions, foreign keys on, `synchronous=FULL` for authoritative commits, versioned SQL migrations. Events are kept forever; transcripts 90 days, stored outside the database by content hash. No second state in GitHub labels, Hermes memory or view files.
- **Effects.** Every external effect is written as an intent before it runs, bound to a permit (actor, repo, task revision, policy digest, candidate, expiry). An unclear outcome becomes `unknown` and is reconciled before any retry.
- **Libraries.** Rust stable, Tokio for process and network I/O, Serde and JSON Schema for every boundary, Clap for the CLI, Axum and reqwest with rustls for HTTP, `tracing` to JSONL. proptest for rule invariants, cargo-nextest for tests.
- **Not now.** No PostgreSQL, Redis, Kubernetes, vector store or workflow engine until a measured need shows up.

## Sandboxes and execution

Workers run in disposable sandboxes behind one sandbox adapter: one fresh sandbox per attempt. The verifier and the simulated user run in a separate sandbox from the builder. The backend is one rootless Docker container per attempt ([17 Execution environment](../spec/17-execution-environment.md)). The other candidates stay listed in case that is ever not enough.

| Candidate | Fits | Notes |
| --- | --- | --- |
| Rootless Bubblewrap | Any host with unprivileged user namespaces, seccomp and cgroup v2 delegation | Lightest; namespaces plus cgroups |
| Docker container per attempt (rootless) | Any host with rootless Docker | Reuses the skills boundary Dockerfile; weaker than a VM |
| microVM ([microsandbox](https://github.com/superradcompany/microsandbox)) | Hosts with KVM | Strongest isolation, per-sandbox network allowlist, snapshots; Python, Rust and TypeScript SDKs. Still beta and warns of breaking changes, so pin a version |

Any backend must pass the same boundary proofs: non-root user, temporary HOME, no host credentials or Docker socket, CPU, memory, time and output limits, process-tree cleanup on cancel, and no direct network, with egress only through the credential broker and its egress proxy (package registries are reached through the proxy, never directly). Images are pinned and rebuilt nightly and on lockfile change (the guia-la image is Node 24 with pnpm).

The credential broker hands each attempt a short-lived, scoped token and checks provider, model, data class and limits. It never exposes OAuth tokens or provider keys to workers. LiteLLM may serve as a transport behind it, never as the router.

## Coding harnesses

A harness is one entry in the model registry: model, harness, settings and environment together, qualified through the registry's stages: discovered, smoke (with shadow runs), canary, then production ([part 13](../spec/13-model-registry-and-provider-cron.md)). The factory owns routing and evidence; harnesses only do bounded work.

| Harness | Role | Status |
| --- | --- | --- |
| [Claude Code](https://github.com/anthropics/claude-code) | Spec, planning, hard builds, independent review; the only harness for Claude models on a Claude plan (Freehand needs an Anthropic API key) | Production, existing adapter (headless mode) |
| [Freehand](https://github.com/microsoft/FreeHand) | Frontier-tier work: hardest builds, planning and review with Astra 6.3 (`gpt-6.3-astra`, medium effort) and other frontier models on OpenAI plans. Paid API routes (Anthropic API, Gemini) are out of scope: spend is never money, so they need a separate owner-approved policy change first. One `bash` tool, a short descriptive prompt and model-managed context; its own benchmarks show it ahead of first-party harnesses with frontier models and behind them with lower tiers | Preferred for frontier entries; each Freehand entry enters at smoke and climbs the normal ladder per role while the first-party entry keeps the role. Integrates through `freehand acp` or `freehand -p --json` |
| [Codex](https://github.com/openai/codex) | Senior builds and critique; runs Sol (mid tier, so it stays here) and runs Astra 6.3 in each role until a Freehand entry reaches production in that role | Production, existing adapter |
| [OpenCode](https://opencode.ai/) | Junior builds on free and cheap routes | Production baseline, existing adapter |
| [Pi](https://pi.dev/) | Light local or cheap builds; has an RPC mode for process integration | Challenger in shadow from M2 |
| [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) v2 | Small bug fixes and maintenance; shell only, about 100 lines of core | Challenger in shadow from M2 |
| [fabro](https://github.com/fabro-sh/fabro) | A build loop with fix cycles inside one lane | Time-boxed spike; never the control plane, its graph engine would compete with the rules |
| Goose, OpenHands, Aider | General or larger agents | Research only |

All harnesses plug in through one adapter contract: `probe`, `start`, `observe`, `cancel`, `collect`, `usage`, `reconcile` ([13 Model registry](../spec/13-model-registry-and-provider-cron.md)). Use ACP through the existing ACPX integration where it covers what is needed, the native RPC or a structured CLI otherwise. A worker's report is an untrusted claim; the verifier recomputes the evidence. Resume uses Git checkpoints, not a harness's own session.

The first harness experiment (H1) runs Pi and mini-swe-agent against OpenCode on the same model, tasks, sandbox, token limit and verifier, and compares tokens, time and acceptance per accepted change. A second (H2) runs Freehand against Codex with Astra 6.3 the same way. Forge stays retired.

Freehand has no sandbox and no approval prompt: every command runs with the rights of its process. In the factory it runs only inside the attempt sandbox ([part 17](../spec/17-execution-environment.md)): its home (`FREEHAND_HOME`) is an empty per-attempt directory, `provider` is pinned with `auth` none and no `api_key_env`, its API base is a forwarder inside the sandbox that relays to the broker socket (the broker identifies the attempt by the socket peer check), `shell_environment_policy` scrubs secret variables, and a `pre_bash` hook refuses pushes, merges and other outward effects. Configuration and hooks are mounted read-only, so the model cannot change them; the hook is defence in depth, not a boundary. The version pin covers the package and its locked dependencies in the warm image, so a dependency bump also triggers requalification. The broker, not Freehand, holds and refreshes plan credentials. Reviewer and critic runs mount the repository read-only, since a hook cannot make the file system immutable. The permit gate still decides every effect.

## Models, routing and quota

The router picks the cheapest qualified way to do each step, and climbs only on evidence. Spend is governed by plans (Anthropic, OpenAI, z.ai, OpenCode Go) and free providers (OpenRouter, Kilo, NVIDIA NIM, OpenCode's free models), not by money.

1. Deterministic tools first: scripts, Git, codemods, tests, static analysis.
2. Narrow observation models: [Clef](https://developers.cloudflare.com/changelog/post/2026-10-01-clef-workers-ai/) for typed decisions with confidence, Clairic for extraction, Jev for calibrated judgments. They are advisory inputs to the rules, never the rule.
3. Free and cheap coding routes for junior work.
4. Plan-based senior harnesses for hard builds and mandatory review.
5. Frontier models only when risk, capability or repeated failure calls for it. Astra 6.3 (`gpt-6.3-astra`, medium effort) is the top of the tier, reserved for the hardest work: size L, security, repeated failure and senior disagreement.

Quota: CodexBar is read every 5 minutes and each window is tracked on its own; 30% is held for evidence-based P0 and P1 until the last 20% of a window, then the rest goes to maintenance, P3 and shadow runs, aiming to use every window on eligible work; spare quota may go unused. Stale or unknown quota counts as empty. Discovery tools (`free-models`, `model-state`) only propose entries, except that a free builder pool admits them by smoke ([part 13](../spec/13-model-registry-and-provider-cron.md#model-source)); promotion goes discovered, smoke (with shadow runs), canary, production, and the owner approves roles that cannot be checked automatically (reviewers, critics, planners). No paid fallback happens silently.

Local inference (llama.cpp with llama-swap) is optional and best kept on a separate machine so it does not compete with builds.

## Human channel

[Hermes](https://github.com/NousResearch/hermes-agent) is the front door, Telegram is the first channel, and GitHub stays the permanent record. Messages use one format and go out through swappable channel adapters, so Slack, Zulip or email can follow. Only the owner approves anything for now.

| Hermes profile | For | Can do | Starts |
| --- | --- | --- | --- |
| `factory-owner` | The owner, one bot per project | Overview, answers and the digest now; the work of the next two rows until a second person joins | Now; each row's work at its own milestone |
| `factory-product-manager` | A product manager, once a second person joins | Intake, spec questions with a recommendation, QA checklists and evidence bundles, product approvals the policy grants | M1 read-only and intake; full loop in M3 |
| `factory-dev` | A maintainer, once a second person joins | Health, failed checks, Maestro dossiers, bounded recovery requests | M1 read-only; bounded actions in M2 and M3 |
| `factory-product-support` | End users of a product | Answers from released docs, structured bug reports | Not before v1.0; end users report through GitHub issues until then |

Profiles are separate Hermes homes provisioned from templates in `integrations/hermes/` in factory-runtime; recent Hermes releases (0.22.x in October 2026) add a profile builder, but provisioning stays scripted so it is reviewable. A profile is a configuration split, not a security boundary: each one gets its own bot token, service account and narrow factory API, with no shell, no repository write, no merge and no credentials. Approvals go through an authenticated confirmation bound to the exact revision or candidate; a bot message or the profile's memory never counts as approval (for now, [part 15](../spec/15-human-channel.md), Decisions). Maestro has no chat agent of its own; it talks through the owner profile, or the developer profile once there is one, and the same request record.

## Verification and proof of work

Nothing certifies its own work. The trusted verifier runs a pinned plan on the exact candidate in its own sandbox, compares it with the pinned base, and binds the report to candidate, base, spec, policy and environment.

| Target | Checks |
| --- | --- |
| Factory code (Rust) | cargo nextest, Clippy, rustfmt; the evidence gate needs a Rust runner adapter for its red then green runs (pytest stays for the Python adapters) |
| guia-la (TypeScript, pnpm, Expo) | `pnpm check`, Vitest through a new runner adapter (M2-06), ESLint, `tsc`, plus the repo's own CI |
| Simulated user (proposed, M2-18) | A Playwright CLI driver starts the Expo web build and walks every flow in the profile feature map that the change touches, plus the WorkSpec flows |
| Cross-cutting, where the repo already has them | CodeQL, TruffleHog or Gitleaks, OSV-Scanner, axe for accessibility |

Proposed until M2-18 is adopted. The simulated user would produce the proof-of-work bundle: a video, screenshots at 390 px width, a Playwright trace and console errors, listed in a manifest with content hashes and stored by reference like transcripts. The bundle would be linked from the PR and the Kanban card, and reviewers and the owner would look at it first. With the matching spec change, a failed flow, a console error, or a UI change with no bundle would block the review route. Until then the owner's short QA checklist on every UI change still applies.

Review follows the specification's ordered reviewer pool, mapped to registry entries rather than model names. Reviewers see the spec, the diff and the evidence, never the builder's reasoning. A reviewer may block on a reproducible analysis of a security, concurrency or data-loss problem when no failing test is practical (see `spec.md`, Review).

## GitHub, CI and merge

The factory acts on GitHub through a GitHub App with scoped installation tokens, held only by the trusted effects runner. Candidate code is pushed to a factory-owned fork; workers never see a GitHub credential. Webhooks are signature-checked, with polling as a backup, and every effect is reconciled against GitHub before a retry.

Before the first push to a repo, an admission check reads its CI: required checks, whether `merge_group` is handled, and risky patterns such as `pull_request_target` or `issue_comment` workflows with secrets (guia-la's `review.yml` is one).

Merge: the factory runs its own small queue in the effects runner. It takes one accepted PR at a time, tests it merged onto the newest main without changing the approved commit, and merges only if the exact verified candidate still passes. Only merges that need no person update the branch first (rule M4), because an update makes a new commit and would void an approval. Only maintenance and reproduced bugs can reach autopilot (dependency patches stay manual for now), each by the owner's grant after 4 weeks in shadow, 10 qualifying decisions and zero unsafe calls in that repository; an attributed regression returns the type to shadow at once, and reactivation needs 2 fresh weeks, 10 new clean decisions and a fresh owner grant. Each repository starts with one lane; the lane rule in part 03 adds or drops lanes from measured waiting and integration failures. Features, vulnerabilities and security incidents, protected areas, diffs over 150 lines and changes to the factory's own safety code (policy, verifier, permits, merge) always need the owner (see `spec.md`). No autonomous deploys. Behind a release gate the rules differ: see [part 09](../spec/09-merge-router-and-queue.md#release-gate).

## Operations, views and backup

- **Deploy.** A pinned release installed as systemd services with their own service accounts; rollback to the previous release, never against an incompatible ledger migration.
- **Host capacity.** At startup and hourly, a probe on each node records CPUs, memory, disk and Docker or KVM presence (cgroup limits win) as a `host_capacity` event. Per-sandbox cost and headroom are policy values; each run reserves them as slots ([part 20](../spec/20-nodes-and-council.md)). Browser runs for the simulated user need a bigger envelope than plain build lanes.
- **Views.** Static HTML and TypeScript pages (Kanban, waiting on you, stuck work, the factory map from `architecture/model.json`) built from ledger exports, phone first, served over loopback or Tailscale only. They never write state.
- **Logs and metrics.** Structured JSONL logs to journald first; OpenTelemetry export later with sensitive content left out. Cost and time are recorded per job from M1.
- **Backup.** SQLite online backup API, restic to Cloudflare R2 (encrypted) nightly, and a scripted restore drill that replays GitHub reconciliation.
- **Heartbeat.** Outside every node: an external dead-man switch the factory pings every 10 minutes with no payload, holding only a ping token. Options: a Cloudflare Worker on a cron trigger, or a hosted check service. Not a GitHub Actions cron, whose schedule drifts.
- **Break glass.** A manual CLI and an emergency stop that work without Hermes or the running daemon.

## Left out on purpose

A public admin UI, autonomous deploys, free agent-to-agent orchestration, a general workflow engine (Temporal, Restate, fabro as orchestrator), Redis, Kubernetes, PostgreSQL, a vector database, a custom universal LLM gateway, and training models. Each can come back only with a measured need and an owner decision.

## Sources

Checked on 2026-12-11. Versions are pinned at install after a smoke test, not here.

- Project: [spec.md](../spec.md), [Factory development and release plan](https://claude.ai/artifact/Erw8QbhTWHoHtbFHjx6B3v), [industry learnings](https://claude.ai/artifact/D63rW2zpwDWpfjEF9Bb3sK), the owner's first stack draft, and the related-repos comparison in the project files.
- [GitHub docs: merging with a merge queue](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-a-pull-request-with-a-merge-queue): organization-owned public repos or Enterprise Cloud only.
- [microsandbox](https://github.com/superradcompany/microsandbox): beta, needs KVM on Linux, SDKs for Python, Rust and TypeScript.
- [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent): v2 line, 2.4.1 on [PyPI](https://pypi.org/project/mini-swe-agent/2.4.1/).
- [Pi coding agent](https://pi.dev/): interactive, JSON, RPC and SDK modes.
- [fabro](https://github.com/fabro-sh/fabro): Rust, MIT, DOT-graph workflows with Git checkpoints.
- [Hermes Agent](https://github.com/NousResearch/hermes-agent) and its [profile builder coverage](https://dev.to/docdavkitty/nous-research-ships-hermes-agent-profile-builder-identity-model-skills-and-mcp-servers-in-one-2emi); 0.22.4 reported as of October 2026 by secondary sources.
- [Clef on Workers AI](https://developers.cloudflare.com/changelog/post/2026-10-01-clef-workers-ai/), [Clairic on OpenRouter](https://openrouter.ai/cloudflare/clairic) (preview), [Jev evaluation preprint](https://arxiv.org/pdf/2609.37647).
- [OpenCode](https://opencode.ai/), [Codex](https://github.com/openai/codex), [Claude Code](https://github.com/anthropics/claude-code).
