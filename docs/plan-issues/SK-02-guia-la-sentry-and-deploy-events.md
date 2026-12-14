# SK-02 guia-la sends Sentry and deployment events
Labels: milestone:SK, part:10, size:S

## Part

[Part 01](../../spec/01-intake-and-sources.md) (Sentry intake) and [part 10](../../spec/10-watch.md) (watch). Tracked in the target repository as luandro/guia-la#88. This was an owner decision on 2026-12-10, and it runs in parallel with the skeleton.

## Goal

guia-la reports errors to Sentry and records a GitHub deployment event for each deploy. M1 Sentry intake and the M4 watch then read real signals instead of recorded payloads. Until this lands, the watch anchors at merge time, and recorded payloads test the P1 rules.

## Acceptance fixtures

- needs fixture: an error thrown in the guia-la web build appears in Sentry with the release and commit.
- needs fixture: a deploy of guia-la creates a GitHub deployment with its commit and environment.

## Dependencies

None. This work happens in `luandro/guia-la`, not in the factory.

## Declared files

All in `luandro/guia-la`, as listed in luandro/guia-la#88.

## Out of scope

- Factory-side Sentry intake (M1-01) and the watch (E4-04).

## Size

S.
