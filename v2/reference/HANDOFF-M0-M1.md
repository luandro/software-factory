# Engineering Handoff — M0 and M1

**Spec:** `SPEC-v3.2.md` (normative). **Review:** `REVIEW-v3.1.md`. **Date:** 2026-12-09.
**Goal of M0–M1:** the correctness spine — after M1 the factory can run fixed-strong work items whose every decision, permit, effect and piece of evidence goes through the v3.2 contracts, with Appendix A v0 fixtures passing. No adaptive routing, no automatic merge.

## 0. Before writing code

**Owner confirms:**

| Decision | Default to confirm |
|---|---|
| D7 | Extend the running Python factory (`transistir/factory-runtime`, `transistir/skills`); no rewrite |
| D9 | Candidate refs pushed to a factory-owned fork |
| D1 | Factory-side allotment per subscription harness used by the strong baseline (state the numbers) |
| D8 | J1 legacy use limited to `transistir/skills` during M0–M1 |

**Starting revisions (pin in the compatibility matrix):** `luandro/software-factory@6d008fe`, `transistir/factory-runtime@4f4cf14`, `transistir/skills@5c55333`.

**Process rules from `transistir/skills/AGENTS.md`:**
- Code under `infra/` goes through a junior harness with TDD evidence, then the senior merge gate.
- Refresh the architecture artifacts (`docs/factory-viz-snapshot.py`, `factory-viz.html`, `factory-viz-spec.md` §2) after every merged change.
- Every non-blocking review finding becomes a GitHub issue before the session ends.

**Placement convention (from the factory-runtime README):**
- Pure policy that ships with skills releases goes in `transistir/skills/infra/`: contracts, `next_action`, stages, assurance, selector, runner adapters.
- Stateful, per-machine code goes in `transistir/factory-runtime/`: ledger, migrations, permit gate, reconciliation, effect runner.
- `COMPAT.md` pins the pair.

## 1. M0 — Reconcile and inventory (no runtime behavior change)

| # | Deliverable | Reuse | Acceptance |
|---|---|---|---|
| M0.1 | Compatibility matrix: each v3.2 contract → existing component, module spec section, gap, owner | §3.2 table; `docs/factory-viz-spec.md` §2 | Every row of SPEC §3.2 confirmed or corrected against code; every state file in `factory-viz-spec.md` §2.5 assigned to exactly one writer |
| M0.2 | Single-writer decision: `work-ledger.db` becomes the v3.2 ledger; list other state files (`runtime-state.json`, `quota-state.yaml`, router JSON) as **observations**, never work state | `work_ledger.py` | Written decision; no second work-state DB planned |
| M0.3 | Repository eligibility checker (`infra/repo-eligibility-check.py`): workflow triggers (`pull_request_target`, `workflow_run` with PR checkout), default token permission, environment protection, branch protection on default branch, factory credential capabilities (merge/admin/bypass/approve) | `gh api`; existing `router-gate-check.sh` style | Report for each target repo; fails closed on unreadable settings; fixtures A55, A56 as unit tests on recorded API responses |
| M0.4 | Factory fork(s) created; credential scoped to push to fork + open PRs on target | — | Checker passes for the first target repository |
| M0.5 | Fixture harness skeleton: snapshot builder, fake adapters, deterministic `evaluated_at` | `infra/tests` pytest layout | Harness runs an empty A28 test |
| M0.6 | Deferral list approved: modules 02/03/06/08/09/12/13 beyond §3.2; merge/deploy effects; multi-lane; classifiers | — | Owner sign-off |

## 2. M1 — Correctness spine

Work packages are ordered by dependency. Each lists its fixtures; a WP is done only when its fixtures and the existing boundary proofs pass.

### WP1 Ledger migration (factory-runtime)
- Additive migrations on `work-ledger.db`. Tables: `work_items`, `actions` (unique `(operation_id, ordinal)`), `attempts`, `obligations` + `obligation_contributions`, `durable_grants`, `effect_grants`, `effect_intents`, `gate_reports`, `proof_reports`, `review_results`, `oracle_records`, `reservations`, `events` (append-only), and `system` (owner epoch, dispatch epoch, `system_stopped`).
- Settings: WAL, foreign keys, `synchronous=FULL` for dispatch/effect commits (module 01 §5).
- Keep the `work_ledger.py` CLI working as a compatibility layer over the new tables.
- **Replace `recover()`.** A stale lease must mark live operations `unknown` and trigger reconciliation, never requeue work directly.
- **Fixtures:** A27, A37, A47, A48; migration on a copy of a real `work-ledger.db`.

### WP2 Contracts and `next_action` skeleton (skills/infra)
- Typed `Snapshot`, `Decision` and `Action`, with exhaustive dispositions and reason codes as an enum.
- `operation_id` per §4, including rung, `recovery_seq` and input ref.
- Stage functions stubbed per §5 tables, with lifecycle rows first; `budget_guard` runs in every phase.
- No I/O in this package. A lint or test forbids imports of subprocess, network and sqlite in policy modules.
- **Fixtures:** A28, A29, A35, A57, A58, A66 and the stage-table rows for v0 playbooks.

### WP3 Assurance and surfaces (skills/infra)
- Compute the diff from git objects with rename/copy detection; classify old and new paths, mode, type and symlink.
- Surface classes per §6.2. The pytest runner adapter declares `verifier_influencing` paths (generalize `STEERING_BASENAMES` from `tdd-evidence-gate.py` to nested and config files) and `test_framework_reference` patterns.
- Sticky union with provenance contributions; restore-reset rules (§6.4); union of pinned and current base repository policy.
- **Fixtures:** A1–A7, A40, A49, A62, A65.

### WP4 Permit gate, grants, fences, reconciliation (factory-runtime)
- `permit()` per §7.1 action-class table.
- Single-use grant consumption in the intent transaction; durable grants scoped by bindings.
- Fence and owner epoch; `stop` semantics (module 01 §7); a restart revokes permits and reconciles.
- **Fixtures:** A17, A18, A30, A31, A34, A41, A46, A64.

### WP5 Trusted verifier (skills/infra/boundary)
- Wrap `tdd-evidence-gate.py` as the pytest implementation of `VerificationStrategyV1`: a pinned manifest (runner/toolchain/dependency identities, config digests, `test_roster_before` with test content hashes); trusted parser output written to a verifier-owned path; post-run tree diff.
- Baseline health run at pin time; quarantine list from trusted policy; paired flake reruns (§6.6).
- `GateReport` and `ProofReport` per module 10, bound to the manifest, WorkSpec, policy, base and candidate.
- **Fixtures:** A8, A9, A32, A33, A44, A51, A60, A61; the existing `test_tdd_evidence_gate.py` still passes.

### WP6 Worker isolation binding (skills/infra/boundary)
- `operational-dispatch.sh` refuses to start without a valid one-time permit matching action, fence and manifest digest.
- Results from an old fence are rejected.
- Egress data-ceiling check per run profile.
- **Fixtures:** A25, A39, A50; boundary proofs P1–P8 still pass.

### WP7 Repository-side boundary and effects (factory-runtime)
- Effect runner for `push_candidate` (to the fork, expected-old-OID compare-and-swap), `upsert_pr` (cross-repository), `comment` and `mark_ready`.
- Persist the intent before the call; revalidate eligibility (M0.3) immediately before each push.
- Hold candidates touching workflow paths until a `protected_change` grant exists.
- An effect with an unknown outcome is reconciled from destination state.
- **Fixtures:** A54, A55, A56 (runtime), A20 (structure only; merge stays disabled).

### WP8 PR reconciliation (factory-runtime)
- Outcome table per §7.3, matching on PR head at merge time and the merge-result tree.
- `post_merge_verify` as a read-only verifier action on the merged commit; file an issue on `merged_regressed`.
- **Fixtures:** A21, A43, A53, A63.

### WP9 Selector and resources (skills/infra)
- Eligibility from `dispatch-denylist` plus registry maturity per role × task class.
- Resources from `quota-state.yaml` mapped to `exact_ledger` / `upper_bound` / unavailable; factory-side allotments (D1); reservation of mandatory review at admission.
- Denials: `NO_QUALIFIED_CONFIG` → `blocked`, `NO_CAPACITY` → `wait`.
- **Fixtures:** A15, A16, A26, A52, A59.

### WP10 Recovery and budgets
- Recovery table §5.4 including `baseline_unhealthy` and `unknown` → one diagnose.
- Progress defined as improvement on the best checkpoint; counters never replenish implicitly.
- **Fixtures:** A11, A12, A13, A14, A42.

## 3. Definition of done for M1

- All Appendix A fixtures applicable to v0 pass in CI: A1–A19, A21–A66 except merge-only behavior. A20 is limited to effect-intent structure.
- Existing suites pass: `infra/tests` (boundary proofs, TDD evidence gate, operational dispatch, egress proxy, quota state, router shadow).
- One end-to-end dry run on a sandbox repository:
  1. Authorized issue.
  2. Approved WorkSpec (direct).
  3. Strong `bugfix-tdd` attempt.
  4. Verify.
  5. General review.
  6. Fork push and PR.
  7. `mark_ready`.
  8. Human merge.
  9. Reconciliation outcome recorded.

  Every step has a ledger action, a permit and a reason code.
- Kill the daemon at three points (after intent commit, during the attempt, after the push request); the restart reconciles with no duplicate effect.
- Architecture artifacts refreshed per AGENTS.md; findings filed as issues.

## 4. Explicit non-goals for M0–M1

- Cheap-first ladders, senior-assisted execution, classifiers, per-step routing.
- Automatic merge or deploy.
- Multiple concurrent lanes.
- New spec techniques beyond direct WorkSpec plus one clarification path (M3).
- Non-pytest runner adapters, except for a repository that is a named M2 target.
- Rewriting existing working components that already meet the contract.

## 5. Known empirical unknowns to instrument from day one

Record these in the ledger so E1 and M2 can answer them without new instrumentation:
- flake rate per repository;
- base drift between `mark_ready` and merge;
- human wait time per request type;
- tokens/time per failed versus solved attempt;
- reservation hit/miss;
- review findings and their dispositions.
