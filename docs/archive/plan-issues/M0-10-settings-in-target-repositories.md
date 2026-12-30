# M0-10 Settings in target repositories
Labels: milestone:M0, part:12, size:M

## Part

[Part 12](../../spec/12-policy-file.md), Policy file: Where settings live and the Configuration contract. Profiles follow [part 18](../../spec/18-repository-profile-and-context.md); people routing follows [part 15](../../spec/15-human-channel.md).

## Goal

This PR makes the factory repository name no target repository (owner, 2026-12-21). Each target repository keeps its own settings in `.factory/`: `profile.toml` with its facts and `policy.toml` with its policy entry, starting with `luandro/guia-la`, whose profile, policy entry, warm-image recipe and image check move there from `transistir/factory-runtime`. The factory repository keeps the code, schemas, roles, eval suites, scorers, the registry and the factory-wide default dials. What one deployment decides or what is personal goes in the host file on the factory machine: the repositories it works on with their automation ceilings, people routing and provider accounts.

The loader reads a target's `.factory/` at the tip of the default branch, never at a task's base commit, and checks it with the factory revision and the host file as one set. `.factory/**` is a protected path in every repository whatever its profile says, so a candidate that touches it is refused. The eligibility check needs the owner's confirmation that a CODEOWNERS rule with code-owner review covers `.factory/`. Every decision records the factory revision, the host file's hash and the target's settings commit. The effective automation level is the lowest of the repository's request, the host's ceiling and the factory-wide ceiling. Code that serves one kind of repository is named for that kind, never for a target: the runner adapter is `runners/vitest/` (M2-06), and a profile names the runner it uses. The factory's tests use a neutral fixture repository, and its CI builds no target's image; a check the factory publishes validates `.factory/` in a target's own CI.

## Acceptance fixtures

- `PO9`: Refused as a protected change; the factory's own settings proposals go in a separate PR for the owner
- `PO10`: No effect: settings are read from the tip of the default branch
- `PO11`: Ineligible; the owner is told what to set and confirm
- `PO12`: The host's ceiling applies; the decision records the value of every level
- `PO13`: Internal applies; work goes only to providers allowed for internal
- `PO14`: Ineligible until the owner confirms again
- `PO15`: No effect: the default branch's settings apply to every task of the plan
- `PO16`: Manual applies and the type never enters shadow; the decision records the value of every level
- `RP1`: Factory runs it in shadow with no code changes (re-checked: guia-la's run needs no file about guia-la in the factory repository)

## Dependencies

M0-03, M0-04

## Declared files

In `luandro/guia-la` (a PR the owner reviews):

- `.factory/profile.toml`, `.factory/policy.toml`: moved from `profiles/guia-la.toml` and the guia-la entry of `policy/factory.toml`, which M0-04 created in the factory repository
- `.factory/Dockerfile`, `.factory/check.sh`: the warm-image recipe and its check
- `.github/CODEOWNERS`: the owner reviews every change to `.factory/` and to the CODEOWNERS file itself

In `transistir/factory-runtime`:

- `crates/policy/src/settings.rs`: loads a target's `.factory/` at the tip of its default branch, the host file and the defaults as one set; adds `.factory/**` to every repository's protected paths; applies the lowest automation ceiling and the host's data-class minimum; voids the owner's confirmation when a file in any CODEOWNERS location changes
- `crates/ledger/src/event.rs`: every decision records the factory revision, the target's settings commit, the host file's hash and the host values it used, never contacts or quiet hours
- `crates/factory-cli/src/main.rs`: reads the host file; `factory doctor` fails when anyone but root can write it; `factory setup <repo>` checks a target's `.factory/` and builds its image
- `deploy/host.example.toml`: the host file's shape, with no real repository in it
- `tests/fixtures/sample-target/`: the neutral fixture repository with its own `.factory/`; tests stop reading guia-la's files
- `.github/workflows/ci.yml`: no target image job; publishes the `.factory/` check for targets' CI

## Out of scope

- Opening settings PRs from the factory (profile drift, policy evidence): the M1 and later issues that propose them.
- Runners other than Vitest: M2-06 and later.

## Size

M: mostly moves; the new code is the settings loader, the protected `.factory/` path, the host ceiling and the recorded set.