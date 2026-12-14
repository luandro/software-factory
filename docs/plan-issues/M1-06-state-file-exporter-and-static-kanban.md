# M1-06 State-file exporter and static Kanban
Labels: milestone:M1, part:19, size:M

## Part

[Part 19](../../spec/19-visualizations.md), Visualizations: State files and View 1 (Kanban), with the staleness banner from Failure and recovery. The export step is Behaviour 4 of [part 11](../../spec/11-ledger.md).

## Goal

This PR delivers the atomic state-file exporter and the static Kanban, moving the `export_json` role of `work_ledger.py` into Rust. After every change the ledger writes the five state files to a temporary file and renames it, with security-class items redacted. The Kanban is a static page generated from those files: phone first, no server logic, no write actions. Both pages escape every title and show a banner when the export is stale. Each Kanban card also shows the job's estimated token cost (from every model call recorded for it, priced from the model registry, whether or not a plan quota paid for it) and its wall-clock minutes so far; `stats.json` totals both per station and per day. The owner adopted this on 2026-12-14 so expensive steps and models can be compared from the first shadow runs.

## Acceptance fixtures

- `VZ1`: Kanban and map show it within one export cycle
- `VZ2`: Shown redacted in both views
- `VZ5`: Banner shows the data is 5 minutes old
- `VZ6`: Fully usable: vertical map, bottom sheet, readable Kanban
- `VZ7`: Shown as text in both views
- `VZ8`: Identical to the last export at that sequence
- needs fixture: a job with recorded model calls shows its estimated cost and minutes on its card, and `stats.json` totals match the ledger.

## Dependencies

M0-01, M1-04

## Declared files

All in `transistir/factory-runtime`.

- `crates/ledger/src/export.rs`: atomic export, redaction of security-class items, rebuild at a given sequence
- `crates/ledger/src/stats.rs`: the per-station and per-window numbers in `stats.json`, including estimated cost and minutes per job
- `crates/web/Cargo.toml` and `crates/web/src/lib.rs`: the static site generator the control plane runs on each export
- `web/kanban/index.html` and `web/kanban/app.ts`: the Kanban page, its filters and its escaping
- `web/map/index.html` and `web/map/app.ts`: the map page's first static render and the staleness banner
- `docs/factory-diagram.html`: replaced by the two pages above
- `crates/conformance/tests/part19_views.rs`: the fixture tests

## Out of scope

- Zoom, animation and journey replay on the map, and its rule-row match counts: E4-06 (`VZ3`, `VZ4`).
- `factory ui` and the other operator verbs: M1-07.

## Size

M: under 400 changed lines. One exporter module, one small generator, two static pages and six fixture tests.
