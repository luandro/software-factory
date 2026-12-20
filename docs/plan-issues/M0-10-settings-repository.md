# M0-10 Settings repository
Labels: milestone:M0, part:12, size:M

## Part

[Part 12](../../spec/12-policy-file.md), Policy file: Settings repository and the Configuration contract. Profiles follow [part 18](../../spec/18-repository-profile-and-context.md); the registry and people routing follow [parts 13](../../spec/13-model-registry-and-provider-cron.md) and [15](../../spec/15-human-channel.md).

## Goal

This PR splits what one deployment decides from what every deployment shares (owner, 2026-12-20). A new private repository, `transistir/factory-settings`, holds the policy file, the registry, people routing and one folder per target repository (`targets/<owner>/<repo>/`) with its profile, warm-image recipe and image check, starting with `luandro/guia-la`. `transistir/factory-runtime` keeps the code, the schemas, role definitions, eval suites and scorers, and names no target repository: its tests use a neutral fixture repository instead of guia-la, and its CI builds no target's image. Code that serves one kind of repository is named for that kind, never for a target: the runner adapter is `runners/vitest/` (M2-06), and a profile names the runner it uses. The settings repository's own CI validates every commit against the factory's schemas and builds and checks each target's image.

The settings repository names the factory revision it runs with in `factory.lock`; its CI validates every PR against that revision, and upgrading the factory is a settings PR that moves the lock. The factory loads settings from a path given on the command line, at one commit, and refuses a commit whose lock names another revision than the one running. It validates the whole commit before loading it, refuses a profile whose repository is the settings repository, and records the settings commit with the policy version on every decision. The host setup script sets up the host from the factory repository and each target from the settings repository. The factory's credential for the settings repository can read it and open pull requests into it from the factory's fork of it, with no write access to its contents, so it can propose a change but never push or merge one; the default branch requires a person's review. Only the control plane holds it.

## Acceptance fixtures

- `PO9`: Refused; the old commit stays
- `PO10`: Records the new commit and its factory revision; replay of an older decision uses the pair it recorded
- `PO11`: Refused; the old pair stays until the host runs the locked revision
- `RP1`: Factory runs it in shadow with no code changes (re-checked: guia-la's run needs no file in the factory repository)

## Dependencies

M0-03, M0-04

## Declared files

In `transistir/factory-settings` (new):

- `policy/factory.toml`: moved from the factory repository. `registry.toml` and `people.toml` do not exist yet; M1-05 and the people-routing issue create them here
- `targets/luandro/guia-la/profile.toml`, `Dockerfile`, `check.sh`, `run.example.toml`: moved from the factory repository
- `factory.lock`: the factory revision these settings run with
- `.github/workflows/validate.yml`: schema and contract check of every commit against the locked factory revision; build and check of each target's image

In `transistir/factory-runtime`:

- `crates/policy/src/settings.rs`: loads a settings checkout at one commit, validates it whole, refuses a profile for the settings repository
- `crates/ledger/src/event.rs`: every decision records the settings commit
- `crates/factory-cli/src/main.rs`: `--settings <path>` on every command
- `tests/fixtures/sample-target/`: the neutral fixture repository and its profile; tests stop reading guia-la's files
- `deploy/setup-host.sh`: host from this repository, targets from the settings checkout
- `.github/workflows/ci.yml`: no target image job

## Out of scope

- Opening PRs to the settings repository from the factory (policy evidence, profile drift): M1 and later issues that propose them.
- Runners other than Vitest: M2-06.

## Size

M: mostly moves; the new code is the settings loader, the recorded commit and the neutral fixture.
