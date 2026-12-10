# Architecture Review — Adaptive Routing for an Autonomous Software Factory

**Reviewing:** `SPEC — Adaptive Routing for an Autonomous Software Factory` (2026-12-07, proposal status)
**Reviewer role:** independent senior architect (agent harnesses, inference economics, evaluation)
**Date:** 2026-12-07
**Nature of this document:** review and recommendation only. Nothing has been implemented, no repository was modified, and no benchmark was run.

> **Blindness disclosure.** The whole spec was in my context before I started, so §2 below is not a genuinely blind design. I mitigated this by writing my design from §1–§2 of the spec (goals and invariants) and from the prior-art evidence, and only then comparing it with §3–§13. Where my design converges with the proposal, treat that convergence as weaker evidence than it would be in a blind exercise.

---

## 1. Executive verdict

**Verdict: Replace the routing decomposition; keep most of the invariants.**

The spec's goals (§1) and invariants (§2) are excellent and should be kept almost verbatim. The proposed *mechanism* (four stage policies, a nine-dimension intake feature vector, an expected-total-cost optimizer over a large configuration space, five review profiles) is more machinery than the available evidence can calibrate, and it puts its intelligence in the wrong place: *predicting* difficulty and risk before work exists, instead of *measuring* them from the work.

The three most consequential reasons:

1. **The decision that protects quality is assurance, and it should be computed from facts, mostly *after* the diff exists, not predicted at intake.** Risk is a property of what the candidate actually touches (paths, contracts, data, permissions) and of how strong the acceptance oracle is. Both can be computed deterministically and recomputed on every candidate. A semantic intake estimate is at best an early floor. Recent work argues that routers that read only the task description face an irreducible error floor in agentic coding, because similar-looking issues can hide a one-line typo or a multi-module refactor; the proposed remedy is to let a cheap agent explore briefly and route on the partial trajectory ([SWE-Router, arXiv 2607.00053](https://arxiv.org/abs/2607.00053), abstract only verified). So the design should prefer "probe, observe, then commit" over "classify, then route".

2. **The expected-cost optimizer cannot be fed honestly in v0.** `E[cost]` needs per-(configuration × task class) success and false-acceptance probabilities. With 30–50 tasks you cannot estimate those per class; the optimizer would run on hand-set guesses dressed as math, which is worse than an explicit hand-written ordered list because it hides the guesses. Use **ordered escalation ladders per task class**, with a closed-form break-even check (§6.2) to decide whether a ladder is worth having at all. Upgrade to estimated costs only when the ledger has enough outcomes.

3. **Harness and feedback loop matter more than model choice, and review is a weak gate.** Holding the model fixed and changing only the harness moves SWE-bench-style scores by roughly 10 to 24 points in several independent reports ([Stop Comparing LLM Agents Without Disclosing the Harness, arXiv 2605.23950](https://arxiv.org/abs/2605.23950); [Claw-SWE-Bench, arXiv 2606.12344](https://arxiv.org/pdf/2606.12344)). Meanwhile, frontier models reviewing diffs detected only a minority of human-flagged issues in one benchmark ([SWE-PRBench, arXiv 2603.26130](https://arxiv.org/abs/2603.26130)), and tests themselves pass a meaningful share of incorrect patches ([Wang et al., arXiv 2503.15223](https://arxiv.org/abs/2503.15223); [UTBoost, arXiv 2506.09289](https://arxiv.org/pdf/2506.09289)). The leverage is in **oracle strength and a fixed, good harness**, not in a fine-grained model router or a five-level reviewer ladder.

**What I would build instead (one sentence):** one deterministic policy function over one durable work state machine, driven by (a) a repository-owned **assurance contract** recomputed on every candidate, (b) a small library of versioned **playbooks** (method recipes), and (c) per-role **escalation ladders** of pre-qualified harness+model configurations, escalated on typed, observed failure signals, with learning done offline as human-reviewed policy pull requests.

And the honest first step: **start with the simplest baseline (fixed strong configuration + assurance gates + human merge), measure, and only add the ladder where a paired experiment shows it pays.** It is entirely possible the experiment in §8.5 shows routing is not worth it for this workload; the architecture should make that cheap to discover.

---

## 2. My independent architecture

### 2.1 Design principles derived from §1–§2 of the spec

- **P1 — Separate "what must be true to accept" from "how we try".** Assurance is policy and facts; execution is an economic choice. Only the second may be optimized.
- **P2 — Measure, don't predict, when measurement is cheap.** A 2-minute read-only probe or a cheap first attempt whose result is checked by a strong oracle is better evidence than any classifier.
- **P3 — Cheap-first only where the oracle is strong.** A cheap attempt is only economical if you can *tell* whether it worked. Where the oracle is weak, a cheap pass followed by a weak check gives false acceptance, not savings.
- **P4 — Route at attempt boundaries, not per call.** Model switches mid-session destroy prompt-cache reuse (one production study reports cache reuse falling from ~90% within a turn to ~8% after a model switch, as summarized in [this analysis](https://towardsdatascience.com/the-hidden-cost-of-llm-routing-why-switching-models-costs-more/); I did not verify the underlying paper). Attempts are also the natural unit for verification, logging and evaluation.
- **P5 — Monotone safety.** Every assurance computation is a `max()` over sources; nothing a model says can lower it.
- **P6 — Policy is code in the repo.** Policy changes are diffs, reviewed by a human, versioned, revertible. Learning produces proposals, never live changes.
- **P7 — One maintainer.** Every component must be explainable in a paragraph. No component whose value has not been measured.

### 2.2 Components

| Component | Responsibility | Nature |
|---|---|---|
| **Ledger** | Append-only events: work items, spec revisions, attempts, candidates, check results, findings, approvals, costs. Single source of truth. | SQLite, one file per factory |
| **Assurance function** | `assurance(spec, candidate_diff?, repo_policy) → AssuranceContract` — required checks, required review kinds, required human approvals, oracle-strength assessment, risk tier. Deterministic; recomputed on every spec revision and every candidate. | Pure function + repo-owned policy file |
| **Policy function** | `next_action(work_state, assurance, ledger_view, registry, quota) → Action`. The *only* decision-maker. Encodes phase transitions, playbook choice, ladder position, escalation, handoff, stop. | Pure function, versioned |
| **Playbooks** | Versioned method recipes (e.g. `bugfix-tdd`, `codemod`, `feature-slice`, `refactor-characterize`, `migration`, `investigate`). Each declares steps, which steps are deterministic, required evidence, and its default ladder. Reuses existing skills as step instructions. | YAML/Markdown + pinned skill refs |
| **Registry** | Qualified configurations per role (`worker`, `investigator`, `reviewer`, `spec-partner`), with maturity state and evidence refs. Small and hand-curated. | Versioned file |
| **Adapters** | Run a harness/tool with a config inside a sandbox; return artifacts + usage. No decisions. | Thin wrappers |
| **Trusted verifier** | Runs required checks on the exact candidate in its own sandbox; produces signed results bound to candidate hash. Workers cannot touch it. | Separate process/container |
| **Spec front door** | Interactive, human-facing workflow that produces an approved `WorkSpec`. Separate from the autonomous loop because it runs on human time. | Conversational agent + skills |
| **Evaluation scripts** | Offline: replay, paired trials, per-class outcome statistics, reports that propose policy diffs. | Scripts over the ledger |

There are no "routers" as such. There is **one policy function** with a few well-named helper functions (`choose_playbook`, `entry_rung`, `classify_failure`, `escalate`). The "four routers" of the proposal become sections of one file.

### 2.3 Flow

```mermaid
flowchart TD
    IN[Issue / request] --> FD{Spec ready & approved?}
    FD -- no --> SPEC[Spec front door<br/>human + agent] --> FD
    FD -- yes --> A0[Assurance v0 from spec + repo policy]
    A0 --> PB[Choose playbook]
    PB --> PR{Oracle strong<br/>& tier allows?}
    PR -- yes --> CHEAP[Attempt at entry rung]
    PR -- no --> STRONG[Attempt at strong rung]
    CHEAP --> C[Candidate]
    STRONG --> C
    C --> A1[Recompute assurance from actual diff<br/>max with A0]
    A1 --> V[Trusted verifier: required checks]
    V -- fail --> F[Classify failure]
    F -->|capability| ESC[Next rung / replan] --> C
    F -->|infra/quota| WAIT[Equivalent route or queue]
    F -->|spec conflict| SPEC
    F -->|budget exhausted| HO[Handoff with dossier]
    V -- pass --> RV[Required reviews per contract]
    RV -- validated finding --> REP[Repair at same or next rung] --> C
    RV -- product question --> SPEC
    RV -- clean --> H{Human approval required?}
    H -- yes --> HUM[Human] --> MERGE
    H -- no --> MERGE[Merge per repo policy]
    MERGE --> L[(Ledger)]
    L --> EV[Offline eval -> policy PR]
```

### 2.4 Core pseudocode

```python
def next_action(w: WorkState, reg: Registry, quota: QuotaView, pol: RepoPolicy) -> Action:
    if not w.spec or not w.spec.approved_for(w.spec.hash):
        return SpecFrontDoor(w)                       # human-time workflow

    A = assurance(w.spec, w.candidate_diff, pol)      # deterministic, monotone (max over sources)
    if A.requires_human_spec_decision:
        return RequestHuman(kind="product", dossier=w.open_questions)
    if A.oracle == "none" and not A.human_assurance_path:
        return Block("no acceptance oracle")          # spec §5.3, made mechanical

    pb = w.playbook or choose_playbook(w.spec, pol)   # rules first; ask a cheap model only if rules abstain
    if w.candidate is None:
        rung = entry_rung(pb, A)                      # cheap only if A.oracle == strong and A.tier <= pb.cheap_ok_tier
        return Attempt(pb, reg.config(pb.ladder[rung], quota), budget=pb.budget[rung])

    if not w.checks_for(w.candidate.hash).complete(A.required_checks):
        return Verify(w.candidate, A.required_checks)

    if w.checks_failed:
        f = classify_failure(w.last_attempt)          # infra | quota | capability | method | context | spec_conflict | scope_drift
        return recover(f, w, pb, A, reg, quota)       # bounded; see table in §5.3

    missing = A.required_reviews - w.reviews_for(w.candidate.hash)
    if missing:
        return Review(next(iter(missing)), reviewer=reg.reviewer_for(missing, independent_of=w.attempt_configs))

    if w.open_blocking_findings:
        return Repair(w.open_blocking_findings)       # never "ask another reviewer until one approves"

    if A.requires_human_merge:
        return RequestHuman(kind="merge", dossier=w.evidence_bundle)
    return Merge(w.candidate)
```

```python
def assurance(spec, diff, pol) -> AssuranceContract:
    tier = max(pol.tier_for_labels(spec.labels),
               pol.tier_for_paths(spec.expected_scope),
               pol.tier_for_paths(diff.paths) if diff else LOW,
               pol.tier_for_diff_features(diff) if diff else LOW,  # new deps, migrations, permission code, CI config, lockfiles
               spec.declared_risk_floor)
    checks  = pol.required_checks(tier, diff.surfaces if diff else spec.expected_scope)
    reviews = pol.required_reviews(tier, surfaces)                 # {"general"} ∪ {"security-checklist", "data-checklist", ...}
    oracle  = oracle_strength(spec.acceptance_criteria, pol)       # strong | partial | none (deterministic heuristics)
    return AssuranceContract(tier, checks, reviews, oracle,
                             requires_human_merge = pol.human_merge(tier),
                             requires_human_spec_decision = bool(spec.unresolved_decisions))
```

### 2.5 State and interfaces

- **WorkSpec** — keep the spec's §5.5 schema; add `oracle` (how each AC is checked, and whether the check pre-exists or must be created) and `playbook_hint`.
- **AssuranceContract** — tier, required checks, required review kinds, human approvals, oracle strength, *the inputs that produced each requirement* (for auditability).
- **Attempt** — playbook, rung, config id, budget, start/end, usage (cash and quota units separately), candidate hash, failure class.
- **Evidence** — check results and review findings, each bound to `(candidate_hash, spec_hash, policy_version)`. Any hash change invalidates dependent evidence — the spec's §2.6 invariant, enforced by a foreign key.
- **Action** — the spec's `StageDecision`/`RouteDecision` merged into one record: `{action, reason_codes, inputs_digest, policy_version}`.

### 2.6 Why this granularity

- **One policy, not four:** the four stage policies share the same inputs (spec, assurance, ledger, registry), the same outputs (an action), and the same invariants. Splitting them creates three internal contracts and three places where a gate could be dropped in a handoff, with no demonstrated benefit. One function with sections is easier to test exhaustively (conformance fixtures enumerate states) and to read.
- **Spec front door separated:** not for routing reasons but because it runs on human time, with interruptions, and its output is a document a human approves. It is a different kind of process.
- **Assurance separated from policy:** because it is the one thing that must be monotone, deterministic, auditable, and owned by the repository. Keeping it a small pure function makes it reviewable by maintainers who do not care about routing.
- **No separate selector:** in v0 "select a config" is `ladder[rung]` filtered by health/quota with an equivalent fallback. That is a 30-line function, not a subsystem. It earns a richer selector only after the ledger has enough outcomes to estimate costs.

---

## 3. Alternatives compared

Five plausible designs. I avoid numeric scores because none of these have been measured on this workload.

| | **A. Proposal**: 4 stage policies + expected-cost selector | **B. Recommended**: single policy + assurance contract + playbooks + ladders | **C. Fixed strong + gates** (spec B0 as product) | **D. Learned per-step router** (TwinRouterBench / RouteLLM style) | **E. Senior agent as orchestrator** (one frontier agent picks skills, models and reviewers) |
|---|---|---|---|---|---|
| **Quality** | Good if calibrated; risk of gates dropped across stage handoffs | Same gates as C; cheap rungs only where oracle is strong | Highest per attempt; still limited by oracle and reviewer recall | Reported near-parity on SWE-bench subsets; unknown on owner's repos; per-step switching fights caching | Unpredictable; LLMs are not reliable routers (see below) |
| **Total cost** | Potentially lowest *if* estimates were good; overhead of classifier + optimizer | Lower than C wherever cheap rungs succeed often enough (§6.2); near-zero routing overhead | Highest cash/quota per task; zero routing overhead | Low per-token; training data + infra cost; cache losses | High; the orchestrator itself is a frontier call per decision |
| **Complexity** | High: 4 policies, 9 features, optimizer, 5 review profiles | Low–moderate: 1 policy, 1 assurance fn, ~6 playbooks, ladders of 2–3 rungs | Lowest | High (training, drift, gateway) | Low code, high behavioral complexity |
| **Auditability** | Good in principle; optimizer scores hard to explain | Very good: every decision is a rule + reason code | Very good | Poor (embedding/kNN decisions) | Poor |
| **Extensibility** | High | High: new playbook, new rung, new check = data change | Low (only by swapping the config) | Medium | High but uncontrolled |
| **Failure recovery** | Designed in | Designed in: typed failure → bounded recovery table | Retry/handoff only | Not addressed by router | Agent-dependent; risk of loops |

Notes:
- **C is the correct v0 baseline and possibly the correct v0 product.** If subscription capacity makes the strong configuration nearly free in cash and quota is not binding, C may beat everything on total cost per *accepted* change once rework is counted. B is designed so that C is literally B with one-rung ladders.
- **D**: TwinRouterBench's author-reported live result (75/100 resolved for $25.66 versus 74/100 for $54.73 for an all-Opus reference) is real evidence that per-step routing *can* save money, but the 100 instances are the first 100 lexicographic IDs after filtering (Astropy/Django only), not a random sample, and scoring uses a fixed failure penalty ([README](https://github.com/CommonstackAI/TwinRouterBench), [paper](https://arxiv.org/html/2605.18859)). It routes per call, which conflicts with subscription harnesses that do not allow per-call model switching. Defer.
- **E**: a 2026 coding-router benchmark found that the LLMs tested as routers all stayed below a simple per-dimension best-model baseline, and the strongest coder in the pool ranked last as a router ([Agent-as-a-Router, arXiv 2606.22902](https://arxiv.org/pdf/2606.22902)). Being a good engineer does not make a model a good allocator; keep allocation in deterministic policy.
- **Phase routing** (a variant between B and D: route by what the agent is doing — explore, implement, verify — read from the tool-call history at no inference cost) is interesting. LiteLLM reported a 46% saving at equal resolution, but on 9 solved tasks and explicitly calls it experimental ([LiteLLM blog](https://docs.litellm.ai/blog/subtask-type-routing)). In B it can be approximated cheaply and cache-safely by giving the *investigate* playbook step to a cheap read-only subagent and the *implement* step to the main worker — a fresh subagent doesn't disturb the parent's cache.

---

## 4. Findings

Severity: **P0** unsafe or fundamental blocker; **P1** material design problem; **P2** improvement. "Observed" = present in the spec text; "Risk" = potential problem not yet manifest.

### P0

**P0-1 (Observed gap). Risk floor is not mechanically recomputed from the actual candidate diff.** §4.1 derives risk from intake features plus "observed facts"; §6.2 says scope drift should "stop and reclassify", which depends on someone noticing it. A task classified as a typo whose candidate touches an auth middleware, a CI workflow, a lockfile or a migration must have its assurance raised *by the control plane from the diff*, before verification and review are chosen. *Consequence:* the "one-line auth change" stress case passes with R1 if intake missed it. *Correction:* `assurance()` takes the candidate diff as input, is recomputed on every candidate hash, and is `max()`-combined with earlier floors (§2.4). Add conformance fixtures where the diff, not the issue, carries the risk.

**P0-2 (Risk). Worker credentials and egress are not specified as a mechanism.** Prompt injection in issues, repository content and tool output is listed as a stress case (§12) but the spec never states that workers cannot push, merge, read secrets or reach arbitrary network. With any autonomy, this is the dominant safety risk, not routing. *Correction:* workers get a sandbox with no push rights, no long-lived tokens, egress allowlisted to package registries and the model endpoint; the control plane alone writes branches and PRs; the verifier runs candidate code in a separate sandbox with no secrets. Make this a v0 acceptance criterion, not a later concern.

*I found no P0 that the spec ignores outright; both items are acknowledged in prose but lack an enforcing mechanism.*

### P1

**P1-1 (Observed). Four stage policies + a selector is over-decomposed.** §3. The policies share inputs, outputs and invariants; splitting them adds contracts and handoff points without measured benefit. *Correction:* one policy function with sections; separate only the spec front door (human-time) and the assurance function (must be independently auditable).

**P1-2 (Observed). The expected-cost optimizer (§8.2) requires estimates that do not exist.** With ~30–50 tasks spread across task classes and configs, per-class success probabilities will have confidence intervals wider than the differences you want to exploit. *Correction:* ordered ladders per playbook; a published break-even rule (§6.2) to decide whether a cheap rung belongs on a ladder; move to estimated `E[cost]` per class only once a class has, say, ≥30 completed attempts on each rung being compared.

**P1-3 (Observed). Up-front nine-dimension intake classification (§4.1) is mostly unobservable and partly unnecessary.** Ambiguity, difficulty, novelty and uncertainty cannot be reliably read from issue text, and the labels you would need to evaluate such a classifier are themselves contested (§10.1 admits routing labels are rarely unique). *Correction:* intake computes only what changes the next action: (a) protected surfaces from labels/paths (deterministic), (b) whether an unresolved product decision exists, (c) oracle strength, (d) playbook. Difficulty is *observed* via the first attempt or a bounded read-only probe.

**P1-4 (Observed). Review profiles R0–R4 are finer than the evidence about reviewer quality.** §7.1. AI review recall is low and noisy: one 2026 benchmark found 8 frontier models catching roughly 15–31% of human-flagged issues in a diff-only setting ([SWE-PRBench](https://arxiv.org/abs/2603.26130)); another reports a precision/recall trade-off where agents either miss critical issues or flood with low-value comments ([CR-Bench](https://arxiv.org/html/2603.11078v1)); in industry, taxonomy-guided review and filtering raised precision substantially, suggesting checklists beat bigger models ([BitsAI-CR](https://arxiv.org/pdf/2501.15134)). *Correction:* collapse to (1) deterministic checks, (2) one independent general review with full repo access, (3) category **checklist** reviews (security, data, concurrency, migration) triggered by the assurance contract, (4) human. Drop R4 "adjudication" by another model: disputes go to repair-with-evidence or to a human. Measure each review kind's marginal yield before adding more.

**P1-5 (Observed). Tests are treated as a strong oracle without measuring their strength.** Tests generated alongside a fix can encode the agent's misunderstanding; even curated benchmark tests let incorrect patches through (Wang et al. found ~7.8% of "passing" SWE-bench Verified patches failed the full developer suite and ~29.6% behaved differently from the gold patch; UTBoost found 15.7% erroneous passing patches on sampled Verified instances). §6.3's negative controls are right but optional. *Correction:* `oracle_strength` is a first-class assurance input; acceptance tests that the worker writes count as *partial* unless (a) they fail on the base commit (negative control, mandatory for bug fixes), and (b) they were written or reviewed independently of the implementing attempt (e.g., a test-first step by a different session, or human-authored ACs). Consider mutation testing on changed lines for high tiers.

**P1-6 (Observed). The configuration space (§8.1) is too large and treats harness as one dimension among eight.** Harness effects are as large as or larger than model effects. *Correction:* fix **one harness per role per access type** (e.g., one open harness for API/local models; the native harness for each subscription), qualify `(harness, model)` pairs only, and hold prompts/tools constant within a ladder. In a fixed-model, seven-harness comparison, Hermes Agent scored highest across all three models tested ([Claw-SWE-Bench](https://arxiv.org/pdf/2606.12344)); another study found the minimal mini-SWE-agent matched or beat vendor harnesses on its tasks ([SWE-Serve](https://arxiv.org/pdf/2609.26777)). Results disagree across benchmarks, so **qualify on your own corpus**, but start with few harnesses.

**P1-7 (Observed). EGM depth selection lacks evidence.** The EGM repository (Apache-2.0) describes an Elephant drafter, fresh-context Goldfish reviewers and a "Lite" fast track, but reports no efficacy evaluation and does not describe risk-based scaling between Lite and full ([repo](https://github.com/google/elephant-goldfish-model)). The spec's EGM Lite/full routing rules are therefore hypotheses. *Correction:* treat EGM as a playbook *step* invoked by assurance tier (full critique required for tier ≥ high design changes), not a routed variable; measure downstream rework before adding more depth levels.

**P1-8 (Observed). Unresolved conflict "highest band first" vs "cheapest qualified".** §14.1. Both are wrong as universal rules. *Correction:* **entry rung = the cheapest rung qualified for the assurance tier whose expected accepted cost beats the strong rung under the break-even rule; otherwise the strong rung.** For weak oracles or high tiers this is "strong first"; for strong oracles and routine tiers it is "cheap first".

**P1-9 (Risk). A cheap semantic classifier (Clef etc.) is added before it is shown to change any decision.** §4.2, §11.1 step 5 hedge this well. *Correction:* no classifier in v0. Add one only if replay of the ledger shows rules abstain on a meaningful share of tasks *and* the classifier's label would have changed the action.

**P1-10 (Observed). Evaluation sample targets cannot support the non-inferiority claims.** §10.4 notes this honestly. With 30–50 tasks, a paired comparison detects only large differences. *Correction:* state explicitly that v0 evaluation is a **regression tripwire and a cost estimate**, not a non-inferiority proof; keep human merge until the cohort is large enough for the tier being automated (§8).

### P2

- **P2-1.** Separate cash, quota units, and human minutes in every report (the spec already says this); in ranking, use hard quota reservations for mandatory review capacity rather than scarcity weights.
- **P2-2.** Budget caps per rung matter more than retry counts: a 2026 benchmark found the median failed run wrote 1.6–2.0× the completion tokens of the median solved run for the same model–scaffold pair ([SWE-Bench Pro V2](https://arxiv.org/pdf/2610.24206)) — failure is expensive because agents keep going. Cap tokens/time per rung and escalate early.
- **P2-3.** Escalation to a stronger reasoner should prefer a **fresh subagent for diagnosis** that returns a plan to the existing worker, keeping the worker's cache warm, over replacing the worker mid-session.
- **P2-4.** The WorkSpec should carry `oracle` per AC and which checks pre-exist; the AC list is otherwise unverifiable by the assurance function.
- **P2-5.** "Model-family diversity" for review: keep as an experiment, but default the independent reviewer to a *different session with a different prompt and full repo access*; family diversity is a cheap add-on once measured.
- **P2-6.** Data retention: store diffs, hashes, reason codes and usage; store full transcripts only for sampled audits and failures, with expiry.
- **P2-7.** Portuguese and English tasks: stratify the corpus, but do not create language-specific routes until data shows a difference.

---

## 5. Specification, development and review policies

### 5.1 Specification (front door)

| Situation | Do | Do **not** |
|---|---|---|
| Issue has objective ACs, known pattern, low tier | **Direct WorkSpec** (agent drafts, human or policy approves) | Interview, research or EGM |
| Material user preference or behavior unspecified | **Grill Me**, limited to questions the repo/docs cannot answer; persist answers as resolved decisions | Ask what the repo can answer; re-ask resolved questions |
| Domain vocabulary or existing behavior unclear | **Repository-aware grilling** (Grill With Docs / read-only investigation first, then ask) | Run it for local mechanical changes |
| Unfamiliar library, or a real prior-art choice affects the design | **Targeted research**, time-boxed, output = facts that change a decision | Open-ended research after the decision is made |
| Moderate design uncertainty, reversible, oracle strong | **EGM Lite** or one fresh-context design review | Full EGM |
| Tier high (auth, data boundaries, migrations, public API), irreversible, or weak oracle | **Full EGM** directly + human decision on trade-offs | Cheap-first ladder toward EGM |
| Unresolved product trade-off | **Human decision**; persist waiting state | Let a model infer preferences |
| No acceptance oracle can be defined | **Block** or authorized human-assurance path | Mark ready |

Default: in v0 the human picks the spec depth with an agent suggestion; record the choice and downstream rework so the rule can later be automated.

### 5.2 Development (playbooks)

| Playbook | When | Ladder (illustrative, to be qualified) | Mandatory evidence |
|---|---|---|---|
| `deterministic` | Rename, codemod, formatter, dependency bump with lockfile tool | No model; script only | Transformation validated; full suite |
| `direct` | Bounded change, strong oracle | cheap worker → strong worker | ACs pass; full suite |
| `bugfix-tdd` | Reproducible bug | cheap worker → strong worker | New test fails on base, passes on candidate |
| `investigate` | Unknown/intermittent bug, unclear scope | read-only probe (cheap) → strong diagnosis subagent | Reproduction or diagnostic evidence before any fix |
| `feature-slice` | Feature | strong plan → cheap/strong workers per slice | Each slice independently verified |
| `refactor-characterize` | Refactor | characterization tests first, then edits | Behavior preserved |
| `migration` | Data/schema migration | strong worker only; specialist checklist | Migration oracle + rollback rehearsal |
| `decompose` | Too large for one verifiable change | strong planner | Child work items with own specs |

**Direct execution** is right whenever the oracle is strong and the cheap rung's break-even (§6.2) is not met — including on a cheap model, if that model is the only one qualified for the task. **Decomposition** is triggered by size/scope from the diff or plan, not by a classifier. **Deterministic tools** take precedence whenever a transformation can be expressed as one. **Stronger models** are triggered only by typed failure evidence:

| Failure class (from ledger signals) | Response | Not |
|---|---|---|
| Infra / provider error / quota | Equivalent qualified config, or queue | A stronger model |
| Missing context (wrong files touched, "not found") | Investigate step / retrieval | A stronger model |
| Method mismatch (no repro for a bug, no tests for a refactor) | Switch playbook | Retry |
| Capability (same failing check twice with substantive changes, budget hit with no progress) | Next rung, or strong diagnosis subagent | Third identical retry |
| Scope drift / new protected surface | Recompute assurance; reauthorize if needed | Continue |
| Spec conflict | Back to front door | Guess |
| Ladder exhausted | Handoff with dossier | Silent downgrade |

### 5.3 Review

- **Always** for code changes: deterministic checks per contract + one independent general review (fresh session, read-only, full repo access, pinned spec + diff + check results; no implementer narrative).
- **Add** category checklist reviews when the assurance contract names the surface (security, data integrity, concurrency, migration, performance).
- **Human review** for tiers the repo policy marks, and for *all* merges in v0.
- **Do not** add reviewers to resolve disagreement; resolve with executable evidence (a failing test proving the finding) or a human.
- **Trivial deterministic changes** (formatter, codemod with full-suite pass): a narrow exception to independent review is reasonable *only* by explicit repo policy per playbook, and only after the review eval shows the general reviewer's marginal yield on that class is ~zero. Default: keep the review; it is cheap.

---

## 6. Economics

### 6.1 Is a router worth its cost?

In B, routing is rules over already-available facts: effectively zero inference cost. The only paid "routing" is the cheap first attempt or probe, which is also useful work. A separate classifier call is justified only if it changes actions often enough to repay itself; in agent loops, prompt-difficulty classifiers tend to label everything "hard" (as LiteLLM observed) and add cost every turn.

### 6.2 Break-even rule for a cheap rung

For a playbook with cheap attempt cost `c_c`, strong attempt cost `c_s`, verification cost `c_v`, handoff cost `h` (re-reading context, lost cache), and cheap-rung acceptance probability `p` (given the same oracle):

```
E[ladder] = c_c + c_v + (1 − p)(c_s + c_v + h)
E[direct] = c_s + c_v
Ladder is cheaper  ⇔  p > (c_c + c_v + h) / (c_s + c_v + h)
```

Example: `c_s = 2.00, c_c = 0.20, c_v = 0.30, h = 0.20` → the cheap rung must succeed **more than 28%** of the time. Add false acceptance: if the cheap rung's escaped-defect rate exceeds the strong rung's by `Δq` and an escaped defect costs `D`, add `p·Δq·D` to the ladder side. This term is why cheap-first must be restricted to strong oracles: with a weak oracle `Δq` is unknown and potentially large.

Cash is not the only currency: a subscription-backed strong route may cost ~0 cash but scarce quota. Compute the inequality per currency; if the strong route's quota is not binding, `c_s` in cash is near zero and the ladder rarely wins. That is a legitimate outcome.

### 6.3 Static assignment is often enough

Per-role static assignment (strong worker, independent reviewer from a different session) plus deterministic assurance is likely within a small margin of any adaptive policy at this scale. Adaptive escalation earns its keep only in the cells of the playbook × tier matrix where cheap rungs clear the break-even line — measure those cells, route only there.

---

## 7. Evaluation critique and plan

### 7.1 What the spec gets right

Policies vs configurations vs end-to-end separated; total cost per accepted change including failures; acceptance rate reported alongside cost; baselines B0–B6; replay ≠ counterfactual; shadow/canary; no automatic promotion. Keep all of this.

### 7.2 What to change

- **Ground truth = later outcomes, not labels.** For your own repositories: merged and not reverted within N weeks, no linked bug, human review verdict. For historical replays at pre-change commits: the actual upstream fix and tests, plus **held-out tests** the agent never sees (augment with differential or mutation tests on a sample, as UTBoost/Wang et al. did, to catch plausible-but-wrong patches).
- **Paired design.** Same task, both arms, same harness, randomized order, ≥2 seeds where cheap. Report per-task paired differences; that is the only way 40 tasks say anything.
- **Treat v0 numbers as a tripwire.** Predeclare: "Adaptive arm is rejected if it loses ≥2 more accepted tasks than baseline on the 40-task cohort, or if any hard-gate fixture fails." With ~40 tasks you can detect large regressions; you cannot prove non-inferiority at a few points. Say so in every report.
- **Reviewer eval** on a mixed set: real historical defects from your repos (reverted commits, bug-fix PRs → reconstruct the buggy candidate), seeded defects in the categories that matter (auth, races, data integrity), and clean PRs for false-positive rate. Report recall per category and *marginal* yield per added reviewer.
- **Spec eval**: compare direct vs grilled vs EGM by downstream rework and human minutes on a small set, with a scripted user simulator only for smoke tests.
- **Promotion**: a policy change is a PR containing the diff, the replay report (L1), and for anything that changes which config runs, a paired L3 report on the affected cells. Rollback = revert the PR; ledger records `policy_version` on every action.

### 7.3 Cheap first experiment that could falsify my architecture

**Question:** does a cheap rung clear the break-even line on *this* workload often enough to justify ladders at all?

1. Pick 40 historical tasks from the owner's repos (pre-change commits; strong existing tests; mix of bugs/small features; English and Portuguese).
2. Arm C: strong qualified config, one attempt, verifier + independent review.
3. Arm B: cheap config (same harness) with a hard budget cap, then strong config on failure.
4. Score both with held-out upstream tests + human spot-check of every "accepted" candidate where the arms disagree.
5. Compute `p` per playbook, cash and quota per accepted change, and escaped-defect counts.

**Falsifies B (in favor of C)** if `p` is below the break-even line for most playbooks, or if B accepts any candidate that C rejects and human inspection finds wrong. Cost: ~80–120 agent attempts — likely tens of dollars on APIs plus some subscription quota, and a few hours of human spot-checking.

A second cheap experiment falsifies the proposal's intake design: have a cheap model and a human each label 40 issues for difficulty/risk, then compare with observed outcome (rungs needed, files touched). If labels predict outcomes no better than "playbook + path rules", the intake classifier is deleted.

---

## 8. Minimal implementation plan

Language: SQLite for the ledger is right. Rust is fine if it is the owner's fastest language; otherwise Python/TypeScript is equally appropriate for a pure policy function and thin adapters — the control plane is not performance-sensitive. If an existing skills/Hermes-based factory already runs, put the policy module there rather than starting a new service.

| # | Deliverable | Acceptance criteria |
|---|---|---|
| **M0** | Contracts (WorkSpec+oracle, AssuranceContract, Attempt, Evidence, Action), ledger schema, repo policy file format, `assurance()` | Conformance fixtures: identical inputs → identical outputs; diff-borne risk raises tier; hash change invalidates evidence; no path lowers a tier |
| **M1** | Sandbox + trusted verifier + control-plane-only push | Worker cannot push, read secrets, reach non-allowlisted hosts (tested); verifier results bound to candidate hash |
| **M2** | Baseline loop (= design C): one playbook (`direct`/`bugfix-tdd`), one strong config, independent review, human merge, typed failure + handoff | 40-task historical corpus runs end-to-end; cost per accepted change reported in cash/quota/human minutes |
| **M3** | Ladders for 1–2 playbooks with budget caps; break-even report | Paired experiment (§7.3) done; ladder kept only where it clears break-even with no extra escaped defects |
| **M4** | Spec front door: direct WorkSpec, Grill Me, repo-aware grilling, EGM step pinned to a version | Spec choice and downstream rework logged; block on missing oracle tested |
| **M5** | Checklist reviews by surface; reviewer eval set | Recall/false-positive rate per review kind reported; each kind justified by marginal yield |
| **M6** | Policy-as-PR promotion, replay harness, sampled production audit | Every action carries policy version; revert restores prior behavior |

**Reuse candidates:** EGM skills and Matt Pocock's skills as pinned playbook step instructions; mini-SWE-agent (and/or Pi, Hermes) as the open-model worker harness; native subscription harnesses where terms allow; SWE-bench's Docker harness patterns for reproducible verification; Inspect AI or plain scripts for eval runs (start with scripts); Symphony's `SPEC.md` as a reference for separating scheduling from agent runs (it is an "engineering preview", so read, don't depend). **Reuse that would harm:** any gateway that forces per-call model switching; routers trained on chat preference data (RouteLLM-style) for agentic decisions; hardcoded model defaults from earlier adapters.

**Explicit non-goals for v0:** learned routing, embeddings, contextual bandits, per-call routing, a semantic intake classifier, R4 model adjudication, automatic merge, multi-repo concurrency, automatic policy promotion, scarcity-weighted optimization.

---

## 9. Open decisions for the owner (with recommended defaults)

1. **Automatic merge at any tier in 2027-Q1?** *Default: no; human merge for all tiers until a tier has a reviewed cohort with zero escaped defects at a size you predeclare.*
2. **Which currency is binding — cash, subscription quota, or your time?** *Default: your time first, quota second, cash third; report all three; reserve quota for mandatory reviews.*
3. **Standard worker harness for open/API models.** *Default: one harness, chosen by a small paired run of two candidates (e.g., mini-SWE-agent vs Hermes/Pi) on the M2 corpus.*
4. **Who owns the assurance policy file?** *Default: each repository, in-tree, changes require maintainer review.*
5. **Is the spec front door part of the factory or a separate tool?** *Default: separate workflow sharing the ledger; its only contract with the factory is an approved WorkSpec hash.*
6. **Allow deterministic-only acceptance for any playbook?** *Default: no in v0; revisit for `deterministic` playbook after reviewer marginal-yield data.*

---

## 10. Sources and limitations

**Verified in this review (fetched pages or search abstracts, 2026-12-07):**
- Elephant–Goldfish Model repo — roles, skills incl. Lite, Apache-2.0, no efficacy data, no explicit risk scaling: https://github.com/google/elephant-goldfish-model
- TwinRouterBench README and paper — per-step routing, live 100-instance set (first 100 lexicographic IDs, Astropy/Django), 75/100 @ $25.66 vs 74/100 @ $54.73, fixed failure penalty: https://github.com/CommonstackAI/TwinRouterBench, https://arxiv.org/html/2605.18859 *(author-reported, preprint)*
- SWE-Router — description-only routing error floor; trajectory-conditioned routing: https://arxiv.org/abs/2607.00053 *(preprint; abstract only, no numbers seen)*
- Agent-as-a-Router — LLM routers below a per-dimension best baseline; strongest coder ranked last as router: https://arxiv.org/pdf/2606.22902 *(preprint)*
- LiteLLM phase routing — 46% saving on 9 tasks, stated as experimental/small: https://docs.litellm.ai/blog/subtask-type-routing *(vendor blog)*
- LangChain harness router — 64% median cost cut claimed: https://www.langchain.com/blog/how-to-build-a-model-router-in-the-harness *(vendor claim, protocol not inspected)*
- Cache loss on model switching (secondary summary of a Copilot traffic study): https://towardsdatascience.com/the-hidden-cost-of-llm-routing-why-switching-models-costs-more/ *(blog; underlying paper not verified)*
- Harness effects: https://arxiv.org/abs/2605.23950, https://arxiv.org/pdf/2606.12344, https://arxiv.org/pdf/2609.26777, https://arxiv.org/pdf/2610.24206 *(preprints; they disagree on which harness wins, which supports qualifying locally)*
- Plausible-but-incorrect patches: https://arxiv.org/abs/2503.15223 (peer-reviewed, ICSE-track DOI listed), https://arxiv.org/pdf/2506.09289
- AI code review quality: https://arxiv.org/abs/2603.26130, https://arxiv.org/html/2603.11078v1 *(preprints)*, https://arxiv.org/pdf/2501.15134 *(industry paper)*
- Symphony — engineering preview, Apache-2.0, SPEC + Elixir reference: https://github.com/openai/symphony

**Not verified (taken from the spec or prior knowledge):** RouteLLM, vLLM/Aurelio Semantic Router, RouterArena, Inspect AI, Promptfoo, Open SWE internals; the owner's software-factory modules (including the module 07 vs general spec conflict, taken as described), ForgeCode Agent Router, Clef proxy, Clairic and other named adapters; current pricing, quota terms and per-call switching support of subscription harnesses.

**Not backed by local experiments:** every claim in this review about *this* factory's economics — the break-even example numbers, the expectation that harness choice dominates model choice on the owner's repos, and the value of ladders. The §7.3 experiment is designed to test exactly those. Most cited evidence is from 2026 preprints and vendor posts on SWE-bench-like Python workloads; transfer to the owner's repositories, languages and task mix is an assumption.
