# CHANGELOG v3.2 (from SPEC v3.1)

**Date:** 2026-12-09
**Nature:** corrective; architecture unchanged. Every change traces to a finding in `REVIEW-v3.1.md`.

## Changed sections

| Section | Change | Finding | Fixtures |
|---|---|---|---|
| Header | Status, pinned source revisions, companions | — | — |
| §1.3 v0 boundary | Execution slot held only by live operations (`permitted`/`dispatched`/`running`/`unknown`) | P1-7 | A64 |
| §3.2 | Running-factory reuse matrix (ledger, boundary, TDD evidence gate, dispatch policy, quota state, judge seam, router shadow, PR skills) with gaps; "Clef classifier proxy" naming | P1-8 | — |
| §4 Snapshot | `evaluated_at` logical clock; `recovery_seq` | P2, P1-1 | A66, A57 |
| §4 Rules | `operation_id` includes rung, `recovery_seq`, input ref; time read only from `evaluated_at` | P1-1, P2 | A57, A66 |
| §5.4 Recovery | New class `baseline_unhealthy` | P1-4 | A60 |
| §6.1 | Repository policy = union of pinned and current trusted base policy | P2 | A65 |
| §6.2 Surfaces | New classes `verifier_influencing` and `test_framework_reference` | P1-5 | A62 |
| §6.5 | Replaced the "cannot forge" promise with an explicit threat-model limit, trusted parsing and post-run tree diff | P1-5 | A62 |
| §6.6 (new) | Baseline health run, quarantine list in trusted policy, paired flake reruns | P1-4 | A60–A61 |
| §7.1 | Push row requires §7.5 revalidation before every push | P0-1 | A54–A56 |
| §7.3 | v0 reconciliation outcome table; `post_merge_verify`; acceptance outcomes | P1-6 | A43, A63 |
| §7.5 (new) | Repository-side execution boundary: fork default, eligibility check, workflow edits held, least-privilege factory credential | P0-1 | A54–A56 |
| §8.3 step 2 | Factory-side allotments (`upper_bound`) make windows reservable | P1-3 | A16, A59 |
| §11.2 | Existing `judge.py` seam is the only classifier entry; D2 applies to it | P1-8 | — |
| §12.1 | Intake/spec counters (`probes_left`, `spec_activity_runs_left`, `critique_rounds_left`); budget checks in every phase | P1-2 | A58 |
| §15.2 | Holdout excludes bootstrap/tuning tasks; operational definition of "accepted" | P2 | — |
| §16 | M0 and M1 criteria reference reuse, eligibility and new fixtures | P0-1, P1-8 | — |
| §17 | D1 revised; D7 concretized; D8 (J1 transition) and D9 (push destination) added | P1-3, P1-8, P0-1 | — |
| §18 | GitHub Actions source; running-factory sources | — | — |
| App. A | A16 revised; A54–A66 added | all | — |
| App. C | `budget_guard` before intake/spec; `scope_guard` separate | P1-2 | A58 |
| App. E (new) | v3.2 revision record | — | — |

## Unchanged

Goals, invariants I1–I14, the four axes, the stage tables (apart from the recovery row), the review contract, oracle rules, registry and promotion, economics, the experiment list and milestone order.

## Decisions for the owner

- **New:** D8 (J1 free-roster transition) and D9 (candidate push destination).
- **Revised:** D1 (factory-side allotments) and D7 (extend the running Python factory).
- **Unchanged:** D2–D6.
