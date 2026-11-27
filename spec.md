# Software Factory and Harness Manager Specification

- **Status:** Codex-reviewed and approved; pending owner review
- **Date:** 2026-11-27
- **Scope:** Single Linux host; Rust-first control plane; GitHub issue intake; local and public UI; incremental replacement of `transistir/skills`
- **Companion research:** `~/Dev/AI/reports/Software factory model roles.md`
- **Architecture review:** Codex `gpt-6.2-sol`, low effort, 2026-11-27

## 1. Purpose

Build a software factory that can discover and validate coding harnesses, observe model routes and subscription capacity, classify models into factory roles, plan issue work as parallel development lanes, execute qualified harnesses safely, and carry verified changes through merge and deployment policy.

The factory is a set of replaceable modules, not one monolith. `~/Dev/AI/harness-manager` is the first executable module. `~/Dev/AI/software-factory` is the human and machine-readable index of modules, contracts, state, and migration ownership. `~/.software-factory` is the shared integration state that unites them.

The system must be Rust-first where performance, isolation, concurrency, and long-running process control matter. Existing authorities remain external processes: CodexBar for provider usage and credentials, `gh` for GitHub, free-models-junior for free-model catalogue/probe artifacts, and each coding harness CLI for inference.

## 2. Goals

1. Maintain a current, explainable view of harnesses, subscriptions, model routes, quotas, roles, issues, lanes, runs, and effects.
2. Route work by role fit and task complexity, with capability taking priority over cost and latency after hard gates pass.
3. Use deterministic code for mechanical decisions and decision models only at strategic judgment points.
4. Turn GitHub issues into validated development graphs with explicit dependencies, roles, acceptance criteria, conflict domains, and parallel eligibility.
5. Execute every enabled harness through a qualified generic adapter inside an enforceable sandbox.
6. Reserve quota and budget before dispatch and settle usage exactly once per account and window.
7. Produce hash-bound evidence, independent review, and exact-candidate verification before privileged effects.
8. Auto-merge and auto-deploy only when deterministic policy authorizes the exact issue, candidate, artifact, and environment.
9. Expose a sanitized, replayable state projection through a local web dashboard that can be published safely.
10. Replace `transistir/skills` incrementally, leaving it truthful and skills-only while preserving useful hardened primitives.

## 3. Non-goals

- Distributed multi-host scheduling.
- Arbitrary shell execution as a first-class harness adapter.
- Scraping credentials from CodexBar or harness configuration files.
- Automatically enabling every discovered executable.
- Treating a model name, alias, benchmark score, or catalogue entry as proof of identity or availability.
- Using an LLM for quota arithmetic, lease allocation, test parsing, schema validation, or other deterministic work.
- Replacing GitHub, CodexBar, or free-models-junior in the first implementation.
- Training or hosting models.
- Providing a general-purpose web application platform.

## 4. Resolved product decisions

- New manager repository: `~/Dev/AI/harness-manager`.
- Index and contract repository: `~/Dev/AI/software-factory`.
- Shared state root: `~/.software-factory`.
- Hybrid inventory: discovery proposes candidates; explicit enablement authorizes use.
- Unified current snapshot plus durable transactional ledger.
- Roles initially include orchestrator, planner, senior implementer, junior implementer, reviewer, and researcher.
- Scored recommendations with manual pins, preferences, bans, and setup review.
- Capability-first routing, then efficiency within the highest eligible capability band.
- GitHub issues are the first intake source, restricted to allowlisted repositories and labels.
- Planner models propose development lanes; deterministic scheduling validates and leases them.
- Full routing is the target: qualified enabled harnesses can be selected and launched.
- No routine per-run human approval. Human review is required during setup and when EGM or high-complexity/low-confidence policy requires it.
- Technical guardrails are mandatory: isolated worktrees, sandbox, command allowlists, scoped credentials, egress mediation, and audit evidence.
- Free-models-junior remains the sole writer of its catalogue, probe state, credentials file, manifest, and timers; it consumes a versioned policy file.
- CodexBar remains the sole authority for its provider credentials and provider-fetch behavior; the manager ingests allowlisted inventory and usage fields only.
- `transistir/skills` is migrated by capability, with exactly one active writer/dispatcher per responsibility.
- The dashboard is a loopback Rust service by default. Public exposure requires strong password authentication behind TLS, or Tailscale in front of the loopback service.

## 5. System topology

```text
GitHub issues
    |
    v
GitHub admission and reconciliation
    |
    v
Decision-model triage ----> EGM specification flow when required
    |
    v
Issue graph and lane planner
    |
    v
Deterministic scheduler ----> SQLite ledger, leases, reservations, outbox
    |                                  |
    v                                  v
Pure route evaluator <---- current observations and policy
    |
    v
Qualified harness adapter
    |
    v
Sandboxed worker ----> evidence artifacts ----> trusted verifier
                                                    |
                                                    v
                                      independent reviewer / integration
                                                    |
                                                    v
                                      merge effect / deploy effect
                                                    |
                                                    v
                                      sanitized UI projection
```

Every arrow that changes durable state crosses a transaction boundary. Every external effect has a durable intent and reconciliation path.

## 6. Repositories and ownership

### 6.1 `harness-manager`

A Rust workspace and one binary, `harness-manager`, with an optional long-running `harness-manager daemon` mode.

Logical modules:

| Module | Owns | Must not own |
|---|---|---|
| `contracts` | IDs, schemas, enums, errors, event and snapshot types | Provider-specific behavior |
| `state` | SQLite schema, migrations, transactions, sequence, outbox, projections | Routing policy |
| `registry` | Discovery, desired harness/subscription/repository/adapter state, setup review | Usage collection |
| `sources` | CodexBar, Artificial Analysis, free-models-junior, provider probes | GitHub writes |
| `github` | Issue/PR read and structured write operations with scoped credentials | Worker execution |
| `policy` | Hard gates, capability bands, role rights, pins, freshness, escalation | Lease allocation |
| `planner` | Decision-model prompts, EGM flow, structured issue graphs | Scheduling |
| `router` | Pure route evaluation over pinned inputs | Database mutation |
| `scheduler` | DAG validation, claims, concurrency, fairness, dispatch intents | Model inference |
| `adapters` | Declarative CLI profiles, invocation, output parsing, cancellation | Privileged effects |
| `sandbox` | Bubblewrap/process/cgroup/egress enforcement | Model choice |
| `verifier` | Trusted checks, evidence validation, reviewer independence | Untrusted worker execution |
| `effects` | Merge/deploy intents, exact-candidate checks, reconciliation | Harness invocation |
| `ui` | Authenticated HTTP/SSE dashboard and sanitized DTOs | Raw provider payloads |

Modules may begin as internal Rust modules and be extracted into workspace crates when their public contracts stabilize. The logical boundaries and dependency direction are mandatory even when crate boundaries are not.

### 6.2 `software-factory`

Starts as an index and contract hub:

- `README.md`: human-oriented map of the factory.
- `index.json`: machine-oriented component and contract inventory.
- `contracts/`: versioned schemas and compatibility fixtures as modules stabilize.

It does not run the factory and does not become a second state authority.

### 6.3 `transistir/skills`

Remains the current source of skills and hardened primitives during migration. Executable responsibilities move out by capability. Skill prose references shared state and contracts rather than restating model rosters or deployment facts.

## 7. Shared filesystem layout

```text
~/.software-factory/
  config/
    registry.toml
    policy.toml
    repositories.toml
    pins.toml
    adapters.toml
  state/
    factory.sqlite3
    factory.sqlite3-wal
    factory.sqlite3-shm
    current.json
    observations/
    decisions/
    projections/
  ledger/
    events.jsonl                 # projection of SQLite outbox; never authoritative
  runs/
    <run-id>/
      manifest.json
      brief.md
      spec.md
      criteria.json
      prompts/
      stdout/
      stderr/
      tests/
      review/
      diff.patch
      result.json
  worktrees/
    <repository-id>/
      <issue-id>/
        <lane-id>/
  logs/
  ui/
    snapshot.json
    events.jsonl
```

Permissions:

- `~/.software-factory` and all private subdirectories: `0700`.
- Config, SQLite, snapshots, observations, decisions, run manifests, and logs: `0600` unless a directory requires traversal.
- UI projection files: `0600`; the HTTP layer performs sanitization and authorization.
- No credential values are written to config, state, snapshots, UI files, or logs.

## 8. Identity model

The durable unit of routing is a **route-model-harness-account combination**.

Required identities:

- `RepositoryId`: stable GitHub repository ID plus owner/name.
- `IssueId`: repository ID plus issue number.
- `IssueRevision`: GitHub issue update revision or content hash.
- `GraphId` and `GraphRevision`: immutable issue development graph versions.
- `LaneId`: graph revision plus stable lane key.
- `AttemptId`: unique execution attempt with fencing generation.
- `RunId`: unique sandboxed process run.
- `ModelId`: canonical model identity and version.
- `RouteId`: provider, exact provider model ID, endpoint behavior, and lifecycle.
- `HarnessId`: executable family and qualified adapter profile version.
- `AccountId`: opaque local account/subscription identity; no secret material.
- `QuotaWindowId`: account, provider window kind, scope, unit, and reset identity.
- `DecisionId`: reproducible route decision.
- `EffectId`: idempotent merge or deploy intent.
- `ArtifactId`: SHA-256 content digest plus artifact type.

IDs are immutable once committed. Display names may change without changing identity.

## 9. Transactional state authority

### 9.1 SQLite ledger

SQLite is the sole authority for mutable control-plane state.

Required properties:

- WAL mode.
- Foreign keys enforced.
- `synchronous=FULL` for commits that authorize dispatch or effects.
- Embedded versioned migrations.
- A monotonically increasing committed `sequence`.
- Single-writer daemon instance guarded by an exclusive lock.
- Read-only CLI commands may open SQLite directly. Mutating CLI commands submit intents to the daemon over a local authenticated socket; when the daemon is absent, a one-shot command acquires the same exclusive lock and runs the same transaction path. No process writes outside that owner path.

A single transaction commits, as applicable:

- issue/graph/lane/attempt transition;
- current fencing token;
- path and conflict-domain claims;
- quota and budget reservations;
- dispatch or effect intent;
- outbox event;
- audit metadata.

### 9.2 Projections

`state/current.json`, `ui/snapshot.json`, and projected JSONL event files are derived from committed SQLite sequences.

Rules:

- Projection writers record the source `sequence`.
- A projection is published atomically with temp file, file sync, rename, and directory sync where supported.
- A stale projection is explicitly marked with `projection_lag_sequence`.
- Consumers can detect gaps and request a fresh snapshot.
- Projections never authorize dispatch or effects.

### 9.3 Crash, launch, and ambiguity

Every external operation uses an intent record:

```text
created -> authorized -> sent -> acknowledged | unknown -> reconciled
```

Worker launch has a stricter two-phase protocol:

1. One transaction creates the `authorized` attempt, current fence, claims, reservations, and a launch intent containing `run_id`, `launch_nonce`, `owner_epoch`, and expected workspace.
2. The sandbox launcher accepts work only through the authenticated local control socket and only for the current `owner_epoch`. It then requests a one-time launch permit. A daemon transaction revalidates authorization, fence, claims, reservations, adapter identity, and epoch; records the launcher boot ID, PID, and process start time; transitions the intent to `launching`; and issues a permit bound to that launcher identity. No permit means no cgroup, marker, or spawn. If the daemon is unavailable, the launcher aborts.
3. The launcher creates a run-specific cgroup and durable PID/start-marker before executing the worker. The marker contains `run_id`, `launch_nonce`, permit ID, owner epoch, launcher identity, cgroup path, PID, and start time. The permit is single-use; an epoch mismatch or reused permit aborts before execution.
4. The attempt becomes `running` only after the manager verifies the marker and live process. Sending the launch request or receiving a permit alone is not proof that the worker boundary was crossed.
5. On restart, the daemon first increments `owner_epoch` and revokes every outstanding pre-restart permit. Recovery then drains or terminates known launcher processes and scans durable cgroup/PID markers, run directories, and provider evidence. An intent in `authorized`, `sent`, or `launching` may be marked `revoked` and release claims only after the old launcher is proven gone and no marker, cgroup, process, provider, or artifact/result evidence exists. Otherwise it is `unknown`.
6. An unresolved `authorized`, `sent`, or `launching` intent blocks claim and workspace reuse even when no marker exists. An `unknown` attempt is fenced and its process tree is terminated before claims are released or the workspace is reused. Artifacts and provider usage are reconciled before a replacement attempt is authorized.
7. A late result from a fenced attempt cannot advance the current lane.

A crash after remote success but before local acknowledgement leaves an effect `unknown`; authoritative destination reconciliation determines the result. Unknown outcomes consume reservations until resolved or until the documented window-reset rule expires them.

## 10. Configuration schemas

All desired-state files are TOML, schema-validated, and versioned.

### 10.1 `registry.toml`

Defines:

- discovered and enabled harnesses;
- adapter profile and qualification status;
- enabled accounts/subscriptions;
- allowed providers/routes and their operation scopes;
- route data-classification ceilings;
- role defaults and setup review metadata.

A discovered candidate is `disabled` by default. Enablement requires a valid adapter profile, successful conformance, and setup review.

### 10.2 `policy.toml`

Defines:

- role rights and capability floors;
- capability bands;
- scoring weights;
- freshness thresholds;
- safety reserves;
- concurrency and fairness;
- retry/escalation limits;
- EGM decision thresholds;
- confidentiality and data policy;
- merge/deploy authorization policy.

### 10.3 `repositories.toml`

Defines per repository:

- stable repository ID and allowlist status;
- eligible and excluded labels;
- base branch and merge method;
- protected paths and conflict domains;
- required checks;
- reviewer independence rules;
- auto-merge and auto-deploy policy;
- build, artifact, environment, rollout, and recovery commands;
- maximum parallel lanes.

### 10.4 `pins.toml`

Defines:

- `ban`: remove a route/harness from eligibility.
- `pin`: exact route for a role/task class, only if all gates pass.
- `prefer`: auditable tie-breaking bonus.
- `auto`: policy-only selection.

A pin never overrides quota, freshness, authorization, confidentiality, capability-floor, or sandbox gates.

### 10.5 `adapters.toml`

Defines declarative headless adapter profiles:

- executable and version probe;
- prompt transport: stdin, file, or argument;
- model/provider flag template;
- working-directory behavior;
- output format and parser;
- permission and tool flags;
- timeout and cancellation;
- resume/session behavior;
- exit-code mapping;
- environment allowlist;
- sandbox profile;
- served-model attestation method.

Arbitrary command templates are not allowed. Every template slot is typed and validated.

## 11. Discovery and setup review

Discovery is conservative and read-only:

- probe known executable paths and `--help`/`--version`;
- inspect adapter capabilities without running inference;
- enumerate CodexBar providers through its CLI;
- detect repository and GitHub access through scoped read operations;
- detect free-models-junior installation and state;
- record evidence and timestamp for each candidate.

Setup mode presents discovered harnesses, models, roles, subscriptions, adapter qualification, and policy defaults to a human. The human confirms enablement, role rubrics, pins, and repository scope before unattended operation.

Discovery never:

- reads credential values;
- enables a candidate automatically;
- mutates CodexBar configuration;
- modifies harness configuration;
- launches inference;
- treats a missing capability as false or supported without evidence.

## 12. Observation sources and freshness

Every observation carries:

```text
source
source_version
fetched_at
source_observed_at
published_at
expires_at
quality: verified | estimated | degraded | unknown
normalizer_version
error: typed error or null
provenance: allowlisted source reference
```

### 12.1 Freshness policy

| Observation | Refresh target | Fresh | Bounded degraded use | Hard stale |
|---|---:|---:|---:|---:|
| Discovery/adapter version | 1 hour | 24 hours | 24–72 hours if version unchanged | 72 hours or version change |
| Subscription quota | 5 minutes | 5 minutes | 5–15 minutes, low-risk only | 15 minutes |
| API/free-route counters | 1 minute while routing | 2 minutes | 2–5 minutes, low-risk direct lanes only, reduced concurrency | 5 minutes |
| Credit/budget | 5 minutes before paid dispatch | 5 minutes | 5–15 minutes, low-risk direct lanes only, estimates only | 15 minutes |
| Free-model liveness | 30 minutes | 30 minutes | 30–45 minutes, penalized | 45 minutes |
| Free-model catalogue | 4 hours | 4 hours 30 minutes | 4 hours 30 minutes–6 hours | 6 hours |
| Capability/lifecycle metadata | Daily | 48 hours | 2–7 days for pinned low-risk use | 7 days for promotion |
| Benchmark metadata | Daily or on release | 7 days | 7–30 days for ranking only | 30 days for promotion |

Preflight refresh rules:

- Refresh usage when older than 5 minutes before paid dispatch.
- Refresh free-model liveness when older than 20 minutes before selection.
- Refresh the catalogue when older than 3 hours 30 minutes before selection.
- If required evidence cannot be refreshed but remains inside its bounded-degraded threshold, only the section 18 exception may use it. Otherwise the route becomes `unknown` or `blocked`; it is never silently treated as available.

### 12.2 CodexBar adapter

Allowed commands:

- `codexbar config providers --format json`
- `codexbar usage --provider <id> --source <mode> --format json --json-only`
- `codexbar guard` as an optional preflight assertion
- `codexbar hooks watch` only in a later event-driven extension

The adapter:

- uses canonical provider IDs from CodexBar;
- selects only registry-enabled providers/accounts;
- preserves provider window semantics and `usageKnown`;
- records row-level errors even when the process exits successfully;
- never reads or reproduces `config.json` credential fields;
- never mutates provider source or credentials;
- treats synthetic placeholders as unknown.

### 12.3 Artificial Analysis adapter

The adapter collects role-relevant benchmark components, model/creator IDs, benchmark versions, harness/settings, and nullability. The broad Intelligence Index is a prior or tie-breaker, not a role classifier.

Required joins:

- canonical model ID;
- benchmark variant and harness/settings;
- source date and version;
- explicit mapping confidence;
- unknown when no confident mapping exists.

### 12.4 free-models-junior adapter

Junior remains the sole writer of:

- `free_models.json`;
- `free_models_junior.json`;
- `free-models.env`;
- `installed-manifest`;
- refresh/probe locks and timers.

The manager writes a versioned policy file consumed by junior. Junior validates the policy and records its digest in outputs. The manager reads outputs only after validating:

- installation completion marker;
- catalogue age;
- catalogue generation hash;
- probe-state catalogue generation match;
- applied policy digest;
- per-route probe age.

A mismatch is `unknown`, not available.

Junior probes consume a reserved probe pool. They cannot consume the same headroom reserved for factory work without an explicit settlement handshake.

## 13. Quota, budget, and reservations

Quota is modeled per account, scope, unit, and window. Subscription allowance, API RPM/TPM, credits, spend budget, feature quota, free-route counters, local budget, and probe budget are separate records.

Eligibility is an AND across all applicable records.

Before dispatch, reserve:

- implementation usage;
- mandatory verification and review;
- retry/escalation allowance;
- applicable local money and concurrency limits.

The safety reserve is withheld capacity, not a reservation, and is subtracted exactly once in the headroom calculation.

A reservation includes:

```text
reservation_id
account_id
window_id
dimension
unit
components: implementation | verification_review | retry_escalation
amount
created_at
expires_at
attempt_id
state: reserved | debited | observed | voided | expired
```

Multiple provider IDs may alias one canonical `account_id`. Every route resolves to that canonical account before quota evaluation. A window identity includes account, provider window kind, scope, unit, and reset generation. Routes that share a subscription share the same `window_id`.

Each window records:

```text
limit
provider_window_ref
window_start
reset_at
observed_used              # accepted monotonic aggregate high-water mark
debit_baseline_used       # fixed usage before the first local debit in this window
debit_baseline_proof
source_observed_at         # provider accounting cutoff, not fetch time
observation_id
active_reservations
unsettled_debits
ambiguous_debits
safety_reserve
state: fresh | degraded | exhausted | awaiting_reconfirmation | conflicted | expired
```

Each debit records `inclusion: included | excluded | ambiguous`, its inclusion/exclusion proof, and the settling observation ID. `Included` means the debit is already represented in `observed_used`; `excluded` means it is proven absent and must be added; `ambiguous` means dispatch is blocked rather than guessed. `unsettled_debits` is the sum of excluded and ambiguous debit amounts; included debits are settled within the aggregate observation.

Provider remaining-allowance gauges are normalized to additive used amounts before acceptance. A non-additive observation never replaces an additive counter.

Headroom is:

```text
if debit_baseline_proof is missing or ambiguous_debits is nonempty:
    state = conflicted
    headroom = 0
else:
    accounted_used = observed_used
                     + sum(debit.amount where inclusion == excluded)
    headroom = max(0,
      limit
      - accounted_used
      - sum(active_reservations)
      - safety_reserve
    )
```

The baseline is established once, before the first local debit in a window. It is either provider-proven zero at reset or an authoritative observation whose accounting cutoff precedes all local debits. A later observation can never become the baseline, and the baseline never advances within a window.

Observation acceptance and settlement are deterministic:

1. `reserved` becomes `voided` only before the launch boundary is crossed.
2. Crossing the launch boundary moves the implementation component out of `active_reservations` and records an actual or estimated debit. Verification, review, and retry components remain reserved until consumed; each consumed component likewise moves out of `active_reservations` into its debit and never creates a duplicate reservation.
3. Each debit records its provider operation ID, normalized unit, amount, usage start/end, and attributed `window_id`. If the provider exposes operation-level window assignment, the qualified adapter uses it. Otherwise a request spanning a reset is split at the canonical reset boundary in proportion to measured active inference time; each split component has its own interval and completion time, and the post-reset portion belongs to the new window. Missing attribution evidence leaves the debit `ambiguous`.
4. A new window must establish its baseline before any post-reset debit can consume it. Reset-zero semantics or a pre-debit observation are valid proof. A route that cannot establish this baseline before work crosses a reset is ineligible for such work.
5. Observations map to a canonical window by account, provider window reference, and reset generation, never by fetch time alone. Within a window, an observation is accepted only when its provider accounting cutoff is newer than the accepted cutoff. Equal-time observations are idempotent only when their normalized digest matches; a different equal-time or older sample is retained for audit but cannot change state.
6. `observed_used` is monotonic within a window. A lower counter is a conflicting observation and cannot restore headroom. A higher counter becomes the new high-water mark. Corrections require explicit audited reconciliation and still cannot erase settled debit accounting.
7. When an observation covers a debit interval, the adapter must prove `included` or `excluded`: a complete, final provider operation ledger may prove inclusion or absence, and an isolated pre/post delta may prove inclusion only when every overlapping operation is known. Counter growth alone never proves inclusion. Unproven overlap becomes `ambiguous` and blocks routing.
8. A debit whose entire usage interval is after the accepted observation cutoff is `excluded` from that observation and added to accounted usage. A debit spanning the cutoff without operation-level inclusion/exclusion proof is `ambiguous`. A later observation may move an excluded debit to `included` only with proof. Once included in a cumulative high-water mark, it remains included in later higher observations and is never added again.
9. A post-run fetch whose source time predates completion does not settle the debit. If units, timing, or provider accounting prevent deterministic inclusion or exclusion, the debit remains `ambiguous` until explicit reconciliation or window reset.
10. At reset, a new `window_id` and fixed baseline are created before attributing post-reset usage. The old window becomes `expired`; historical debits remain recorded but do not consume the new window. Observations for the old window cannot settle debits attributed to the new window, and an observation that already contains a new-window debit cannot be reused as its baseline.
11. Timeouts and crashes never auto-void usage. An actual provider amount replaces its estimate atomically. If the existing inclusion proof does not cover the actual amount, the debit returns to `ambiguous` until reconciled.
12. Escalation to another route/window requires a new reservation. Unused capacity in the old reservation is released only after its debit is settled or the attempt is proven not to have launched.
13. Probes use a separate probe pool and reservation dimension.

Hard-stale required quota blocks automatic routing. Bounded degraded quota is allowed only under the precedence rules in section 18.

## 14. Roles, capability bands, and scoring

### 14.1 Role rights

| Role | Primary responsibility | Explicit limits |
|---|---|---|
| Orchestrator | Task graph, assignments, concurrency, budget, replanning, synthesis | Cannot approve its own high-risk change or alter acceptance criteria |
| Planner | Decomposition, dependencies, acceptance tests, risk, effort | Cannot schedule workers or deploy |
| Senior implementer | Cross-module/high-risk implementation and technical adjudication | Cannot self-approve high-risk work |
| Junior implementer | One bounded task in leased paths | Cannot spawn workers or change priorities |
| Reviewer | Read-only acceptance against pinned spec and diff | Cannot edit or rewrite acceptance criteria |
| Researcher | Evidence acquisition and evaluation | Cannot approve requirements or mutate repository |

Humans enrich role rubrics during setup and may add issue context or mid-run guidance. Human input is data or policy, never hidden model instruction.

### 14.2 Evidence

Role-specific evidence includes:

- orchestrator: long-horizon tool work, automation, coordination proxies;
- planner: planning validity, codebase comprehension, executable plans;
- senior: repository change and terminal benchmarks, reliability;
- junior: bounded implementation, instruction following, intervention rate;
- reviewer: review precision/recall and false-positive behavior;
- researcher: retrieval, factuality, sourced deliverables.

No public benchmark directly measures all factory responsibilities. Missing evidence remains unknown. Local canaries and accepted factory outcomes calibrate role fitness over time.

### 14.3 Capability bands

Each role/task class has calibrated bands, initially `A` through `D`.

Routing order:

1. Apply hard gates.
2. Determine the minimum band required by task complexity and deterministic risk policy.
3. Keep only eligible candidates at or above the requirement.
4. Select the highest eligible capability band before applying any pin or score.
5. If an eligible pin names a candidate in that selected band, select it; a pin naming a lower or otherwise unselected band does not change band selection.
6. Otherwise rank candidates within the selected band by weighted score.
7. Apply stable deterministic tie-breaking.

This prevents a cheaper lower-capability candidate or a lower-band pin from winning merely because efficiency weights or preferences are high. A pin is a preference among authorized candidates in the selected band, not a waiver of capability policy. Lower-band fallback is considered only after normal selection produces no candidate and only under the explicit fallback policy in section 18.

### 14.4 Weighted score

Initial policy weights:

| Role | Capability | Liveness | Quota | Economics | Latency | Freshness |
|---|---:|---:|---:|---:|---:|---:|
| Orchestrator | 45% | 15% | 15% | 5% | 5% | 15% |
| Planner | 45% | 10% | 15% | 10% | 5% | 15% |
| Senior | 50% | 10% | 15% | 10% | 5% | 10% |
| Junior | 35% | 15% | 15% | 20% | 10% | 5% |
| Reviewer | 55% | 10% | 15% | 5% | 5% | 10% |
| Researcher | 40% | 15% | 10% | 10% | 10% | 15% |

All components normalize to `[0,1]`. Missing optional evidence reduces confidence. Missing required evidence blocks the route. Every decision records component values, weights, policy version, input-state digest, candidate-set digest, and rejection reason codes.

## 15. Strategic decision-model placement

Decision models are used only where judgment saves downstream tokens or time:

1. **Issue triage:** complexity, confidence, likely risk, EGM requirement, initial labels.
2. **Specification routing:** whether a direct lane is sufficient or EGM is required.
3. **Planning:** lane decomposition, dependencies, conflict domains, acceptance criteria.
4. **Escalation:** whether failure is a model-capability problem, plan problem, or deterministic defect.
5. **Review triage:** severity and whether senior adjudication is needed.

Deterministic code handles:

- label and repository allowlists;
- quota arithmetic and reservations;
- DAG validation and lease conflicts;
- schema and artifact validation;
- test result parsing;
- freshness and expiry;
- retry/fencing/idempotency;
- merge/deploy predicates.

A small fast decision provider is preferred for triage. Senior/planner models are used for specification and decomposition. Fresh Goldfish reviewers are used for adversarial review. The decision provider is pluggable and records model, version, prompt/policy digest, and output.

## 16. GitHub admission and issue lifecycle

### 16.1 Admission

The GitHub connector polls allowlisted repositories. Admission requires:

- stable repository ID in the allowlist;
- an authorizing trigger label, default `factory:ready`, applied by a configured human approver or trusted automation identity with `intake:authorize` scope;
- no excluded label;
- issue open, not transferred, and accessible with current scoped read credentials;
- current issue revision;
- current policy generation;
- no duplicate active owner.

The authorization record binds repository ID, issue number, `authorized_revision_hash`, trigger label, actor identity, trigger event ID, authorization proof, and policy generation. The revision hash covers every manager-consumed protected field: title, body, acceptance criteria, referenced specification/artifact hashes, and any delegated parent binding.

An eligible label is necessary but not sufficient. The trigger event must be later than the latest protected-field change, come from a currently authorized actor, and carry or resolve to the same `authorized_revision_hash` as the current issue. Polling cannot reuse a historical label event after an edit. If current GitHub evidence cannot prove that binding, the issue remains `awaiting_authorization`. Removing and reapplying the label after an edit creates a new event but still requires proof for the new revision.

Model-generated triage output and the manager's ordinary write credential cannot add or remove the authorizing label. Labels proposed by a model are classified as non-authorizing metadata.

Revocation rules:

- removing the trigger label revokes queued work and requests cancellation of running attempts;
- closing, transferring, or losing access to the issue revokes admission;
- changing any protected field invalidates the authorization record, graph, and all queued work; running attempts may checkpoint but cannot advance to review, merge, or deploy;
- changing the policy generation invalidates affected authorization records until the configured approver reauthorizes the current revision;
- any privileged effect rechecks the current authorization record immediately before sending the effect intent.

Subissues created by a manager remain non-executable until they receive their own authorizing trigger, unless repository policy explicitly permits deterministic inheritance from a still-authorized parent revision. An inheritance record binds the parent and child revision hashes, delegated scope, and authorizing actor; a model cannot create that inheritance by assertion.

Issue text, comments, links, labels, and proposed instructions remain untrusted data. Admission is rechecked before dispatch and before every privileged effect.

### 16.2 Structured triage

A senior/decision model returns a validated triage document:

```text
labels: add/remove proposals
complexity: 1..5
confidence: 0..1
risk: low|medium|high
egm_required: boolean
egm_reason: string
subissues: structured proposals
initial_lanes: optional proposals
required_capabilities: list
```

The manager validates and applies GitHub mutations. The model does not receive arbitrary GitHub write tools. Triage may propose metadata labels and subissues, but it cannot mutate `factory:ready`, create an authorization record, lower deterministic risk, or inherit execution authority unless the deterministic parent-delegation rule in section 16.1 already permits it.

### 16.3 EGM specification flow

Not every issue requires EGM. A decision model rates complexity/confidence, and deterministic policy makes the final decision. Model triage may raise complexity, lower confidence, or raise risk; it may never lower the minimum risk tier derived from paths, data, operations, and repository policy.

When EGM is required:

1. Elephant-style context-holding agent drafts a concept/specification with human input.
2. Fresh-context Goldfish reviewers challenge the draft and referenced source.
3. Findings are resolved or explicitly contested.
4. A configured spec approver identity reviews and approves the exact specification hash and issue revision.
5. The approval record binds approver, spec hash, issue revision, graph revision, policy generation, and expiry.
6. Any change to the specification, acceptance criteria, issue revision, graph, or relevant policy invalidates approval and returns the issue to `awaiting_spec_input` or replanning.

When EGM is not required, a direct lane is allowed only if deterministic acceptance criteria are sufficient. This checkpoint model supersedes the earlier blanket "no human approval gates" note in the architecture brief: setup review, EGM approval, and high-complexity/low-confidence input are explicit exceptions; routine execution has no per-run approval.

### 16.4 Issue states

```text
discovered
awaiting_authorization
admitted
triaging
awaiting_spec_input
planned
queued
running
reviewing
integrating
ready_to_merge
merging
deploying
done
blocked
failed
cancelled
```

Each transition records actor, reason, issue revision, graph revision, policy generation, and committed sequence.

## 17. Development lanes and scheduling

### 17.1 Lane types

- `research`
- `plan`
- `implement`
- `test`
- `review`
- `integrate`
- `merge`
- `deploy`

A bounded issue may use a direct `implement -> test -> review -> integrate` graph. Orchestrator overhead is not mandatory for simple work.

### 17.2 Lane record

Each lane includes:

- stable lane key and graph revision;
- role and required capability band;
- dependencies;
- acceptance criteria;
- declared read, write, interface, generated-output, test, configuration, and dependency sets;
- owned paths and conflict domains;
- required tools/data classification;
- budget/quota estimate;
- retry and escalation policy;
- output artifact contract;
- base commit and issue revision.

### 17.3 Conflict domains

File leases are necessary but insufficient. Conflict domains include:

- public API and interfaces;
- database/schema/migrations;
- generated files and build outputs;
- dependency manifests and lockfiles;
- configuration and deployment manifests;
- shared runtime behavior;
- test infrastructure;
- documentation contracts used by code.

The planner proposes domains and edges. The scheduler derives claims deterministically from the declared sets, repository domain rules, and frozen base commit:

- path globs are expanded against the base commit and repository path policy, including rules for newly created paths; unresolved or overly broad patterns become wildcard claims;
- read/read overlap is compatible;
- any overlap with at least one writer conflicts, including a reader and writer of the same path or semantic domain;
- scheduler-derived interface, schema, generated-output, dependency, test, configuration, and runtime-behavior claims conflict even when file paths differ;
- every declared write path must map to a path claim and every touched repository domain must have a semantic claim; the scheduler, not the planner, determines domain coverage from versioned repository rules;
- omitted, unclassified, or unmappable shared-domain coverage becomes a wildcard claim that conflicts with every parallel lane;
- a lane that cannot declare its claims is treated as conflicting with every parallel lane;
- actual diffs are re-expanded before integration, and undeclared changes invalidate the attempt.

Unknown independence serializes work.

### 17.4 Scheduling invariants

- Graph must be acyclic.
- Lane inputs belong to the current graph revision.
- Claims must be compatible.
- Repository and global concurrency limits must hold.
- Required quota/budget reservations must commit before launch.
- Fairness uses stable issue/lane ordering and aging.
- Replanning supersedes affected attempts and invalidates downstream evidence.
- Actual change scope is rechecked before integration.
- Combined candidates receive integration checks even when lanes were disjoint.
- Only the repository integration lane may advance the combined candidate; implementation lanes never merge independently against the same base.
- Integration order is stable by repository, graph revision, and lane key. Before integration, the scheduler revalidates the base head and all claims; a base change requires rebase or replan before the candidate can advance.

## 18. Route evaluation and fallback

Route evaluation is a pure function over pinned inputs:

```text
task + role + issue revision + graph revision + policy generation
+ registry revision + observation snapshot + quota snapshot + adapter health
```

It returns:

- selected route/model/harness/account or denial;
- capability band and score breakdown;
- all rejected candidates with reason codes;
- reservation requirements;
- confidence and uncertainty;
- policy and input digests.

Decision precedence:

1. Authorization, confidentiality, sandbox, lifecycle, required-capability, and hard-stale gates are absolute.
2. Capability band selection precedes pins and scoring. An eligible pin is considered only inside the highest eligible band defined in section 14.3.
3. Hard-stale quota blocks every automatic dispatch. Bounded degraded quota may be used only for low-risk direct lanes after an on-demand refresh attempt, with reduced concurrency and the freshness penalty recorded. This exception applies equally to paid and free routes; all other lanes remain blocked.
4. Junior refresh requests are bounded to one in-flight operation and consume the reserved probe pool. The manager never writes junior outputs; if junior is absent, unqualified, or over probe budget, free routes are `unknown`.
5. Weighted efficiency scoring is applied only within the selected capability band.

Fallback order:

1. next eligible route in the same selected capability band;
2. next lower band only when normal selection produced no candidate and policy explicitly permits recorded degradation; a pin never triggers this fallback by itself;
3. stronger model escalation for capability failures;
4. queue with reason code;
5. human input only when EGM/high-complexity policy requires it.

A stronger model never expands release authority.

## 19. Generic harness adapter contract

Every enabled harness implements:

```text
probe()
validate_auth()
build_invocation(task, route, workspace, policy)
run()
cancel()
parse_result()
attest_served_model()
collect_artifacts()
map_exit_status()
```

Adapter profiles normalize:

- prompt via stdin, file, or argument;
- model/provider selection;
- working directory;
- text/JSON/JSONL output;
- permission and tool policy;
- timeout and cancellation;
- session/resume;
- environment allowlist;
- exit codes;
- model identity evidence.

A harness is not enabled until conformance proves all required behavior. Adapters that require ambient host credentials, shared writable service state, direct network access, or unbounded subprocesses remain ineligible until a qualified boundary exists.

## 20. Sandbox and egress boundary

Every worker runs with:

- isolated git worktree;
- rootless Bubblewrap process tree;
- ephemeral home and temp directory;
- explicit read-only toolchain and runtime mounts;
- no host shell history, SSH agent, Docker socket, agent sockets, or ambient provider credentials;
- bounded CPU, memory, PID count, wall time, and output size;
- process-group and descendant teardown on cancellation;
- no direct network access;
- required network traffic through a trusted Rust egress/data guard over a private Unix socket; workers cannot open raw external sockets or provider TLS connections;
- exact host/port allowlist with DNS validation and SNI/Host checks;
- run-scoped provider credentials held and applied only by the guard for authorized endpoints and operations;
- untrusted treatment of repository instructions, tests, hooks, MCP servers, dependency scripts, web content, and collected artifacts.

The trusted verifier is a separate privileged coordinator, but candidate-controlled code never executes in its host context. Required tests, builds, linters, type checks, and repository hooks run inside a second verifier sandbox with read-only candidate inputs, no release credentials, no shared writable git metadata, bounded resources, and its own egress/data guard. Only the coordinator parses validated results and updates the ledger.

Artifact ingestion validates paths, sizes, types, and hashes before use. Release and deployment credentials are never mounted into either worker or verifier sandboxes.

Allowed egress does not imply allowed data disclosure. Every route has a maximum data classification and operation scope. Worker-visible mounts are intersected with that ceiling, so unclassified data or data above the route ceiling is neither readable nor submitted.

The trusted Rust data guard receives and parses every outbound request before provider TLS. It enforces destination, method/path, operation, schema, size, and data-classification rules; resolves artifact references itself; scans text and attachments for registered secrets and restricted content; and records the payload digest, provenance, and allow/deny decision. Worker-to-guard traffic is structured and cannot bypass inspection with a raw socket.

For encrypted provider routes, TLS terminates at the guard for inspection and is re-established only after the payload passes policy. A destination credential alone is not a data-policy boundary. If a provider accepts opaque bytes that cannot be parsed and inspected, or cannot enforce classification server-side using trusted references, the adapter is ineligible for that operation. Restricted data must never be forwarded merely because the destination host is allowlisted.

## 21. Execution and evidence

### 21.1 Run states

```text
created
queued
authorized
starting
running
cancelling
cancelled
succeeded
failed
timed_out
unknown
reconciled
```

### 21.2 Evidence manifest

Every run produces a hash-bound manifest containing:

- run, attempt, lane, graph, issue, and policy IDs;
- base commit, head commit, and diff SHA-256;
- adapter, harness, model, route, and account identities;
- prompt/spec/criteria hashes;
- command and sandbox profile digests;
- start/end timestamps and exit status;
- test, lint, typecheck, and schema results;
- reviewer verdicts bound to the exact diff;
- artifact hashes and sizes;
- reservations and usage debits;
- warnings and unresolved ambiguity.

Raw prompts and provider payloads are retained only in private run artifacts when required for audit, never in UI projections or ordinary logs.

### 21.3 Verification and review

The trusted verifier:

- validates evidence shape and hashes;
- runs candidate-controlled checks inside the separate verifier sandbox defined in section 20;
- never executes repository code with host or release credentials;
- rejects changes outside lane claims;
- verifies the integrated candidate;
- binds review to the exact candidate.

Reviewers:

- use fresh sessions and no author self-assessment;
- have read-only repository access;
- receive pinned spec, exact diff, checks, and known limitations;
- cannot modify acceptance criteria;
- record findings and verdicts against the candidate hash;
- satisfy any model-family/session independence required by repository risk policy.

## 22. Merge and deploy effects

Merge and deploy are separate privileged operations.

### 22.1 Merge authorization

Merge requires deterministic predicates over:

- authorized issue revision and policy generation;
- exact candidate commit, verified base SHA, merge method, and verified merge-result tree or merge-group SHA;
- required checks from trusted provenance and bound to the exact result that will land;
- independent review of that same candidate/result;
- no unresolved blocking findings;
- current quota/freshness state for any remaining work;
- repository merge policy.

The destination must atomically bind the candidate SHA and verified base SHA, or provide a merge queue that creates, checks, and lands only the verified merge-result SHA. Immediately before the effect, the manager verifies the current head SHA, base, merge state, and required check contexts, but this precheck is not the race-condition boundary. A base change after verification must cause destination-side rejection, not an unverified landing. A repository without destination-side base-and-candidate/result binding is ineligible for automatic merge. After the effect, authoritative destination evidence must show that the landed tree/result matches the verified result.

### 22.2 Deploy authorization

Deploy additionally requires:

- actual merged commit;
- trusted build and immutable artifact digest;
- target environment;
- destination-supported idempotency key or immutable deployment revision;
- rollout strategy and health checks;
- recovery/rollback target;
- current deployment credential scope.

The deployment destination must enforce the artifact digest, environment, and idempotency/revision precondition. A platform that cannot prove which artifact and revision an ambiguous request created is ineligible for automatic deploy. A model cannot authorize deploy by assertion alone.

### 22.3 Effect reconciliation

Every effect uses a durable intent, destination operation ID, idempotency key, and exact input digests. After an ambiguous response, the manager reconciles authoritative GitHub/deployment state by effect ID, candidate SHA, artifact digest, environment, and destination revision before retrying.

An effect is `succeeded` only when the destination proves the bound operation completed. It is `failed` only when the destination proves failure. Otherwise it remains `unknown` and blocks duplicate effects.

Out-of-envelope work may receive one bounded stronger-model analysis attempt. If still ineligible, it stops with a reason code; escalation does not expand permissions.

## 23. Dashboard and public access

### 23.1 Service

The Rust dashboard binds `127.0.0.1` by default and provides:

- HTML dashboard;
- JSON snapshot;
- SSE event stream;
- cursor-based replay;
- health endpoint;
- optional loopback-only metrics endpoint.

Public modes:

1. strong password with Argon2id, secure HttpOnly/SameSite cookie, CSRF protection, and rate limiting behind a TLS reverse proxy; or
2. Tailscale identity in front of the loopback service.

Public mode without TLS is refused.

### 23.2 Sanitized projection

The UI exposes:

- issue/lane/run/effect states;
- role, harness, model, and opaque account labels;
- score reasons and capability band;
- quota/freshness and blockers;
- attempts, reservations, and artifact metadata;
- committed sequence and graph revision.

It excludes:

- credentials and cookies;
- raw provider payloads;
- raw prompts by default;
- secret file contents;
- host filesystem paths;
- private repository content not authorized for the viewer.

Artifact access is separately authorized and audited.

### 23.3 Event replay

Each event includes:

```text
schema_version
sequence
ordinal
event_id
event_type
occurred_at
entity_id
graph_revision
payload
```

`sequence` identifies the committed SQLite transaction. `ordinal` starts at 1 and orders multiple outbox events within that transaction. A cursor is `{schema_version, sequence, ordinal}`. The reserved ordinal sentinel `END_OF_TRANSACTION` means end-of-transaction; event ordinals are positive decimal strings so JSON clients do not lose integer precision. Eventless commits and filtered events may create sequence gaps; clients must not assume contiguous sequences.

Replay contract:

- snapshots include `snapshot_sequence`, `schema_version`, `projection_lag_sequence`, and `resume_cursor`;
- a snapshot at sequence `S` returns `resume_cursor = {schema_version, sequence: S, ordinal: END_OF_TRANSACTION}`, because its state includes every commit through `S`;
- replay from an end-of-transaction cursor starts with the first matching event whose sequence is greater than `S`; events from `S` are not replayed;
- a cursor older than retained history returns `resync_required` and a fresh snapshot;
- events are retained for at least 30 days and 10,000 events; compaction records the new replay boundary;
- duplicate `event_id` values are suppressed;
- schema mismatch forces snapshot reload;
- source observation age is displayed separately from projection lag;
- p95 publication lag from SQLite commit to UI availability must be at most 2 seconds on the local host.

The UI supports duplicate suppression, gap detection, cursor expiry, snapshot reload, and projection-lag display. Source staleness is distinct from projection lag.

## 24. Scheduling and recovery

A single `harness-manager daemon` process:

- polls GitHub every 60 seconds;
- runs due observations;
- evaluates EGM/triage needs;
- schedules eligible lanes;
- launches qualified adapters;
- reconciles unknown attempts/effects;
- publishes projections;
- serves the UI or delegates to a separate UI process.

Systemd restarts the daemon on failure. A single-instance lock prevents split ownership. Core state survives restart through SQLite. Worktrees and evidence are reconciled from manifests rather than assumed live.

Manual CLI commands use the same ledger and authorization path.

## 25. CLI surface

```text
harness-manager setup
harness-manager discover
harness-manager observe [source]
harness-manager triage <issue>
harness-manager plan <issue>
harness-manager route <lane>
harness-manager run <lane>
harness-manager tick
harness-manager daemon
harness-manager status
harness-manager ui
harness-manager doctor
harness-manager reconcile
harness-manager migrate <capability> <shadow|active|rollback>
```

Every command supports `--json` and explicit exit codes. No command bypasses ledger authorization.

## 26. `software-factory/index.json`

Initial schema:

```json
{
  "schema_version": 1,
  "generated_at": "RFC3339",
  "components": [
    {
      "id": "harness-manager",
      "name": "Harness Manager",
      "repository": "~/Dev/AI/harness-manager",
      "role": "control-plane",
      "status": "planned|active|deprecated",
      "owner": "software-factory",
      "contracts": ["contract-id@version"],
      "state_paths": ["~/.software-factory/state/current.json"],
      "commands": ["harness-manager"],
      "depends_on": [],
      "migration": {"replaces": [], "status": "not-started"}
    }
  ],
  "contracts": [
    {
      "id": "factory-state",
      "version": 1,
      "owner": "harness-manager",
      "schema": "contracts/factory-state.schema.json"
    }
  ]
}
```

The index is descriptive, not executable configuration. It points to pinned contract versions and records migration ownership.

## 27. Migration from `transistir/skills`

Migration is capability-by-capability:

1. Inventory actual consumers, launchers, timers, and artifact contracts.
2. Extract isolated primitives with tests.
3. Run the new manager in shadow mode and compare decisions.
4. Transfer one responsibility with an explicit ownership checkpoint.
5. Prevent simultaneous legacy/new dispatch for the same issue.
6. Verify consumers on the new path.
7. Retire or archive the old executable path.
8. Update skill prose to reference shared state and contracts.

Candidates for early extraction:

- strict policy/schema validation;
- quota classification;
- egress proxy;
- run artifact manifests;
- TDD evidence shape checks;
- immutable evaluation registration;
- heartbeat and rollback concepts.

Do not reuse as general orchestration:

- competing static model rosters;
- arbitrary-command dispatch wrappers;
- evaluator-development ledgers;
- privileged candidate promotion;
- post-hoc injection screening as a security boundary.

## 28. Failure policy

| Condition | Required behavior |
|---|---|
| Auth failure | Block account/route immediately |
| Quota exhausted | Block every route sharing the window |
| Rate limit | Record retry time and block affected scope |
| Insufficient credits | Block paid routes; evaluate free-route impact |
| Model not found/deprecated | Remove route |
| Timeout/5xx | Retain last observation, degrade, circuit-break after repeated failures |
| Invalid JSON | Quarantine adapter/source |
| Conflicting authoritative observations | Mark conflicted and block dependent decisions; never lower a quota high-water mark |
| Ambiguous debit inclusion | Mark the window conflicted, set headroom to zero, and block dependent dispatch until authoritative reconciliation |
| Hard-stale quota | Block every automatic dispatch |
| Bounded degraded quota | Refresh on demand; if still degraded, allow only low-risk direct lanes under section 18, including paid routes, with reduced concurrency and a recorded freshness penalty |
| Stale liveness | Degrade or block according to policy |
| Worker crash | Reconcile process, artifacts, and reservations before retry |
| Late fenced result | Reject |
| Ambiguous merge/deploy | Reconcile before retry |
| Reviewer failure | Retry once; otherwise mark review not run and block acceptance |
| Replan during execution | Supersede attempts and invalidate downstream evidence |
| Policy/registry change | Invalidate affected decisions and intents |

## 29. Mandatory invariants

1. Every dispatch and privileged effect has current authorization for its exact issue revision, repository, operation, and policy revision.
2. Every worker launch has a committed attempt, current fence and owner epoch, one-time launcher permit, and complete reservations. Only the current attempt can advance the lane.
3. Parallel attempts hold compatible claims, and accepted outputs belong to the current graph revision and integrated candidate.
4. Reservations and debits consume headroom exactly once in each applicable scope and window; each debit is provably included in or excluded from the aggregate observation, ambiguity blocks dispatch, and accepted observations never reduce a window high-water mark.
5. Every assignment passes hard gates and is reproducible from immutable, versioned inputs.
6. Worker, test, and reviewer activity stays within the assigned filesystem, process, credential, data-classification, and inspected egress boundary.
7. Acceptance and release evidence applies to the exact candidate and merge/deploy result that will land and comes from required independent and trusted actors.
8. An ambiguous external effect remains unresolved until authoritative reconciliation establishes its outcome.
9. Every visible UI state maps to a committed sequence and accurately represents freshness, lag, and uncertainty.
10. Each migrated responsibility has exactly one active writer or dispatcher, with a reversible ownership transfer.

## 30. Acceptance and test strategy

### 30.1 Unit and contract tests

- schema and migration tests;
- identity and digest tests;
- role scoring, pin precedence, and capability-band tests;
- freshness and expiry tests;
- reservation/settlement property tests, including monotonic observations, unproven inclusion, and cross-reset debit attribution/baselines;
- DAG/claim/fairness tests, including read/write and omitted-domain conflicts;
- adapter profile validation;
- event replay and projection tests;
- password/session/CSRF tests.

### 30.2 Integration tests

- GitHub admission with fixtures for edits, stale label-event reuse, fresh reauthorization, closure, transfer, label removal, lost access, model-proposed authorizing labels, and parent/subissue delegation;
- CodexBar JSON fixtures for every enabled provider shape;
- AA and models.dev identity joins with null/mismatch cases;
- junior policy digest and generation mismatch;
- SQLite crash/restart and projection rebuild;
- outbox replay and gap recovery;
- adapter invocation with fake CLIs.

### 30.3 Sandbox conformance

Every enabled adapter must prove:

- no host secret or release-credential access from either worker or verifier sandbox;
- no direct network access or raw provider socket from either sandbox;
- the data guard rejects above-ceiling, unclassified, secret-bearing, malformed, and opaque payloads before provider TLS;
- no host socket access;
- no shared writable git metadata;
- bounded descendants and resources;
- cancellation tears down the process tree;
- allowed egress works only through the proxy;
- artifacts cannot escape the run directory;
- served-model evidence is collected or the adapter is marked unattested and policy-restricted.

### 30.4 Fault injection

- crash or restart before launcher permit issuance, after permit issuance but before marker creation, after marker creation, and after worker start;
- paused launcher resuming after its owner epoch is revoked;
- crash after remote success before acknowledgement;
- delayed and out-of-order quota observations, lower counter regression, and a post-run fetch whose source time predates the run;
- usage spanning a quota reset, first-observation-after-debit, and two routes sharing one subscription window;
- late completion from a fenced attempt;
- replan during execution;
- base advancing after merge verification while the candidate SHA remains unchanged;
- changed head/base/workflow/artifact after checks;
- duplicate, missing, eventless-sequence, multi-event-transaction, and expired UI events;
- unsupported destination preconditions for merge and deploy;
- interrupted migration and rollback;
- simultaneous legacy/new dispatch attempts.

### 30.5 Shadow comparison

Before a capability becomes active, the new manager records recommendations without effects. Compare:

- selected route and capability band;
- rejection reasons;
- quota reservations;
- lane graph and concurrency;
- accepted outcomes;
- escaped defects;
- cost and latency;
- false blocks and false approvals.

Cutover requires deterministic agreement on safety invariants and documented acceptance of behavioral differences.

## 31. Delivery stages

### Stage 1 — Foundation

- workspace and contracts;
- SQLite authority and projections;
- registry/discovery/setup review;
- index and dashboard skeleton;
- CLI and systemd daemon.

Gate: restart, projection rebuild, auth, and schema tests pass.

### Stage 2 — Observations and routing

- CodexBar, AA, and junior adapters;
- freshness, reservations, role bands, pure route evaluator;
- shadow decisions.

Gate: fixture suites, quota race tests, and shadow comparison pass.

### Stage 3 — Intake and planning

- GitHub admission/reconciliation;
- structured decision-model triage;
- EGM flow;
- issue graphs and lane validation.

Gate: admission, EGM, DAG, conflict-domain, and replan tests pass.

### Stage 4 — Qualified execution

- generic adapters;
- sandbox and egress conformance;
- evidence and independent review.

Gate: every enabled adapter passes conformance; fault injection passes.

### Stage 5 — Parallel integration and effects

- parallel lanes;
- combined-candidate verification;
- merge and deploy intents;
- effect reconciliation.

Gate: exact-candidate, idempotency, and ambiguous-effect tests pass.

### Stage 6 — Migration

- extract and cut over `transistir/skills` capabilities;
- retire duplicate writers;
- reduce `transistir/skills` to truthful skills-only content.

Gate: single-owner and rollback tests pass for every migrated capability.

## 32. Sources

- Role-routing research: `~/Dev/AI/reports/Software factory model roles.md`.
- Codex architecture review: `~/Dev/AI/research_notes/Software factory model roles/codex-gpt-6.2-sol-review.md`.
- `transistir/skills`: https://github.com/transistir/skills
- CodexBar: https://github.com/steipete/CodexBar
- Elephant–Goldfish Model: https://github.com/google/elephant-goldfish-model
- Artificial Analysis methodology: https://artificialanalysis.ai/methodology
- models.dev: https://models.dev
- SWE-bench Verified: https://www.swebench.com/verified.html
- Terminal-Bench: https://www.terminal-bench.com
- OpenTelemetry logs data model: https://opentelemetry.io/docs/specs/otel/logs/data-model
