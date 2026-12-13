# M2-18 Simulated user
Labels: milestone:M2, part:07, size:M

## Part

Proposed for [part 07](../../spec/07-build-loop-and-checks.md), Build loop and checks, and [part 08](../../spec/08-review-loop.md). The item is defined in [spec/milestones.md](../../spec/milestones.md): a Playwright driver that walks the changed flows and produces the proof-of-work bundle; adopted only if the owner approves it.

## Goal

This PR delivers the simulated user if the owner adopts it; it is proposed, not adopted, and needs a spec PR first. A Playwright driver starts the Expo web build of `luandro/guia-la` and walks every flow the change touches. It records a video, screenshots at 390 px width, a Playwright trace and console errors, and lists them in a manifest with content hashes: the proof-of-work bundle. The bundle is stored by reference and linked from the PR and the Kanban card.

## Acceptance fixtures

- needs fixture: a UI change produces a bundle whose manifest hashes match its files.
- needs fixture: a failed flow or a console error is reported in the bundle.

## Dependencies

M2-06, M2-07

## Declared files

All in `transistir/factory-runtime`.

- `simulated-user/package.json` and `simulated-user/src/driver.ts`: the Playwright driver
- `simulated-user/src/flows.ts`: the flows to walk, from the profile's feature map and the spec
- `simulated-user/src/bundle.ts`: video, screenshots, trace, console errors and the manifest with content hashes
- `crates/verifier/src/bundle.rs`: check the manifest, store the bundle by reference, link it from the PR and the Kanban card
- `profiles/guia-la.toml`: the feature map
- `crates/conformance/tests/part07_build.rs`: the tests for the new fixtures

## Out of scope

- Making a failed flow, a console error or a missing bundle block review: that needs the spec PR to part 07 and part 08 first (remaining question 2).
- The owner's QA checklist on UI changes until then: E3-02.

## Size

M: under 400 changed lines. One driver, one bundle writer and one small verifier module. It stays out entirely if the owner defers it.
