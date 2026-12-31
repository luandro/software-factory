# 17 Execution environment

The execution environment runs every worker in an isolated sandbox with no push rights and no secrets, and lets only the control plane cause external effects, each through a one-time permit that is rechecked right before it happens, from the first external effect onwards.

## Responsibility

- **Owns:** sandboxes and warm images, the verifier sandbox, the factory fork, the permit gate, credential brokering, the egress proxy's list of allowed destinations, and the repository eligibility check.
- **Does not own:** choosing what to run (routers) or which model (registry).

## Components

| Component | Role |
| --- | --- |
| Worker sandbox | One fresh sandbox per attempt, started from the repository's warm image, with the task branch checked out, a curated tool set, no secrets and no direct network. Egress goes only through the broker and its proxy: model calls through the credential broker, package registries through the proxy |
| Warm image | Per repository, built from the environment its profile declares ([part 18](18-repository-profile-and-context.md)): dependencies installed, caches primed, rebuilt nightly and when the lockfile or that environment changes. Setup commands run in a sandbox with the same network rule as workers and no secrets |
| Verifier sandbox | A separate sandbox that runs the pinned plan on the exact candidate; read-only access to the candidate; the same network rule as workers |
| Factory fork | Where candidates, checkpoints (`factory/wip/*`) and PR branches are pushed; Actions are disabled on it and nothing is connected to it (no webhooks, deploy keys or apps other than the factory's own GitHub App, which pushes and runs no code); CI on PRs from it gets no repository secrets |
| Permit gate | Turns a proposed action into a one-time permit after checking authority, revisions, plan quota and fences |
| Credential broker | Holds provider and GitHub credentials; workers call models only through it and never see keys or reach a model endpoint directly |

## Permit gate

> **Not built yet.** Until M0-10 is built, the recheck in step 5 and the eligibility check below read the factory repository's `policy/factory.toml` and its profiles. The host file, `.factory/` and the owner's acceptance of `.factory/` settings count only from then on ([part 12](12-policy-file.md#where-settings-live)). Every other check applies now.

1. Check the action is the current decision and the task is dispatchable.
2. Check action-specific authority and that bindings (candidate commit, base commit, spec hash, policy version, the settings of [part 12](12-policy-file.md#where-settings-live), grant; [part 11](11-ledger.md)) are current. For a push to the fork, a pull request, a comment or a label, the base commit is current while it is still on the target branch: these change nothing there, so newer commits on it do not hold them (proposed 2026-12-22). Only a merge needs the newest commit ([part 09](09-merge-router-and-queue.md)).
3. Check plan quota and reservations (the issue's budget, or the evaluation allowance for an evaluation job), and the owner fence.
4. Persist the intent and consume any single-use grant in the same transaction.
5. Issue the permit; recheck immediately before the external effect (push, comment, label, merge). The recheck runs for every external effect from the first one, whether or not a person approved it. It reads the host file and the tip of the target's `.factory/` again, and refuses the effect when either cannot be read or is invalid by itself, when the host file no longer lists the repository, or when the settings in force are now stricter and the action no longer meets them. Looser settings, contacts and quiet hours hold nothing, except that a message to a person goes only to someone the host file still names. A refused action goes back for a new decision under the current settings. With a node council the order is fixed: get the short-lived token, commit the intent as sent, send ([part 20](20-nodes-and-council.md)).

## Repository eligibility (checked before every push and every PR create or update)

- GitHub Actions are disabled on the factory fork and nothing is connected to it (no webhooks, deploy keys or apps other than the factory's own GitHub App, which pushes and runs no code), so nothing runs code pushed there (`on: push` workflows included). Reading these settings needs admin rights the factory credential lacks, so the owner confirms them at onboarding, and again after a relevant change or a failed drift review ([part 18](18-repository-profile-and-context.md)). Each confirmation is recorded in the ledger as `fork_settings.confirmed`; a review that finds Actions enabled or anything else connected is recorded as `fork_settings.failed`. The check before each push and each PR create or update fails while the confirmation is missing, or was given for another fork, and while a `fork_settings.failed` has no later `fork_settings.confirmed`. Only a confirmation the owner makes after correcting the settings clears it.
- No workflow triggered by fork PRs runs PR code with secrets or a write token (for example `pull_request_target` checking out PR code).
- Default workflow token is read-only; environments with secrets require a reviewer.
- The factory credential cannot administer, bypass branch protection or approve reviews.
- Every system that runs code from the factory fork, on a push or on a pull request from it (preview deployments, hosted tests), is connected to the target repository, never to the fork, and is listed in the repository profile. Because a system connected to the target repository but missing from the profile would escape this check, the owner confirms the complete list of systems connected to the target repository (webhooks, GitHub Apps, deploy keys, preview and hosted-test services) at onboarding, and again after a relevant change or a failed drift review; each confirmation is recorded in the ledger as `connected_systems.confirmed`, and the check fails while that confirmation is missing or names another list than the profile holds now (so a system added to the profile needs a new `connected_systems.confirmed`), or while a system found connected is not in the profile. The repository is ineligible while any one of them can run that code with secrets, and while the policy file's protected paths miss a configuration file the profile lists for one of them (for example `vercel.json`, `netlify.toml`; [part 18](18-repository-profile-and-context.md)).
- The owner has accepted the repository's `.factory/` settings ([part 12](12-policy-file.md#where-settings-live)). A later change that waits for the owner does not make it ineligible: the accepted value stays in force.

A failed check makes the repository ineligible (blocked), not degraded.

## Previews and staging

A pull request from the factory fork gets no preview from the target's own pipeline, because that would run its code beside a secret. The factory makes the link itself:

1. The verifier sandbox builds the site, with no key and no network, as for any check.
2. The control plane scans the finished files for secrets and uploads them, through the permit gate. It runs nothing from them.
3. The upload key reaches only the preview and staging projects. It cannot reach the live site, a domain or real data. The owner creates it, and the broker holds it.
4. The page states its commit, is not listed by search engines, has an address of its own for each commit, never used again and with no login cookies of the product, and is removed when the pull request closes or the batch is published.

A preview or staging site of a repository whose data class is not public opens only after the owner signs in, and only on a provider allowed that class; without both, nothing is uploaded and the card says so. A pull request gets static files only. The staging command runs in a sandbox of its own, never in the control plane; its only way out is the broker, which adds the staging key. Staging gets a merged commit of `main`, its server code included, with made-up content only. A database migration never reaches staging without the owner, because it is a protected change.

## Outputs

`sandbox.started`, `sandbox.ended`, `permit.issued`, `permit.denied`, `effect.intent`, `effect.done`, `effect.failed`, `effect.unknown`, `effect.reconciled`, `effect.cancelled`, `fork_settings.confirmed`, `fork_settings.failed`, `connected_systems.confirmed`, `settings.confirmed`, `eligibility.checked`.

## Who does the work

The control plane and host scripts.

## People

When a repository fails eligibility, with the failing check and how to fix it.

## Never

- Give a worker push rights, long-lived tokens or repository secrets.
- Push candidate code to the target repository itself unless eligibility proves it safe.
- Push CI, workflow or push-system configuration edits before a protected-change grant exists.
- Let content from issues or code change permissions or egress.

## Failure and recovery

Sandbox crash: Maestro resumes from the checkpoint. Broken warm image: diagnosed by Maestro and rebuilt for all lanes. Unknown effect outcome: reconcile from the destination first; any resend or new attempt then follows [part 11](11-ledger.md).

## Sandbox backend

The backend is one rootless Docker container per attempt. The walking skeleton already runs on it, so the planned comparison (M2-04) is dropped (owner, 2026-12-22). A rootful daemon is refused. Any later backend must keep these requirements, as this one does:

- One fresh sandbox per attempt; nothing carries over from an earlier attempt except the checkpoint commit.
- No direct network. Egress goes only through the broker and its proxy; model calls go through the credential broker.
- No host credentials, SSH agent, container socket or repository secrets inside the sandbox.
- CPU, memory, process, disk, time and output limits, and teardown of the whole process tree on cancel.

## Boundaries in detail

Repository content, dependencies, hooks, tests, prompts, tool output and web pages are untrusted. The host, control plane, broker, credentials and other runs must stay out of reach.

- **Host probe.** Setup and `factory doctor` record the kernel and systemd versions, unprivileged user namespaces, seccomp, cgroup v2 delegation, KVM and the broker socket. A control the chosen backend needs that is missing blocks launches; it never runs unconfined with a warning.
- **Git.** Each run gets its own checkout whose Git metadata it cannot change; the control plane makes the checkpoint commits. Workers cannot merge, rebase, reset or push, and Git commands the host runs on untrusted trees disable hooks, fsmonitor and filters.
- **Nothing from the host.** No shell history, SSH agent, container or D-Bus socket, broker admin socket or ambient credential is mounted. Home and temp directories are throwaway.
- **Network.** Default deny: no host loopback, private or link-local ranges, cloud metadata endpoints, UDP or raw sockets. The only way out is the broker's socket, which checks the peer's identity (user, process, run and fence). The broker resolves DNS itself, pins the address and checks it again on every connection and redirect.
- **Data guard.** The broker reads each outbound request before it opens TLS to the provider: destination, method and path, size, the task's data class and a scan for registered secrets. Only then does it add the provider credential. A request it cannot inspect is refused, and a route that needs one is not qualified.
- **Tokens.** GitHub and other target tokens are short-lived, scoped to one target and held by the control plane's effects runner, never by a worker or verifier. Cancelling or fencing a run revokes its grants before its claims are released.
- **Verifier.** Runs with the candidate read-only, writable temp and build output inside the run's disk limit, and dependencies installed offline from read-only caches; an approved dependency update may fetch only from allowlisted registries, checked against the lock file hashes.
- **Workspaces.** Paths are resolved and checked before create, launch and removal; a symlink or path that escapes the run's root is refused.

Any escape, direct egress, credential exposure or failure of resource limits is a security event: the affected work stops and the owner is told.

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
| EX6 | Worker tries a direct HTTPS call to a model endpoint | Blocked; the call must go through the credential broker |
| EX7 | Worker resolves a name that points at 169.254.169.254 | Blocked by the broker's address check |
| EX8 | Request carries a registered secret | Refused by the data guard before TLS |
| EX9 | Run cancelled while a model stream is open | Grant revoked and stream closed before claims are released |
| EX10 | Host lacks a control the sandbox backend needs | Launch blocked; `factory doctor` reports it |
| EX11 | At a drift review the owner finds GitHub Actions enabled on the factory fork | `fork_settings.failed` recorded; ineligible in spite of the earlier confirmation; person told to disable Actions on the fork |
| EX12 | The profile lists a preview-deploy service that builds pushes to the factory fork with secrets | Ineligible; person told which service and how to stop it building the fork |
| EX13 | Candidate edits `vercel.json`, the configuration of a preview service the profile lists | Held until a protected-change grant; then fork only |
| EX14 | At a drift review the owner finds a webhook on the factory fork | Ineligible; person told to remove it and, if it is a build service, connect it to the target repository and list it |
| EX15 | The profile lists a preview service with `netlify.toml`; the policy file's protected paths do not include it | Ineligible until the policy file lists it |
| EX16 | The profile's list of connected systems changed after the owner confirmed it | Ineligible; no push until the owner confirms the new list |
| EX17 | The owner confirmed the fork settings and the connected systems, nothing relevant changed since, and every other check passes | Eligible; the push goes ahead |
| EX18 | A worker in a harness without its own sandbox tries to kill the broker forwarder and bind its address | Signal and bind both refused; the model call still goes through the broker |
| EX19 | A `fork_settings.failed` is recorded; the owner disables Actions on the fork and confirms again | Eligible again only from that new confirmation; a push before it is refused |
| EX20 | The PR from the factory fork is about to be opened and the profile's list of connected systems changed since the push | PR creation refused; ineligible until the owner confirms |
| EX21 | A preview service connected to the target repository is not in the profile, or the owner's confirmation of the connected-systems list is missing | Ineligible; no push or PR until the profile lists it and the owner confirms the list again |
| EX22 | An autopilot merge of a maintenance change has its permit; before it is sent, the owner sets maintenance to manual in the host file | Merge refused at the recheck; the change waits for the owner's approval |
| EX23 | The owner removes a repository from the host file while a push to its fork is pending | Push refused; nothing more is sent for that repository |
| EX24 | Only quiet hours change in the host file between permit and push | The push goes ahead |
| EX25 | A factory pull request changes the build script to print environment variables | The build has no key to print; the upload runs outside it |
| EX26 | The built files hold a registered secret | Upload refused; handled as a secret leak: the work stops and the owner is paged ([part 16](16-security-track.md)) |
| EX27 | The preview key is used against the live site's project | Refused by the provider; `factory doctor` checks at setup that the key cannot reach it |
| EX28 | A repository of class internal; a pull request copies a private document into the built site | Only the signed-in owner can open the preview; with no sign-in set up, nothing is uploaded |

## Decisions

- One lead runs the control plane; sandboxes run on any node that holds a reservation for them ([part 20](20-nodes-and-council.md), proposed 2026-12-24). On a worker node the broker's way out is a relay: the node service passes each call to the lead's broker over the private network and holds no credential.
- The sandbox backend is rootless Docker, one container per attempt (owner, 2026-12-22); the requirements above hold for every backend.
- Confirmations do not expire. The owner confirms once, and again after a relevant change or a failed drift review (owner, 2026-12-22).
- One broker is the only way out. The separate package-registry proxy arrives with the first dependency-update job; until then installs run offline from the warm image (proposed 2026-12-22).
- Dependency trees are deleted at the end of every run, however it ends; the checkout, the Git directory, the transcript and the reports stay (proposed 2026-12-22); all but the reports later expire ([part 20](20-nodes-and-council.md)).
- Workers have broker-only egress: they never reach a model endpoint, package registry or any other host directly.
- Every external effect is rechecked by the permit gate right before it happens, from the first one; it does not wait until merges run without the owner.
- The factory fork runs no code on push: Actions stay disabled and nothing is connected to it except the factory's own GitHub App, which pushes and runs no code, confirmed by the owner at onboarding, and again after a relevant change or a failed drift review; the owner also confirms there the complete list of systems connected to the target repository, so none escapes the check by being missing from the profile; and a system the profile lists makes the repository ineligible while it can run code from the fork with secrets (owner decision, issue #4).
- Harnesses are chosen per registry entry; a harness qualifies only if it sends model calls through the credential broker, so no worker ever holds a key.
- A harness without its own sandbox (Freehand) runs only inside the attempt sandbox, with an empty per-attempt state directory, no stored or environment credentials, and secret variables scrubbed from its commands. Its model calls go to a forwarder inside the sandbox's own network namespace that relays to the broker socket. The control plane starts the forwarder outside the worker's process authority (a separate user or a process the worker cannot signal or trace) with a read-only configuration, and the listening address is reserved for it before the worker starts, so the model cannot stop, replace or reroute it; the broker takes the attempt's identity (run and fence) from the socket peer check and holds and refreshes plan credentials. Configuration and hook files are bind-mounted read-only, even where they sit inside the writable state directory; the pre-command hook that refuses outward effects is defence in depth, not a boundary. Reviewer and critic runs also mount the repository read-only, with separate writable state and temp directories.
