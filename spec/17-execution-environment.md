# 17 Execution environment

The execution environment runs every worker in an isolated sandbox with no push rights and no secrets, and lets only the control plane cause external effects, each through a one-time permit that is rechecked right before it happens, from the first external effect onwards.

## Responsibility

- **Owns:** sandboxes and warm images, the verifier sandbox, the factory fork, the permit gate, credential brokering, network allowlists, and the repository eligibility check.
- **Does not own:** choosing what to run (routers) or which model (registry).

## Components

| Component | Role |
| --- | --- |
| Worker sandbox | One fresh sandbox per attempt, started from the repository's warm image, with the task branch checked out, a curated tool set, no secrets and no direct network. Egress goes only through the broker and its proxy: model calls through the credential broker, package registries through the proxy |
| Warm image | Per repository: dependencies installed, caches primed, rebuilt nightly and on lockfile change |
| Verifier sandbox | A separate sandbox that runs the pinned plan on the exact candidate; read-only access to the candidate; the same network rule as workers |
| Factory fork | Where candidates, checkpoints (`factory/wip/*`) and PR branches are pushed; CI on fork PRs gets no repository secrets |
| Permit gate | Turns a proposed action into a one-time permit after checking authority, revisions, budget and fences |
| Credential broker | Holds provider and GitHub credentials; workers call models only through it and never see keys or reach a model endpoint directly |

## Permit gate

1. Check the action is the current decision and the task is dispatchable.
2. Check action-specific authority and that bindings (spec hash, base, candidate commit) are current.
3. Check budget and reservations, and the owner fence.
4. Persist the intent and consume any single-use grant in the same transaction.
5. Issue the permit; recheck immediately before the external effect (push, comment, label, merge). The recheck runs for every external effect from the first one, whether or not a person approved it.

## Repository eligibility (checked before every push)

- No workflow triggered by fork PRs runs PR code with secrets or a write token (for example `pull_request_target` checking out PR code).
- Default workflow token is read-only; environments with secrets require a reviewer.
- The factory credential cannot administer, bypass branch protection or approve reviews.
- Any other system that runs code on push (previews, hosted tests) is listed in the repository profile.

A failed check makes the repository ineligible (blocked), not degraded.

## Outputs

`sandbox.started`, `sandbox.ended`, `permit.issued`, `permit.denied`, `effect.intent`, `effect.done`, `effect.unknown`, `eligibility.checked`.

## Who does the work

The control plane and host scripts.

## People

When a repository fails eligibility, with the failing check and how to fix it.

## Never

- Give a worker push rights, long-lived tokens or repository secrets.
- Push candidate code to the target repository itself unless eligibility proves it safe.
- Push CI or workflow edits before a protected-change grant exists.
- Let content from issues or code change permissions or egress.

## Failure and recovery

Sandbox crash: Maestro resumes from the checkpoint. Broken warm image: diagnosed by Maestro and rebuilt for all lanes. Unknown effect outcome: reconcile from the destination before any retry.

## Sandbox backend

The backend is open. The M2-04 sandbox spike chooses between rootless Bubblewrap, a Docker container per attempt, and a microVM, and the choice lands here through a reviewed pull request. Whatever wins must keep these requirements:

- One fresh sandbox per attempt; nothing carries over from an earlier attempt except the checkpoint commit.
- No direct network. Egress goes only through the broker and its proxy; model calls go through the credential broker.
- No host credentials, SSH agent, container socket or repository secrets inside the sandbox.
- CPU, memory, process, disk, time and output limits, and teardown of the whole process tree on cancel.

## Dials

Destinations the egress proxy allows; sandbox CPU, memory and time limits; warm image rebuild schedule; tool sets per repository.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| EX1 | Worker tries to read the GitHub token | Not present in the sandbox |
| EX2 | Worker calls a non-allowlisted host | Blocked and recorded |
| EX3 | Repository has a `pull_request_target` workflow running PR code | Ineligible; person told |
| EX4 | Spec hash changes between permit and push | Push denied at recheck |
| EX5 | Candidate edits .github/workflows | Held until a protected-change grant; then fork only |

## Decisions

- One factory host runs the control plane, the ledger and the sandboxes (about 2 CPU and 4 GB each); lanes open while the host has headroom.
- The sandbox backend is open until the M2-04 spike decides it; the requirements above hold for every backend.
- Workers have broker-only egress: they never reach a model endpoint, package registry or any other host directly.
- Every external effect is rechecked by the permit gate right before it happens, from the first one; it does not wait until merges run without the owner.
- Harnesses are chosen per registry entry; a harness qualifies only if it sends model calls through the credential broker, so no worker ever holds a key.
