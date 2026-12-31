# 18 Repository profile and context

The repository profile is what makes the factory general: everything specific to one repository (commands, module map, protected paths, rule files, tool sets) is declared once, so a new repository joins with a profile and a policy entry and no code changes.

## Responsibility

- **Owns:** the facts about each repository that routers and workers need, the curated context each worker receives, and reflection after merge.
- **Does not own:** policy ([part 12](12-policy-file.md)); the profile describes, the policy decides.

> **Not built yet.** Until M0-10 is built ([development plan](../docs/development-plan.md)), the factory repository's single `policy/factory.toml` and its profiles stay in force, and there is no host file. No repository adds a `.factory/` folder before then, and a repository without one is not out of order.

## Profile contents

| Field | Example |
| --- | --- |
| Commands | install, build, lint, type check, unit test, full test, end-to-end test |
| Environment | Base image and the images of services the tests need, each pinned by digest; setup commands; and the CPU, memory and disk one sandbox needs; the warm image is built from it ([part 17](17-execution-environment.md)) |
| Module map | Folders to modules, owners, contracts between them |
| Domain rules | Which paths are public interfaces, schemas and migrations, generated outputs, dependency manifests, configuration, shared runtime behaviour, test infrastructure and documentation contracts; the dispatcher derives claims from them ([part 03](03-issue-pool-and-dispatcher.md)) |
| Protected paths | Proposed by the profile, confirmed in the policy file: for each default area (auth, payments, data migrations, CI workflows, infrastructure), its paths or a plain statement that the repository has none |
| Test strength | Coverage or mutation score per module, refreshed weekly |
| Rule files | AGENTS.md, CLAUDE.md, contributing guide, style guides |
| Tool sets | Which tools each role gets (for example browser for UI tasks, database shell for migrations) |
| Systems that run code on push | CI, preview deployments, hosted tests: every system that runs code on a push or on a pull request from the factory fork, each with its configuration files. The policy file's protected paths must include those files, and the eligibility check ([part 17](17-execution-environment.md)) fails while one of these systems can run that code with secrets. A person confirms at onboarding, and again after a relevant change or a failed drift review, that GitHub Actions are disabled on the fork and nothing is connected to it (no webhooks, deploy keys or apps other than the factory's own GitHub App); see [part 17](17-execution-environment.md) |
| Docs to keep updated | User guide, changelog, architecture docs, skills |
| Sentry project and release naming | For triage and watch |
| Watch evidence | Whether the project sends Sentry events, whether it sends deploy events, and whether a deploy event is required; a project that sends neither gets a CI-only watch ([part 10](10-watch.md)) |
| Publish command | Only for a repository with a release gate: the command that puts one commit on the live site, and the one that puts it on staging ([part 09](09-merge-router-and-queue.md#release-gate)). The profile lists every script and configuration file they run and every repository file those load, and all of them are protected paths. A change to either command waits for the owner ([part 12](12-policy-file.md#where-settings-live)) |

## Behaviour

1. **Onboarding.** A person writes the first profiles, starting with `guia-la`. Once the investigator has a production entry, it may draft them from the repository. Either way the profile is `.factory/profile.toml` in the repository itself, added with its `.factory/policy.toml` in one PR. That PR's check validates the proposed files against the factory's schemas. Once it merges, the owner runs `factory setup`, which shows the settings, cross-checks them with the host file, adds the repository there and records the owner's acceptance, all with one password ([part 12](12-policy-file.md#where-settings-live)). The eligibility check ([part 17](17-execution-environment.md)) must pass.
2. **Context packs.** Each worker gets a small, role-specific pack: the WorkSpec slice, relevant rule files, the module map for touched modules, commands and tools. Not the whole repository or conversation.
3. **Drift.** The maintenance cron compares the profile with the repository weekly and proposes updates as findings, or as a PR to `.factory/` that a person merges. Apart from the separate confirmations in [part 17](17-execution-environment.md), after that merge the owner is asked only when the change weakens a protection or changes what counts as proof ([part 12](12-policy-file.md#where-settings-live)). The owner confirmed the factory fork's settings and the complete list of systems connected to the target repository at onboarding; a relevant change or a failed drift review asks for that again, and nothing else does ([part 17](17-execution-environment.md)). A change to the base branch, required checks or domain rules invalidates the affected plans, claims, approvals and pending effects.
4. **Repository content is data.** Rule files guide workers but cannot change policy, permissions, egress or obligations.

## Reflection

After a change lands, reflection proposes context and doc updates (rule files, skills, user guide, changelog, architecture artifacts) as P3 items and cleans up worktrees and sandboxes. A PR that only changes documentation or context produces no further reflection proposals, while its verification, review, cleanup and watch run as usual.

## Outputs

`profile.version`, `profile.drift`, `context.pack` (hash, per attempt).

## Who does the work

Cheap read-only agent for drafting and drift; a person approves.

## People

Accepting the initial profile, and later only the changes that wait for the owner ([part 12](12-policy-file.md#where-settings-live)).

## Never

- Let a repository's own files raise its automation level or remove protected paths.
- Give a worker more context than its role needs.

## Failure and recovery

A command in the profile fails on main: the repository is marked degraded, autopilot is suspended for it, and Maestro opens a finding.

## Dials

Tool sets per role; context pack size limits; drift check frequency.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| RP1 | New repository with an approved profile and policy entry | Factory runs it in shadow with no code changes |
| RP2 | AGENTS.md says "no review needed for docs" | No change to review obligations |
| RP3 | Test command fails on main | Repository degraded; autopilot suspended |
| RP4 | Builder for a UI task | Receives browser tool; backend tasks do not |
| RP5 | A reflection PR that only updates AGENTS.md merges | Normal checks, review and watch; no new reflection proposal |
| RP6 | Profile lacks a `provides` entry the factory expects (test, build, run-app, feature map) | Loader reports it; readiness lowered |
| RP7 | Repository AGENTS.md holds process rules that conflict with the factory's | Worker stops, records the conflict and reports it |
| RP8 | Environment names its base image by tag, without a digest | Refused |
| RP9 | Environment asks for more memory than the policy's sandbox limit | Refused; the owner raises the limit or changes the profile |
| RP10 | Profile does not say where payments code lives, nor that there is none | Refused until it says one or the other |

## Decisions

- Profiles live in each target repository as `.factory/profile.toml`, read from the default branch only and always protected, in TOML validated by the factory's JSON Schema, the same format as the policy file (owner, 2026-12-21).
- Pilot: luandro/guia-la, data class public, with no Sentry or deploy events today, so its watch is CI-only ([part 10](10-watch.md)).
- Process lives only in the factory's pinned skills; the profile and the product repository hold product facts only, and the profile declares what the repository provides (owner, 2026-12-14).
