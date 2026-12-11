# Reconciling v1 (this repository) with v2 (Software Factory Specs)

This repository's `spec.md`, `GOALS.md`, `GLOSSARY.md` and `specs/*.html` were **v1** (2 December 2026) until the 10 December settlement; `spec.md`, `GOALS.md` and `GLOSSARY.md` are now v3. The **v2** specification is the [Software Factory Specs](https://claude.ai/artifact/9RLW3A2M8D7nRXHRtwGTUW) doc: an Overview plus 19 part specs, written 7–10 December 2026 after an independent architecture review and a full set of owner decisions.

Both describe the same factory and share most principles. They differ in the places below. **Status: resolved on 10 December 2026.** Every row below was settled by the owner, and the result is the authoritative v3 [`spec.md`](../spec.md). This file stays as the record of why.

## Shared ground (no conflict)

- One host, one writer: SQLite authority for every transition, intent and recovery.
- Cheapest qualified model first; escalate, never downgrade; work waits rather than dropping the floor.
- Workers hold no host credentials and never push, merge or deploy.
- Worker success is not acceptance; the control plane verifies the exact candidate; evidence binds to the exact commit.
- Ambiguous external effects stay unresolved until reconciled against the destination.
- Evals gate which model may play which role (v1 "eval map", v2 registry promotion and shadow evaluation).
- Quota from `codexbar`; free routes from `free-models`; EGM for spec creation.
- Dashboard served on loopback or Tailscale only.

## Differences to settle

| # | Topic | v1 (this repo) | v2 (Specs doc) | Suggested resolution |
| --- | --- | --- | --- | --- |
| 1 | Classification | clairic extracts fields; clef decides size S/M/L, tier, risk | Rule tables decide type and priority (P0–P3, evidence-based); a cheap model only proposes when no rule matches | Keep v2 rules as the authority; use clairic and clef as the cheap fact-gathering and fallback adapters. Size S/M/L becomes a planner input. |
| 2 | Parallel lanes | Non-goal inside one repository | One lane per task, no cap; limited by quota, host capacity and file claims (owner decision) | v2. Lanes arrive in milestone M4, so v1's simplicity holds until then. |
| 3 | Merge policy | Auto-merge by default for all sizes; human only in extreme cases | Automation per type and repository: maintenance, reproduced bugs and dependency patches on autopilot after 4 weeks in shadow; features, vulnerabilities and protected paths need the owner; GitHub native merge queue | v2 (owner decisions). |
| 4 | Human gates | Only feature ideas and specs | Also UI QA, protected-area merges, promoting models to roles tests cannot check, Maestro's last rung | v2. Both keep humans out of routine turns. |
| 5 | Review | Named ladder by risk: open-code-review → sol → opus → fable → astra → OhMyBug | Rules R1–R6: general reviewer, specialist for protected areas, different model family, findings settled by failing tests, advice filed as P3 issues | Combine: v2 rules decide who must review; v1's ladder is the ordered list of reviewers those rules draw from. |
| 6 | Repair limit | One repair pass, then escalate or park | Up to 3 repairs per task, then Maestro | Settle in planning; v2 is the current owner default. |
| 7 | Stuck work | Park and wait for the right model | Maestro watchdog with a 6-rung ladder (retry, reroute, diagnose, change approach, re-plan, call owner) and checkpoint resume | v2 (owner decisions). |
| 8 | Post-merge | Effects reconcile the merge; reflection proposes doc and context updates | 24-hour watch from deploy, incident linking, automatic revert for autopilot types | Keep both: add v1's **reflection** step to v2's merge and watch. |
| 9 | Budgets | codexbar headroom | Plan windows via CodexBar, 30% reserve for evidence-based urgent work, end-of-window soak, target 100% use | v2 refines v1; same tool. |
| 10 | Control-plane technology | Rust-first; executable module `harness-manager`; shared state `~/.software-factory` | Not fixed; earlier prototypes in Python (`transistir/factory-runtime`) | **Open: decide in planning.** |
| 11 | Safety protocol depth | Defers permits, fences, epochs, outbox and replay until a failure justifies them | Permits rechecked before every effect, fences, factory-owned fork for candidates (from SPEC-v3.2) | Settle in planning. Suggested: the factory fork and recheck-before-effect from day one; defer the outbox and replay as v1 says. |
| 12 | Priority and security | No priority levels; no separate security track | P0–P3 with plain-language meanings; security split into incident, private vulnerability and dependency patch | v2. |
| 13 | Data rules for models | Free routes used by default | Per-provider data classes, trains-on-inputs and retention, all configurable | v2. |
| 14 | Messaging | Dashboard and human queue | Swappable channel adapters (Telegram first), per-person routing, roles, one daily digest | v2 adds; v1's human-queue screen stays. |
| 15 | Visualizations | Generated architecture map (`architecture/model.json`) plus dashboard | Static Kanban and a zoomable, animated factory map from ledger state files | Keep v1's model-driven generator idea for the map's structure. |

## Result

1. `spec.md` is v3 and authoritative; `architecture/model.json` and the generated map are updated.
2. The v1 HTML module specs remain the detailed contracts where `spec.md` maps them; where they conflict, `spec.md` wins.
3. `GOALS.md` and `GLOSSARY.md` carry the v3 terms and goals.

## Decisions taken (10 December 2026)

The merged result will be **v3**: v1 (`spec.md`) + v2 (Software Factory Specs) + the routing line (SPEC v3–v3.2) folded in.

| # | Topic | Decision |
| --- | --- | --- |
| 2, 3, 4, 7, 9, 12, 13, 14 | Lanes, merge, human gates, Maestro, budgets, priority and security, data rules, messaging | v2, as already decided by the owner |
| 5 | Review | v2 rules decide who must review; v1's ladder (open-code-review, sol, opus, fable, astra, OhMyBug) is the ordered pool they draw from |
| 6 | Repair limit | Up to 3 repairs per task, then Maestro |
| 8 | Post-merge | Keep v1's reflection step alongside v2's 24-hour watch |
| 10 | Control plane | Rust-first, as v1 planned (`harness-manager`); Python prototypes are reference (updated 11 Dec: existing Python stays as adapters behind the Rust control plane; see `spec.md` Reuse) |
| 15 | Visualizations | Factory map structure generated from `architecture/model.json` |
| 1 | Classification | Hybrid: clairic and clef gather facts and answer narrow questions; written rules decide type, priority and size; low confidence moves work up, never down |
| 11 | Safety protocol depth | Staged with releases: worker isolation at the first launch, factory fork and effect log at the first push, recheck before effects when merges automate, fences with parallel lanes, outbox only if a failure shows the need |
