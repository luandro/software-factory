# Factory Routing Specification

**Version:** 1.0 (extracted from SPEC v3.2, 2026-12-09)
**Status:** Proposal for owner approval; not authorization to implement or deploy.
**Relationship:** This document is the routing part of the factory. It replaces SPEC v3.2 §5, §8 and §14 and the routing rows of §12; the rest of SPEC v3.2 (the *core*) stays authoritative for everything routing consumes. If the two disagree on routing behavior, this document wins and v3.2 must be updated to match.

---

## 1. What routing decides

For one work item, routing decides:

1. **What happens next:** which activity, method or playbook step (spec depth, development method, review coverage).
2. **Who does it:** which qualified configuration (harness + model + settings), or a deterministic tool, or a human.
3. **When to change course:** escalate intelligence, change method, gather evidence, go back to an earlier loop, wait, or hand to a human.
4. **When to stop:** loop complete, budget spent, or blocked.

Routing does **not** decide or perform any of the following. They live in the core spec:

| Not routing | Core section |
|---|---|
| What must be proven before acceptance (obligations, surfaces, assurance tiers) | v3.2 §6 |
| Whether a check passed (verifier, manifests, baseline health) | v3.2 §6.5–6.6 |
| Whether an action is allowed to run (permits, grants, fences) | v3.2 §7.1–7.2 |
| Pushing, PRs, merge, reconciliation, CI boundary | v3.2 §7.3–7.5 |
| Ledger, crash recovery, sandbox, egress | v3.2 §3–4, §7.4, §12.4 |
| Qualification, promotion and evaluation of configurations and policies | v3.2 §13, §15 |

Routing reads the core's results; it never produces or overrides them.

## 2. Principles

1. **Rules decide; models observe.** Routing is a pure function. Models, probes, classifiers and humans supply observations; only the rules turn them into decisions.
2. **Routing can add scrutiny, never remove it.** It may request more critique, review or evidence than required, but cannot lower an obligation, skip a required review or treat a wait as success.
3. **Capability is separate from assurance.** How strict acceptance is (assurance) does not dictate how strong the worker must be (capability). A repository may set a capability floor for a surface.
4. **Cheapest qualified, never below the floor.** Configurations are tried in a playbook's ladder order; a lower class is never a fallback.
5. **Change method before buying intelligence.** Context, method, decomposition and diagnosis come before a stronger model.
6. **Every loop is bounded** and ends in a defined exit.

## 3. Interface with the core

**Inputs (read-only):**

| Input | Meaning for routing |
|---|---|
| `phase`, `loop_state`, `recovery_seq`, `evaluated_at` | Where the item is; bounded recovery counter; the only clock |
| `workspec` (draft or approved, hash) | Spec loop target / development scope |
| `obligations` (sticky) | Required checks, review kinds, human approvals, tier, execution floors |
| `oracle[]` per acceptance criterion | `adequate` / `partial` / `none`, provenance |
| `gate_status` for current candidate | `missing` / `GREEN` / `RED` / `MISCONFIGURED` / `baseline_unhealthy` |
| `attempts[]` | Outcome class, candidate SHA, rung, usage, progress marker |
| `reviews[]` | Structured review results for exact candidate (kind, scope, findings, dispositions) |
| `spec_activity_records[]` | Activity kind, input digest, state, results |
| `observations[]` | Probe reports, classifier answers; never authority |
| `budgets` | Per-loop counters below (§10) |
| `registry`, `resources` | Qualified configurations per role × task class; reservable capacity |
| `human_decisions` | Answers and decisions from the product owner |

**Output:** `Decision { loop, action | none, disposition, transition?, reason_codes[], capability_req?, selected_config? }`. Dispositions: `continue`, `advance`, `wait`, `blocked`, `needs_evidence`, `needs_human`, `done`, `failed`. A decision with no action never means success; every loop exit is an explicit `transition`.

## 4. The three loops

```mermaid
flowchart LR
    I([Authorized request]) --> S
    subgraph S [Spec loop]
      S1[Select next activity] --> S2[Run activity] --> S1
    end
    S -- "WorkSpec approved" --> D
    subgraph D [Development loop]
      D1[Select playbook / step] --> D2[Run step] --> D3[Verify] --> D4{Result}
      D4 -- "RED / no candidate" --> D5[Recovery] --> D1
    end
    D -- "GREEN + oracles adequate" --> R
    subgraph R [Review loop]
      R1[Required review kinds] --> R2[Run review] --> R3{Findings}
      R3 -- "coverage gap / dispute" --> R4[Evidence step] --> R1
    end
    R -- "complete" --> A([Acceptance — core])
    R -- "blocking finding" --> D
    R -- "intent question" --> S
    D -- "spec conflict / scope change" --> S
    S & D & R -- "budget spent / human-owned" --> H([Human])
```

### 4.1 Loop transitions (the only edges)

| # | From → To | Condition | Reason code | What carries over |
|---|---|---|---|---|
| T1 | entry → Spec | Authorized request, no approved WorkSpec for this revision | `ENTER_SPEC` | Intake observations |
| T2 | entry → Development | Approved WorkSpec already exists for this revision and policy | `ENTER_DEV` | — |
| T3 | Spec → Development | WorkSpec approved (core grant) | `SPEC_APPROVED` | WorkSpec hash, oracle plan, obligations |
| T4 | Development → Review | Candidate gate `GREEN` and every AC `adequate` or human-accepted | `DEV_TO_REVIEW` | Candidate SHA, gate and proof reports |
| T5 | Review → Development | A blocking finding is accepted as credible (repair) | `REV_REPAIR` | Findings to fix; `recovery_seq + 1` |
| T6 | Review → Spec | A finding concerns product intent | `REV_INTENT` | Finding as a question; candidate kept but fenced |
| T7 | Development → Spec | `spec_conflict`, scope outside the approved WorkSpec, or a missing human decision | `DEV_TO_SPEC` | Evidence; obligations (sticky) |
| T8 | Review → Acceptance | All required review kinds valid for the exact candidate, coverage adequate, no unresolved blocking findings | `REV_COMPLETE` | Review results (acceptance guard is in the core) |
| T9 | Any → Human | Budget spent, human-owned decision, unresolvable dispute, or blocked without a route | `NEEDS_HUMAN` | Dossier: state, evidence, options |
| T10 | Any → Wait | Capacity or quota unavailable for a required step | `WAIT_CAPACITY` | Absolute wait deadline |

Rules for back-edges:

- Going back to Spec (T6, T7) always produces a **new WorkSpec revision** that needs approval. In-flight development work is fenced. Spec activities already completed are reused unless their inputs changed.
- Obligations never reset on a back-edge (core §6.3).
- Counters never replenish on a back-edge (§10).

## 5. Spec loop

**Purpose:** turn a request into an approved WorkSpec with enough intent, design, critique and oracle quality for its risk.
**Entry:** T1, T6, T7. **Exit:** T3, T9, T10.

### 5.1 Activities and fixed order

The loop selects **one activity at a time**, in this fixed priority order. It picks the first activity that is *required* and *not complete for its current inputs*.

| Order | Activity | Required when | Reason code |
|---|---|---|---|
| 1 | **Human decision** | A conflicting or missing human-owned decision (preference, trade-off, policy) | `SPEC_HUMAN_DECISION` |
| 2 | **Ground** (repository investigation / grill-with-docs) | Domain vocabulary or existing behavior unclear | `SPEC_GROUND` |
| 3 | **Discover** (grill) | Behavior or preference missing and not answerable from repo or docs; asks only unanswered questions | `SPEC_DISCOVER` |
| 4 | **Design** (time-boxed research + design note) | Unfamiliar technology, or ≥2 viable designs and no repo precedent | `SPEC_DESIGN` |
| 5 | **Critique** — lite or full | Lite: design uncertainty, reversible, tier ≠ high. Full: tier high, irreversible, security/data boundary, or weak oracle on a consequential AC | `SPEC_CRITIQUE_LITE` / `SPEC_CRITIQUE_FULL` |
| 6 | **Oracle design** | Any AC whose oracle plan is `none` or `partial` | `SPEC_ORACLE` |
| 7 | **Formalize** | All required activities complete, no open human decisions | `SPEC_READY` |

Grounding comes before discovery so the human is asked only what the repository cannot answer. If full critique is required, it supersedes lite; lite is never run first as a cheap step.

### 5.2 Completion and invalidation

- Each activity has a record keyed by `(kind, input_digest)`. An activity is complete when its record is `completed` and the input digest still matches.
- A new answer, design change or critique finding changes the draft. That invalidates only the activities whose inputs changed, and the loop resumes at the highest-priority incomplete activity.
- An unanswered question or an undispositioned critique finding is not completion.
- If oracle design cannot reach `adequate`, the loop proposes a human-assurance path for that AC. That path is a human decision (order 1); the loop does not block silently.
- If a required technique is not implemented or not qualified, the loop routes to an approved equivalent that meets the same obligations, or to `blocked`. It never silently substitutes direct specification.

### 5.3 Who performs each activity

| Activity | Production baseline (v0) | Hypothesis to test (E5) |
|---|---|---|
| Human decision | Human | — |
| Ground | Strong, read-only | Cheap read-only |
| Discover | Strong | Mid |
| Design | Strong | Strong |
| Critique (lite/full) | Strong, fresh context, different session from the drafter | Same |
| Oracle design | Strong, session independent of the future implementer | Same |
| Formalize | Deterministic schema checks + strong | Deterministic + cheap |

**Shadow mode (D3):** the loop shows the human the chosen activity and reason code. The human may confirm or override within policy; overrides are logged. Humans decide intent and trade-offs, not techniques.

## 6. Development loop

**Purpose:** produce a candidate that passes the pinned verification with adequate oracles, within the approved scope.
**Entry:** T2, T3, T5. **Exit:** T4, T7, T9, T10.

### 6.1 Order of evaluation (first match wins)

| # | Condition | Decision | Reason code |
|---|---|---|---|
| 1 | Approved inputs changed (WorkSpec, authorization, policy) | Fence; exit via T7 or re-enter intake | `DEV_STALE_INPUTS` |
| 2 | An operation is pending, running or unknown | Wait or reconcile; nothing new | `DEV_INFLIGHT` |
| 3 | Candidate touches scope outside the WorkSpec, or new human decision needed | Exit T7 | `DEV_TO_SPEC` |
| 4 | Development budget spent | Exit T9 | `DEV_BUDGET` |
| 5 | `gate_status = baseline_unhealthy` | `blocked` for maintainer (no counter consumed) | `DEV_BASELINE` |
| 6 | Last attempt failed, or `gate_status` is `RED`/`MISCONFIGURED` | Recovery (§6.4) | `DEV_RECOVER` |
| 7 | Candidate exists, gate `missing` | Verify | `DEV_VERIFY` |
| 8 | Gate `GREEN`, some AC `partial`/`none` | Oracle improvement (§6.5) | `DEV_ORACLE` |
| 9 | Gate `GREEN`, all ACs adequate or human-accepted | Exit T4 | `DEV_TO_REVIEW` |
| 10 | Repair entry (T5) pending | Run repair step (§6.3) | `DEV_REPAIR` |
| 11 | Active playbook has a next step | Run it via selector (§8) | `DEV_STEP` |
| 12 | No playbook selected | Select playbook (§6.2) | `DEV_SELECT` |
| 13 | None of the above | `blocked` with dossier | `DEV_NO_TRANSITION` |

### 6.2 Playbook selection (once per entry, first match)

| Condition | Playbook | Reason code |
|---|---|---|
| Transformation expressible as a validated script/codemod | `deterministic` | `DEV_DETERMINISTIC` |
| Change exceeds one verifiable unit | `decompose` (child WorkSpecs, each authorized); in v0, re-scope with human | `DEV_DECOMPOSE` |
| Migration, behavior-preserving refactor or other specialized surface | `migration` / `refactor-characterize`, or block if not qualified | `DEV_SPECIALIZED` |
| Bug with reproducible failure | `bugfix-tdd` | `DEV_TDD` |
| Bug without reproduction or unclear scope | `investigate` (read-only), then select again | `DEV_INVESTIGATE` |
| Otherwise, bounded and verifiable | `direct` | `DEV_DIRECT` |

### 6.3 Repair (re-entry from review)

- A repair is a new execution step of the **same** playbook. It starts from the current candidate (input ref = candidate SHA) and takes the findings to fix as input. The playbook is not re-selected.
- Each repair increments `recovery_seq` and consumes one `repairs_left`.
- The repaired candidate goes through verification again (row 7). Then it goes through **all** required review kinds again, because a new candidate invalidates earlier reviews (core I6). Reviewers receive the prior findings so they can confirm the fixes.

### 6.4 Recovery (after a failed attempt or a RED gate)

Classify the failure from ledger signals, then apply the first corrective action. A stronger model is used only for `capability`.

| Class | Signal | Action | Stronger model? |
|---|---|---|---|
| `infra` | Provider 5xx/timeout, adapter or sandbox crash | Same config once → equivalent config → wait | No |
| `quota` | Provider limit, stale window | Equivalent qualified config → wait | No |
| `verifier_misconfig` | `MISCONFIGURED`, not comparable | `blocked` for maintainer | No |
| `denied` | Authorization, isolation, egress denial | `blocked`; never retry | No |
| `missing_context` | Wrong files, unresolved symbols | Investigate / retrieval step | No |
| `method` | No reproduction for a bug; no characterization for a refactor | Switch playbook | No |
| `spec_conflict` | AC contradicts code or another AC | Exit T7 | No |
| `capability` | Same required check still failing after ≥2 substantive edits, or rung budget spent without progress | Next rung in the ladder; or senior diagnosis if enabled | **Yes** |
| `unknown`/`mixed` | None clearly | One diagnose step (read-only); reclassify; still unknown → T9 | Only after reclassification |

**Progress** means a newly completed required step, or strictly more required checks passing than the best checkpoint so far under the same obligations. A new diff hash alone is not progress.

### 6.5 Oracle improvement (after GREEN)

When a candidate is GREEN but an AC's evidence is `partial` or `none`:

1. A session other than the implementer writes or strengthens the check. A bug fix needs a negative control (fails on base for the intended reason, passes on candidate).
2. The candidate is verified again.
3. If the AC is still not adequate, an additional targeted review is run, then a human-acceptance request for that AC (T9).

Oracle improvement consumes `oracle_rounds_left`.

## 7. Review loop

**Purpose:** establish the required review coverage for the exact candidate, and resolve findings with evidence, not by seeking approval.
**Entry:** T4. **Exit:** T5, T6, T8, T9, T10.

### 7.1 What is required

The required review kinds come from the obligations (core): at least `general` for any code change, plus kinds the surfaces require (`security`, `data`, `concurrency`, `migration`, `performance`, …). A specialist kind is satisfied only by a configuration qualified for that kind. A general reviewer given a checklist counts as `general+checklist`, not as the specialist.

### 7.2 Order of evaluation (first match wins)

| # | Situation | Decision | Reason code |
|---|---|---|---|
| 1 | Candidate changed since a review | Mark dependent reviews stale; continue | `REV_STALE` |
| 2 | Review budget spent | Exit T9 | `REV_BUDGET` |
| 3 | A required kind is missing and no qualified reviewer exists | `blocked` | `REV_NO_ROUTE` |
| 4 | A required kind is missing and no capacity now | Exit T10 (never waived) | `REV_WAIT` |
| 5 | A required kind is missing | Dispatch qualified reviewer, fresh read-only session, no implementer narrative | `REV_REQUIRED` |
| 6 | Reported inspected scope does not cover the computed changed surfaces, or reviewer reports a limitation | Same kind once with targeted context; then an additional qualified reviewer | `REV_COVERAGE_GAP` |
| 7 | Blocking finding concerns product intent | Exit T6 | `REV_INTENT` |
| 8 | Blocking finding disputed on facts | Evidence step: a strong session designs an executable check; result decides; unresolved → T9 | `REV_DISPUTE` |
| 9 | Credible blocking finding (executable evidence, reproducible, or undisputed) | Exit T5 (repair) | `REV_REPAIR` |
| 10 | Indeterminate blocking finding | One diagnose step; still unresolved → T9 | `REV_UNRESOLVED` |
| 11 | All required kinds valid, coverage adequate, no open blocking findings | Exit T8 | `REV_COMPLETE` |
| 12 | Otherwise | `blocked` with missing evidence | `REV_INCOMPLETE` |

**Never:** majority vote, asking another reviewer until one approves, treating no comments or high confidence as coverage, or letting a senior opinion alone dismiss a substantiated blocking finding. Non-blocking findings are recorded and filed as issues; they do not trigger repair.

## 8. Execution selection

Every model-executed step states `capability_req = {role, min_class, tools, context_profile}`. The selector returns one qualified configuration or a denial.

**Floor:** `max(step default, repository execution floor for touched surfaces, current rung)`.

**Procedure:**

1. Filter the registry: role matches; maturity `production` for this role × task class; healthy; allowed by data policy; sandbox-compatible; class ≥ floor.
2. Filter by resources: reservable now for this step **and** for the remaining mandatory reviews.
3. Order by the playbook's ladder for this task class (v0: `[strong]` everywhere). Within a rung, apply the owner's resource preference (D6), then stable registry order.
4. Return the first, with rejected candidates and reasons. Otherwise deny: `NO_QUALIFIED_CONFIG` → `blocked`; `NO_CAPACITY` → wait.
5. Never select below the floor.

**Options** (only `deterministic` and `strong direct` are production in v0):

| Option | Description | Status |
|---|---|---|
| Deterministic | Script, codemod, formatter | Production |
| Strong direct | Strong qualified configuration does the step | Production baseline |
| Cheap → strong ladder | Cheap with spend cap, then strong | Experiment E2 |
| Senior-assisted | Strong plans or diagnoses; cheaper qualified configuration executes (same session or clean handoff) | Experiment E2b |
| Balanced | Mid-class rung | Only if E2 shows a gap |
| Per-step routing | Per-call model switching inside one API harness | Research E8 |

**Configuration identity** = harness + version + model snapshot + reasoning effort + tool profile + context profile + prompt/skill digests + account. No mid-session model switching; no unsupported subscription proxying.

**Independence rules:** reviewers and critics run in sessions separate from the implementer or drafter. Oracle improvement runs in a session separate from the implementer.

## 9. When to escalate intelligence

| Situation | First response | Escalate to stronger model when |
|---|---|---|
| Spec has design uncertainty | Design + critique at the required depth | Required depth is "full" (directly, not as a second step) |
| Development fails | Recovery class action (§6.4) | Class is `capability` |
| Unknown failure | One diagnose step | Reclassified as `capability` |
| Review dispute | Executable evidence designed by a strong session | — (evidence decides, not seniority) |
| Coverage gap | Targeted context, same kind | A second reviewer is needed; it must be qualified for the kind |
| Hard task, cheap route available (experiment) | Senior-assisted plan | Plan + cheap execution fails |

Do **not** escalate for infrastructure, quota, verifier, denial, missing context or method failures.

## 10. Budgets and termination

Counters are per work item, never replenished by loop changes, candidate changes or rung changes. They can be extended only by a single-use human grant (core §7.2). Defaults are starting heuristics.

| Loop | Counter | Default | On exhaustion |
|---|---|---|---|
| Spec | `spec_activity_runs_left` | 8 | T9 |
| Spec | `critique_rounds_left` | 2 | T9 |
| Spec / Intake | `probes_left` | 3 | T9 |
| All | `human_requests_left` | 3 | `failed` per policy |
| Development | `attempts_left` per rung | 2 | Next rung or T9 |
| Development | `diagnostics_left` | 1 | T9 |
| Development | `oracle_rounds_left` | 2 | Human acceptance request (T9) |
| Dev ↔ Review | `repairs_left` | 3 | T9 |
| Review | `coverage_retries_left` per kind | 1 | T9 |
| Review | `dispute_checks_left` | 2 | T9 |
| All | `money_left`, `wall_clock_left` | per task class | T9 |
| All | wait deadline (absolute) | per policy | T9 |

**Termination guarantee:** every decision either records progress (§6.4 definition, or a completed spec activity, or a newly satisfied review kind), consumes one counter, or exits the loop. Back-edges are bounded by the counters they consume: T5 by `repairs_left`, T6/T7 by `human_requests_left` and the spec counters.

## 11. Economics of ladders

A ladder is enabled for a task class only if it passes the quality gate first: acceptance no worse than the predeclared margin, no extra escaped defects, no hard-gate violations. Only then is it compared on cost per accepted change, per currency (cash, quota, human minutes, latency, reported separately).

```text
E[cost | ladder]   = c_c + v_c + (1 − p)(h + c_s' + v_s)      P(accept | ladder) = p + (1 − p) q'
E[cost | direct]   = c_s + v_s                                P(accept | direct) = q
compare E[cost] / P(accept)
```

With `q = q' = 1`, `c_s' = c_s` and `v_c = v_s = c_v`, the ladder is cheaper when `p > (c_c + c_v + h) / (c_s + c_v + h)`. Example: c_s = $2.00, c_c = $0.20, c_v = $0.30, h = $0.20 gives 0.28. A cheap rung is allowed only for task classes whose oracles are adequate *before* implementation. If strong capacity is subscription-backed and quota is not binding, cheap rungs rarely pay in cash; the binding currency (D6) decides.

## 12. Routing fixtures

These are subsets of core Appendix A plus routing-specific cases. Each is a deterministic test of `next_action` on snapshots.

| # | Given | Expect |
|---|---|---|
| RF1 | Request needs grounding and discovery | Ground runs before discover; human asked only questions the repo cannot answer |
| RF2 | Tier high spec | Full critique directly; lite never run first |
| RF3 | Answer changes draft after critique | Only invalidated activities rerun; `critique_rounds_left` decremented; at 0 → T9 |
| RF4 | Oracle cannot reach adequate in spec | Human-assurance proposal as a human decision; no silent block |
| RF5 | Required technique unavailable | Approved equivalent or `blocked`; never direct spec |
| RF6 | Dev: RED candidate, class `capability` | Next rung; new operation (`recovery_seq`) |
| RF7 | Dev: provider 503 twice | Same config, equivalent config, wait; no escalation |
| RF8 | Dev: GREEN, one AC partial | Oracle improvement by separate session; reverify; then review or T9 |
| RF9 | Review: blocking finding credible | T5; repair from candidate; same playbook; all review kinds rerun on new candidate |
| RF10 | Review: dispute | Evidence step decides; no majority vote; unresolved → T9 |
| RF11 | Review: intent question | T6; new WorkSpec revision; candidate fenced |
| RF12 | Dev: candidate touches out-of-scope path | T7 |
| RF13 | Repairs exhausted | T9 with dossier |
| RF14 | Reviewer unavailable | T10 wait with deadline; never `REV_COMPLETE` |
| RF15 | Same snapshot twice | Identical decision and reason codes |
| RF16 | Back-edge to spec and return | Counters not replenished; obligations kept; completed activities reused |

## 13. Clarifications relative to SPEC v3.2

These are the places where v3.2's loops were ambiguous; this document resolves them.

| v3.2 ambiguity | Resolution here |
|---|---|
| §5.2 says "first applicable row wins" but also "rows 2–7 can all fire"; order of grounding vs discovery unclear | One activity at a time in a fixed priority order; ground before discover (§5.1) |
| Repair re-entry undefined: which development row, start from base or candidate, reselect playbook? | Repair = next step of the same playbook from the current candidate; `recovery_seq + 1`; full re-verification and re-review (§6.3) |
| Loop exits spread over §5.2, §5.3, §5.4 and §5.5 | One transition table T1–T10 (§4.1) |
| Oracle improvement appeared in both spec and development without a boundary | Spec: oracle *design* before approval; development: oracle *improvement* after GREEN by a separate session, with its own counter (§5, §6.5) |
| Who resolves a review dispute, and in which loop | Evidence step inside the review loop, designed by a strong session; evidence decides (§7.2 row 8) |
| Per-loop budgets not stated; some counters missing | Budget table per loop, including `oracle_rounds_left` and `dispute_checks_left` (§10) |
| Back-edge to spec: what happens to work, counters, obligations | New WorkSpec revision, fenced work, counters and obligations kept (§4.1) |
