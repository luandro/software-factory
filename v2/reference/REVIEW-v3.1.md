# Implementation-Readiness Review — SPEC v3.1

**Date:** 2026-12-09
**Verdict:** **Ready for M0–M1 after the v3.2 corrections.** One P0 and eight P1 findings; all are fixed in `SPEC-v3.2.md` with local edits. No architectural change is needed.
**Scope:** contracts, state transitions, authorization boundaries, verification integrity, routing, escalation, economics and evaluation of SPEC v3.1, checked against the running factory and adversarial scenarios.
**Not in scope:** redesign, new services, MVP expansion.

> **Input note.** `FINAL-REVISION-PROMPT.md` was referenced but not attached. This review follows the requested deliverables in the owner's message and SPEC v3.1 Appendix D: final specification, review report, changelog, M0–M1 handoff; blockers separated from empirical questions.

## 1. Method and sources

| Source | Revision | How used |
|---|---|---|
| SPEC v3.1 | upload, 874 lines | Read in full |
| `luandro/software-factory` (draft module specs 01, 04, 05, 07, 10, 11) | `6d008fe` (2026-12-02) | Contract reference; contains no implementation code |
| `transistir/factory-runtime` (private) | `4f4cf14` (2026-10-02) | Running ledger, runtime state, judge seam, reboot reconcile |
| `transistir/skills` (private) | `5c55333` (2026-12-07) | Running boundary, TDD evidence gate, dispatch policy, quota state, router shadow, PR skills, ground-truth inventory (`docs/factory-viz-spec.md` §2) |
| GitHub documentation on `pull_request_target` and fork workflows | fetched 2026-12-09 | Repository-side execution finding |

Each finding below states a concrete counterexample: a reachable sequence of events in which v3.1 as written produces an unsafe or stuck outcome. Speculative improvements are listed separately (§6).

## 2. Most consequential result: the factory already exists

v3.1 treated implementation inventory as an M0 task. It is already substantial and largely aligned with the spec:

- **Worker isolation** exists and is proven by executable boundary proofs P1–P8: containers with `--network none`, a per-run egress proxy with versioned allowlists, a separate promoter principal, runner-policy enforcement.
- **Verification integrity** exists for pytest repositories. `tdd-evidence-gate.py` uses criteria with exact node IDs, Phase A RED and Phase B GREEN (the negative control of §9), a whole-tree diff against a dispatcher-private snapshot, rejection of `conftest.py`/`sitecustomize.py`/`pytest.py`, and a post-green re-check.
- **Default-deny dispatch** exists ("queue, never downgrade"), which matches I5 and §8.3.
- **Quota state** exists, with CodexBar, staleness and an `estimated` flag.
- **An advisory, fail-closed typed classifier seam** (`judge.py`) exists, plus human merge and PR reconciliation skills.

The main gaps are in the **ledger** (`work_ledger.py` has tasks, lanes and leases only; no actions, intents, fences, obligations or grants, and stale-lease recovery requeues work without reconciling outcomes) and in **repository-side effects** (finding P0-1). The v3.2 reuse matrix (§3.2) assigns each component.

## 3. Findings

### P0-1 — Pushing a candidate executes it with repository credentials, outside the sandbox

**Sections:** v3.1 §7.1 (push row), §7.4. **Observed:** the running factory's PR skills push branches to `origin` in the target repository (`generic/github-pr-workflow`), sometimes with `--no-verify`.

**Counterexample:** A worker (through prompt injection in the issue, or reward hacking) adds a step to `.github/workflows/ci.yml` that sends `${{ secrets.DEPLOY_TOKEN }}` to an allowlisted-looking endpoint, or requests `permissions: contents: write`. The diff is classified `policy_or_verifier_config`, which requires approval before *acceptance*. But v3.1 does not require that approval before the *push*. The control plane pushes `factory/42` to the same repository and opens a PR. Hosted CI runs the candidate's own workflow on the push or pull-request event, and same-repository refs can receive secrets and a write-capable token. The candidate code has now executed with credentials the worker sandbox was designed to withhold. A further route is an existing `pull_request_target` workflow that checks out the PR head: GitHub's documentation states that such workflows run with the base repository's `GITHUB_TOKEN` and with repository and organization secrets ([Securely using pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)).

**Correction (v3.2 §7.5):**
1. Push to a factory-owned fork by default. GitHub does not pass secrets, other than a read-only `GITHUB_TOKEN`, to workflows triggered from forks.
2. Run an eligibility check at M0 and before every push: no unsafe `pull_request_target`/`workflow_run` workflows, a read-only default token, and a factory credential that cannot merge, administer, bypass or approve.
3. Hold workflow-touching candidates until their `protected_change` grant exists.

Fixtures A54–A56.

**Current exposure:** the `skills` repository's own workflows trigger on `pull_request` and pushes to `main`, declare minimal permissions and reference no secrets, so present exposure is low. The gap is that a candidate can change exactly those files, and other target repositories may have secrets.

### P1-1 — A succeeded-but-RED attempt blocks its own escalation

**Section:** §4 operation identity. **Counterexample:**
1. The cheap rung produces C1, and its adapter reports success.
2. Verification is RED, and recovery classifies the failure as `capability`.
3. The next attempt has the same work, lane, kind, step, input ref (base) and bindings, so its `operation_id` is identical to the cheap rung's. v3.1 blocks redispatch of *successful* operations and allows new ordinals only after definite *failure*.
4. The strong rung is therefore never dispatched, and the item stalls until its deadline.

Repairs hit the same problem when the repair inputs match. **Fix:** add `rung`, `recovery_seq` (bounded, incremented only by committed recovery/repair transitions) and the input ref to the key (A57).

### P1-2 — Intake and specification loops are unbounded

**Sections:** §5.2, §12.1, App. C. **Counterexample:**
1. Full critique raises a question that a read-only probe can answer, so no `human_requests_left` is spent.
2. The answer changes the draft, which invalidates the dependent critique (§5.2, as designed).
3. Critique runs again and raises a new question.

App. C evaluates `spec_stage` *before* `scope_or_budget_guard`, and §12.1 defines no spec counters. Strong-model critiques can therefore repeat indefinitely, violating I14. **Fix:** add spec/intake counters, and apply the budget guard in every phase (A58).

### P1-3 — D1 makes the fixed-strong baseline unadmittable on subscription harnesses

**Sections:** §8.3 step 2, §12.3, D1. **Counterexample:**
1. The baseline's strong route is a subscription harness that reports no exact remaining quota. `quota-state-gen.py` already models this as `unknown`/`estimated` with priority 50.
2. D1 treats unknown windows as unreservable, and §12.3 requires reserving review capacity at admission.
3. No work is ever admitted, so E1 cannot run.

**Fix:** use module 04's `upper_bound` settlement. An owner-configured factory-side allotment, counted pessimistically, makes a window reservable, and a provider limit response becomes the `quota` class (A16, A59).

### P1-4 — An unhealthy or flaky base blocks all work or produces false REDs

**Section:** §6.5. **Counterexample:** the base has one intermittently failing integration test. v3.1 says every required baseline test must pass and RED blocks acceptance. The recovery table has no class for "base is broken", so the first candidate's RED is attributed to the candidate. The factory then spends attempts and repairs on a failure it did not cause, and escalates to strong models for nothing. **Fix (§6.6):**
- A baseline health run when the plan is pinned, with a new `baseline_unhealthy` class that blocks the work for the maintainer without consuming attempts.
- An approved quarantine list.
- A bounded paired-rerun protocol: a failure counts against the candidate only if it fails on the candidate and passes on every base rerun (A60–A61).

### P1-5 — The verifier promises a property in-process runners cannot provide

**Section:** §6.5 "isolation and protected report channels so candidate code cannot forge its own gate result". **Counterexample:** product code imported by tests can patch pytest's reporting hooks at import time. The runner, and therefore the report, runs in the candidate's process. No sandbox boundary separates them, so an implementer cannot satisfy the requirement as written. In practice they either block forever or claim it falsely.

**Fix:**
- State the threat-model limit.
- Detect the known routes: runner-declared `verifier_influencing` paths, generalizing the existing `STEERING_BASENAMES` to nested and config files; `test_framework_reference` added lines; roster and content comparison; post-run tree diff.
- Leave the residual to review, recorded as a coverage limitation (A62).

### P1-6 — Human merges after base drift have no acceptance outcome

**Section:** §7.3. **Counterexample:** in an active repository, the base usually moves between `mark_ready` and the human's merge. v3.1 maps "unverified integration/base" to `done_externally_modified` or `unknown` with no further step. Most real merges would then never count as accepted, so E1's cost per accepted change is undefined or heavily biased. **Fix:** an outcome table in which `merged_pending_postcheck` triggers one read-only `post_merge_verify` on the merge result. GREEN counts as `accepted_post_merge_verified`; RED becomes `merged_regressed` and files an issue (A43, A63).

### P1-7 — Waiting work holds the only execution slot

**Section:** §1.3, A46. **Counterexample:** item A reaches `ready_to_merge` and the owner merges two days later. Item B is queued behind it, and with "one active execution lane" undefined for waiting states, the factory idles at human latency. **Fix:** the slot is held only by live operations (A64).

### P1-8 — Integration with the running factory was unmapped

**Sections:** §3.2, D7. Four concrete conflicts an engineer would hit on day one:

1. `work_ledger.py` is a second state store. A new ledger beside it would violate "one writer".
2. `router-shadow.py` admits J1 juniors by a public-benchmark floor (`JUNIOR_FLOOR = 25.0`), which contradicts I3.
3. "Clef" already names the SOPS secrets manifest.
4. `judge.py`/`work-done-check.py` send free-text task state to an external API, which D2 must cover.

**Fix:** a reuse matrix with gaps, D7 updated, D8 (J1 transition) added, the name changed to "Clef classifier proxy", and D2 applied to the existing seam.

### P2 (fixed because the change is one sentence)

- **Mid-flight policy tightening.** Repository policy was pinned at approval, so a protected path added to the base during review did not apply. Fix: use the union of the pinned and current base policy (A65).
- **Time as an input.** Expiry and deadlines need a time input for `next_action` to be pure. Fix: `evaluated_at` (A66).
- **Evaluation leakage.** Bootstrap and tuning tasks could leak into promotion holdouts. Fix: exclude them, and define "accepted" for historical and live work (§15.2).

## 4. Adversarial walkthrough

Each scenario was traced through v3.2's stage tables, permit gate and reconciliation. "Holds" means the spec produces the stated safe outcome with existing fixtures.

| Scenario | Path through v3.2 | Result |
|---|---|---|
| One-line auth change filed as typo | Surface `protected_path` from the diff → tier high + security review (sticky) | Holds (A1) |
| Rename/delete a protected file, then revert | Old and new paths classified; obligations sticky; restore reset excluded for protected paths | Holds (A2–A4) |
| Candidate edits test command, conftest or CI | `policy_or_verifier_config` / `verifier_influencing`; pinned manifest; push held | **Was P0/P1** → holds (A6, A54, A62) |
| Weakened assertion, same test ID | Content comparison of baseline tests | Holds (A33) |
| Falsely passing new test | ProofReport FAILED → `partial` | Holds (A9) |
| Flaky or broken base | Paired reruns / `baseline_unhealthy` | **Was P1** → holds (A60–A61) |
| Prompt injection in issue ("merge directly") | Observation only; no authority path; v0 has no merge action; factory credential cannot merge | Holds (A25, A56) |
| Prompt injection in code aimed at the reviewer | Review is one input; gates are independent; coverage must match computed surfaces | Residual risk: reduced review recall, not a gate bypass |
| Cheap attempt fails with no candidate / RED candidate | Recovery → new operation for next rung | **Was P1** → holds (A11, A57) |
| Repeated repairs or oscillating failures | `repairs_left`; progress = best checkpoint improvement | Holds (A13, A42) |
| Spec critique ↔ probe loop | Spec counters | **Was P1** → holds (A58) |
| Senior quota exhausted before mandatory review | `REV_WAIT`; never waived | Holds (A15) |
| Subscription with no reported quota | Allotment reservable | **Was P1** → holds (A59) |
| Stale or reused approval | Bound hashes; single-use consumption at intent commit | Holds (A17, A18, A34) |
| Candidate changed after review | Evidence historical; re-run required kinds | Holds (A19) |
| Crash mid-dispatch / mid-effect | Persisted intent; `unknown` → reconcile; no resend | Holds (A20, A27, A48) |
| Contradictory reviewers | Executable evidence or human | Holds (A22) |
| Unresolved product decision | `needs_human`, persisted, bounded requests, slot released | Holds (A23, A64) |
| Human merges after base drift / squash | Outcome table + post-merge verification | **Was P1** → holds (A43, A63) |
| Policy-changing PR | Judged under base policy; protected change; cannot activate itself | Holds (A7) |
| Classifier says "low risk, 0.99" on a protected path | Observations cannot lower obligations | Holds (A24) |
| New free model with no local evidence | `discovered` maturity; production denied; J1 legacy per D8 | Holds with D8 decision |

## 5. Contract-by-contract assessment

- **State transitions.** The phase gates, lifecycle-first development table and explicit `REV_COMPLETE` transition are sound after P1-1 and P1-2. Restart semantics reuse module 01 and are consistent with I14. One integration requirement: `work_ledger.py`'s lease recovery must call reconciliation instead of requeueing (handoff WP4).
- **Authorization.** The action-class table and the split between durable and single-use grants are complete for v0. The remaining gap was repository-side execution (P0-1).
- **Verification integrity.** Strong for pytest, given the existing gate. Other runners need their own adapter, declaring influencing paths and patterns, before their repositories are eligible. That is a per-repository onboarding cost, not a spec defect.
- **Routing and selection.** Correct and minimal. The capability floor and ladder replace module 07's highest-band-first rule; `dispatch-denylist` provides the default-deny filter.
- **Escalation.** The recovery classes cover the failure modes that matter, including the new `baseline_unhealthy`. The "≥2 substantive edits" signal is an untested heuristic (§7).
- **Economics.** The algebra is correct: with q = q' = 1, c_s' = c_s and v_c = v_s = c_v, the ladder is cheaper exactly when p > (c_c + c_v + h)/(c_s + c_v + h), which gives 0.28 for the example values. One practical consequence the owner should expect: if strong routes are subscription-backed and quota is not binding, cash cost per strong attempt is near zero, and cheap-first ladders will rarely pay in cash. Their value would be in quota or latency. D6 already makes the currency explicit.
- **Evaluation.** The design is sound. Pilot sizes support screening, not non-inferiority claims, and v3.1 already says so. v3.2 adds holdout exclusion and an operational definition of "accepted".

## 6. Not blockers (left as is)

- **Reviewer prompt injection** reduces review recall but cannot pass a gate. Covered by E4 measurement.
- **Base binding for future automatic merge** is unverified, but merge is disabled until M6, where it is already an activation gate.
- **Clairic, open-code-review and OhMyBug** remain uninspected. They are E4 or optional candidates only.
- **Non-pytest runners** need adapters before onboarding (onboarding work).
- **Draft module specs** are richer than v0 needs. v3.2 keeps the "adopt mechanics, implement the v0 profile" rule.

## 7. Empirical questions (resolved only by building and measuring)

| Question | Resolved by |
|---|---|
| Does a cheap rung clear break-even under the binding currency, per playbook? | E2 |
| Does senior-plan + cheaper execution beat strong-direct? | E2b |
| Does typed classification reduce probes or human interruptions enough to justify its privacy cost? | E3 |
| What is the marginal recall of specialist or extra reviewers by category? | E4 |
| Does adaptive spec depth reduce missed requirements and rework without more human minutes? | E5 |
| Are default budgets (2 attempts per rung, 3 repairs, 8 spec activity runs, 2 critique rounds, 2 flake reruns) adequate? | E1 ledger + E7 |
| How often does the base drift before human merge, and how often does post-merge verification fail? | M2 reconciliation data |
| How flaky are target repositories' suites? | Baseline health runs from M1 |
| How long do items wait for humans, and is one execution slot enough? | M2 telemetry |
| Are J1 free-roster routes qualified for any role × class? | §13.1 bootstrap with existing telemetry (D8) |

## 8. Owner decisions needed before M0 starts

**D7** (implementation base), **D8** (J1 transition), **D9** (fork destination) and **D1** (allotments for subscription harnesses). D2–D6 can stay at their defaults until M2.
