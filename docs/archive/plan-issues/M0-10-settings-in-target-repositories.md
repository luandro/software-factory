# M0-10 Settings in target repositories
Labels: milestone:M0, part:12, size:M

## Part

[Part 12](../../../spec/12-policy-file.md), Policy file: Where settings live and the Configuration contract. Profiles follow [part 18](../../../spec/18-repository-profile-and-context.md); people routing follows [part 15](../../../spec/15-human-channel.md).

## Goal

This PR makes the factory repository name no target repository (owner, 2026-12-21). Each target repository keeps its own settings in `.factory/`: `profile.toml` with its facts and `policy.toml` with its policy entry, starting with `luandro/guia-la`, whose profile, policy entry, warm-image recipe and image check move there from `transistir/factory-runtime`. The factory repository keeps the code, schemas, roles, eval suites, scorers, the registry and the factory-wide default dials. What one deployment decides or what is personal goes in the host file on the factory machine: the repositories it works on with their automation ceilings, people routing and provider accounts.

The loader reads a target's `.factory/` at the tip of the default branch, never at a task's base commit, and checks it with the factory revision and the host file as one set. `.factory/**` is a protected path in every repository whatever its profile says, so a candidate that touches it is refused. The owner accepts a repository's settings once, in `factory setup`. After that a merged change applies by itself, except one that weakens a protection or changes what counts as proof: the accepted value stays in force, work goes on, and the owner accepts it with `factory confirm settings` and a password. The recheck before every external effect reads the host file and `.factory/` again. Every decision records the factory revision, the host file's hash and the target's settings commit. The effective automation level is the lowest of the repository's request, the host's ceiling and the factory-wide ceiling, and the lowest autopilot diff limit wins. Only the host file says whose labels count. Code that serves one kind of repository is named for that kind, never for a target: the runner adapter is `runners/vitest/` (M2-06), and a profile names the runner it uses. The factory's tests use a neutral fixture repository, and its CI builds no target's image; a check the factory publishes validates `.factory/` in a target's own CI.

## Acceptance fixtures

- `PO9`: Refused as a protected change; the factory's own settings proposals go in a separate PR for the owner
- `PO10`: No effect: settings are read from the tip of the default branch
- `PO11`: Ineligible; the owner is asked once, with the settings shown
- `PO12`: The host's ceiling applies; the decision records the value of every level
- `PO13`: Internal applies; work goes only to providers allowed for internal
- `PO14`: The new path applies at the next decision; the accepted test command stays in force, work goes on, and the owner gets one request in the digest
- `PO15`: No effect: the default branch's settings apply to every task of the plan
- `PO16`: Manual applies and the type never enters shadow; the decision records the value of every level
- `PO17`: 100 applies; the decision records the value of every level
- `PO18`: Refused as an unknown key; the accepted settings stay in force
- `PO19`: Refused; the change keeps waiting
- `PO20`: The new recipe does not run; the accepted image stays in use until the owner accepts
- `PO21`: The path stays protected and the removal waits for the owner
- `PO22`: The watch keeps requiring the evidence in force; the change waits for the owner
- `EX22`: Merge refused at the recheck; the change waits for the owner's approval
- `EX23`: Push refused; nothing more is sent for that repository
- `EX24`: The push goes ahead
- `RP1`: Factory runs it in shadow with no code changes (re-checked: guia-la's run needs no file about guia-la in the factory repository)

## Dependencies

M0-03, M0-04, M0-05

## Declared files

In `luandro/guia-la`:

- `.factory/profile.toml`, `.factory/policy.toml`: moved from `profiles/guia-la.toml` and the guia-la entry of `policy/factory.toml`, which M0-04 created in the factory repository
- `.factory/Dockerfile`, `.factory/check.sh`: the warm-image recipe and its check
In `transistir/factory-runtime`:

- `crates/policy/src/settings.rs`: loads a target's `.factory/` at the tip of its default branch, the host file and the defaults as one set; adds `.factory/**` to every repository's protected paths; applies the lowest automation ceiling and diff limit and the host's data-class minimum; splits a change into what applies and what waits, and keeps the value in force of what waits
- `crates/runtime/src/permit.rs`: rechecks the host file and the target's settings before every external effect
- `crates/ledger/src/event.rs`: every decision records the factory revision, the target's settings commit, the hash of the settings in force, the host file's hash and the host values it used, never contacts or quiet hours
- `crates/factory-cli/src/main.rs`: reads the host file; `factory doctor` fails when anyone but root can write it; `factory setup <repo>` shows and checks a target's `.factory/`, records the owner's acceptance and builds its image; `factory confirm settings <repo>` accepts what waits, with the owner's password
- `deploy/host.example.toml`: the host file's shape, with no real repository in it
- `tests/fixtures/sample-target/`: the neutral fixture repository with its own `.factory/`; tests stop reading guia-la's files
- `.github/workflows/ci.yml`: no target image job; publishes the `.factory/` check for targets' CI

## Out of scope

- Opening settings PRs from the factory (profile drift, policy evidence): the M1 and later issues that propose them.
- Runners other than Vitest: M2-06 and later.

## Size

M: mostly moves; the new code is the settings loader, the protected `.factory/` path, the host ceiling, the owner's acceptance, the recheck and the recorded set.