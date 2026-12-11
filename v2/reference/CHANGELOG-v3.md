# CHANGELOG v3 — Resolution of FEEDBACK-v2

**Date:** 2026-12-08
**Scope:** How each FEEDBACK-v2 item was resolved in `SPEC-v3.md`. Dispositions: **accepted**, **modified** (accepted with a stated change), **rejected**, **deferred** (kept as a gated experiment or later milestone).

## Summary

The feedback's direction — "simplify the machinery, not the adaptive behavior" — is accepted. Four changes carry most of v3:

1. The four P0 contracts (sticky obligations, no self-certification, proposal ≠ permission, bounded progress) are now invariants I11–I14 with 28 conformance fixtures.
2. Most mechanics for P0.2–P0.4 already exist in the owner's draft software-factory modules 01, 04, 05, 10 and 11. v3 **references them with a v0 profile** instead of restating or reinventing them (new finding; §3.2).
3. Specification technique selection is automatic by default, with reason codes and a bounded shadow period.
4. Every adaptive option (cheap-first, senior-assisted, classifier, specialist review, adaptive spec depth, per-step routing) has its own experiment; a negative result disables only that option for the affected task class.

Complexity was pushed back in three places: the nine pilot experiments are ordered and only two block a usable baseline; the classifier cascade defaults to a read-only probe rather than a classifier or a human; and reservations are defined as local accounting, not provider guarantees.

## Item-by-item disposition

| Feedback item | Disposition | SPEC-v3 section | Rationale |
|---|---|---|---|
| §2 Preserve v2 foundations (one authority, assurance separate from execution, playbooks, qualified configs, bounded recovery, break-even, independent verification, offline evaluation) | Accepted | §0, §2, §3 | All retained. Assurance and execution are now separated further into four explicit axes (intent, assurance, capability, resources). |
| §3 One `next_action` with internal stage policies | Accepted | §3.1, §4, §5, App. C | One pure authority; five small stage functions with rule tables. Recovery is a sub-table of development rather than a sixth problem. No routing service, agent or DSL. |
| §3 Evidence providers return observations, not authority | Accepted | §4 (`observations`), §11 | Observations can add obligations or pick a playbook; never lower a tier or approve. Fixture A24. |
| P0.1 Assurance not monotone | Accepted | §6.3, I11, A1–A5 | Obligation set (not just tier) is a persisted union per work item, with provenance; satisfaction is per candidate. |
| P0.1 Authorized reset without permanent tax | Modified | §6.4 | Two reset paths: approved re-scope with an explicit `HumanDecision`, and an opt-in `auto_reset_on_restore` rule for byte-identical restores of listed surface classes (default empty; never for protected paths or policy/verifier config). Obligations end with the work item. |
| P0.1 Renames, deletions, generated artifacts, lockfiles, policy/test config, unknown surfaces, missing facts | Accepted | §6.2 | Surface taxonomy covers old and new paths; `unknown` and `missing_fact` have defined handling; residual semantic risk stated, not claimed solved. |
| P0.2 Candidate must not control its own gates | Accepted | §6.1, §6.5, I12, A6–A8 | Policy read from factory config + approved base; verification plan pinned at WorkSpec approval (module 10 `VerificationStrategyV1`); candidate config changes judged under pinned plan and need protected-change approval. |
| P0.2 No new test platform in v0 | Accepted | §6.5, D4 | Reuses repository checks. New constraint: code work needs a `list_tests` capability to detect removed/skipped tests (owner decision D4). |
| P0.3 Proposal vs permission; binding; revalidation | Accepted | §7.1, I13 | `permit()` binds authorization, WorkSpec, base, candidate, policy generation and approvals; revalidates at launch and before effects. Mechanics referenced to modules 01 and 11. |
| P0.3 Approval lifecycle (deny, expiry, revocation, consumption) and repeated merge request | Accepted | §7.2, A17–A18 | `consumed` set in the same transaction as the effect intent; fixes v2's repeated human-merge request. |
| P0.3 Merge outcome unknown after interruption | Accepted | §7.3, A20–A21 | v0: factory never merges; it reconciles human merges by exact SHA. Later: destination-bound merge. GitHub's `sha` parameter verified to bind the PR head (409 on mismatch); base binding needs a merge queue or branch protection and is flagged to verify before M6. |
| P0.4 Stable action IDs, states, counters, budgets, terminal dispositions | Accepted | §4, §12.1, I14 | Deterministic `action_id`; action states incl. `unknown`/`reconciled`; per-work-item counters; every iteration decrements a counter or records defined progress. |
| P0.4 Failed attempt without candidate | Accepted | §12.2, A11 | Outcome with class; consumes rung counter; ladder advances only on capability. |
| P0.4 Selector may return no route | Accepted | §8.3, A26 | Denial → `blocked` or `wait`; never an attempt. |
| P0.4 Reserve mandatory review capacity before admission | Modified | §12.3, D1, A15–A16 | Accepted as local accounting (module 04). Challenged the implied guarantee: provider capacity cannot be reserved, so an unavailable reserved route at dispatch leads to an equivalent config or `wait`. Unknown windows are treated as unavailable by default. |
| §5 Restore adaptive specification routing; humans should not choose AI techniques | Accepted | §5.2 | Front door selects activities by rule table and shows reason codes. Depth increases mid-session with decisions carried forward. |
| §5 v0 compromise: shadow mode | Modified | §5.2, D3 | Shadow period bounded (default first 20 sessions or until E5 reports); overrides are E5 data. |
| §5 Verify upstream skill contracts | Accepted, with finding | §5.2 | Verified: `egm-lite` sets `disable-model-invocation: true` and halts for human commands; `grill-me`/`grill-with-docs` are user-invoked. Autonomous use requires versioned factory adapters; evaluated as local adaptations. |
| §5 Weak oracle early → oracle design, not terminal block | Accepted | §5.2 row 7, §9, A10 | Oracle design step, then human-assurance proposal; block only if neither succeeds. |
| §5 Separate resources per spec activity; no frontier default for whole session | Accepted | §5.2 | Interview mid, investigation cheap read-only, design/critique strong fresh-context, formalization deterministic + cheap. |
| §6 Evidence cascade with cheap typed classification | Modified | §11.1 | Cascade accepted. Default when rules abstain is a bounded read-only probe, not a classifier or a human; the classifier is a per-question flag enabled only after E3. |
| §6 Clef/Clairic as candidate adapters; inspect interfaces and data handling | Accepted (Clef), Deferred (Clairic) | §11.2–11.3, D2 | Clef inspected: typed `noul`/`choice`/`score` questions, bearer auth, Cloudflare Workers AI upstream, no stated data policy, no license, no abstention. Factory implements abstention by calibrated thresholds. Clairic not inspected. |
| §6 Typed response cannot lower assurance | Accepted | §11.2, A24 | — |
| §7.1 Separate assurance from competence; repository execution floor | Accepted | §0 axes, §8.1 | High assurance does not imply strong implementation; repositories may set surface floors. |
| §7.1 Small candidate set incl. balanced config | Modified | §8.2 | Balanced (mid) config added only if E2 shows a gap; avoids qualifying a third class without evidence. |
| §7.1 One open harness + native harnesses as default, not permanent | Accepted | §8.4, E6 | Hardcoded model defaults in existing adapters (ForgeCode Agent Router pins one Codex model) are not inherited. |
| §7.2 Senior reasoning, cheaper execution as explicit experimental option | Accepted | §8.2, E2b | Two variants tested: same-session (possible cache benefit, not guaranteed) and clean handoff. |
| §7.3 Failure attribution admits uncertainty; `unknown`/`mixed`; corrective action before more intelligence | Accepted | §5.4, A12–A14 | Added `verifier_misconfig`, `denied`, `quota` classes; one bounded `diagnose` for unknown; thresholds labeled heuristics. |
| §7.4 Oracle quality per acceptance criterion; independent authorship not sufficient | Accepted | §9, A9 | `OracleRecord` with method, provenance, validation, adequacy, limitations; aggregate rule defined; cheap-first only for classes with all-adequate oracles. |
| §8 Review selects coverage; specialists ≠ checklist; record scope and limitations | Accepted | §5.5, §10, A19, A22 | `general+checklist` recorded distinctly from a specialist kind; coverage gap row; dispute via executable evidence or human. |
| §8 Evaluate open-code-review, OhMyBug | Deferred | §10, E4 | Not inspected; candidates for E4. |
| §9 Keep simple break-even; clarify `p`, conditional fallback, unequal verification costs; quality before cost | Accepted | §14 | Generalized formula with conditional strong cost/success and acceptance probability; reduces to v2's rule under v2's assumptions (0.28 example retained). |
| §9 No universal exchange rate; report currencies separately | Accepted | §14, D6 | — |
| §10 Cheap-first result does not decide whether any routing is worth building | Accepted | §15.1 | Each option has its own experiment; negative results are class-scoped. |
| §10 Add weak-oracle, ambiguity and high-assurance cohorts | Accepted | §15.2 | Separate 10–15 task cohort through the baseline; no cheap-first eligibility from the strong-oracle cohort. |
| §10.1 Nine pilot experiments | Modified | §15.2, §16 | All nine kept, but ordered: only E0 and E1 block a usable baseline; E2/E3 next; E6–E8 only when a bottleneck appears. Challenge: running all nine is beyond one maintainer's near-term capacity. |
| §10.2 Fair comparison and ground-truth rules | Accepted | §15.3 | Added a default 30-day follow-up window for production proxies. |
| §10.2 Tripwires apply to every arm incl. always-strong | Accepted | §15.4 | A baseline tripwire is treated as a gate defect to fix before comparison continues. |
| §10.3 Per-step routing isolated | Accepted | §8.2, E8 | Research only, same API harness and pool, cache loss counted. |
| §11 Automatic merge: progressive, not permanent human gate | Accepted | §7.3, §16 M6, D5 | Concrete entry criteria proposed as default for D5. |
| §11 Binding resource: no universal ordering | Modified | D6 | A configurable default order is still needed for deterministic behavior; it is explicitly owner-configurable per period. |
| §11 Open harness, assurance ownership, spec front door, deterministic-only acceptance | Accepted | §8.4, §6.1, §5.2, §10 | Assurance ownership: factory minimum + approved base repository policy. Deterministic-only acceptance remains off in v0. |
| §11 Milestone order | Modified | §16 | Same order; M6 (narrow automatic merge) split from progressive autonomy so release risk is isolated. |
| §11 Check software-factory and ForgeCode for stronger contracts | Accepted, with finding | §3.2 | Modules 01/04/05/10/11 adopted as normative mechanics with a v0 profile. Module 07's "highest band first" rule is replaced by capability floor + playbook ladder (resolves the v1 conflict). ForgeCode is a harness-invocation and quota-check skill, reusable for adapters, not a router. |
| §12 Deliverables: goals, non-goals, v0 boundary, diagram, action interface, decision tables, axes, registry/playbook contracts, evaluation plan, fixtures | Accepted | §0–§17, App. A–C | All 13 required fixtures present (A1–A23 cover them), plus A24–A28. |
| Self-critique: avoid five engineered subsystems; keep rule-only and fixed-strong baselines | Accepted | §1.3, §3.1, §16 | Stage policies are functions in one module; v0 is rule-only and fixed-strong. |
| Self-critique: sticky assurance friction | Accepted | §6.4 | Scoped to one work item; two explicit reset paths. |

## Items rejected

None outright. Two recommendations were narrowed rather than rejected: provider-side "reservation" of review capacity (not achievable; replaced by local accounting plus `wait`), and asking the human whenever rules abstain (replaced by a read-only probe first; the feedback also argued against excessive interruptions).

## New findings that changed the design

- The owner's draft modules already specify `VerificationStrategyV1` with `test_roster_before`, `EffectIntent` with `unknown`/`reconciled` states, exact-revision `IssueAuthorization`, `HumanDecision`, fences and typed quota reservations. Reusing them removes most of the work P0.2–P0.4 would otherwise add.
- Upstream EGM Lite and the grill skills are human-triggered; automatic selection needs factory adapters.
- The Clef proxy has no stated data policy or license, which drives decision D2.
- GitHub's merge `sha` guard binds the PR head only; base binding needs a merge queue or branch protection.

## New assumptions introduced

- Each code repository can provide a test-listing command (`list_tests`); otherwise D4 applies.
- Default budgets (2 attempts per rung, 3 repairs, 1 diagnostic, 1 coverage retry, 3 human requests) and the "≥2 substantive edits" capability signal are untested starting values.
- The experiment budget estimate in §15.5 uses illustrative unit costs ($1–3 per strong run, $0.05–0.30 per cheap run); real figures come from E1.
- A 30-day follow-up window is adequate for the production defect proxy.

## Open owner decisions

D1 unknown quota handling · D2 classifier data policy · D3 shadow period · D4 repositories without test listing · D5 automatic merge criteria · D6 binding currency order · D7 implementation base. Each has a default in SPEC-v3 §17 that applies until the owner decides.

## Not done

No code, benchmark or runtime was executed. Research claims carried from v2 were checked on 2026-12-07; for v3 only claims that changed a design choice were re-checked (EGM Lite, Matt Pocock skills, Clef, GitHub merge API, software-factory modules, ForgeCode). Pages for software-factory modules were read from a repository clone because GitHub page fetches were rate-limited.
