# 16 Security track

Security work follows three distinct paths: an active incident pages a person at once, a vulnerability is fixed privately with strong models and manual approval, and a routine dependency patch follows the normal route and, for now, the owner merges it ([part 09](09-merge-router-and-queue.md)).

## Responsibility

- **Owns:** separating the three kinds, keeping vulnerability work private until a fix ships, the data rules for security work, and coordinated disclosure steps.
- **Does not own:** incident response itself, which is a person's job; the factory assists.

## Decision rules

First match wins, walked in the order below ([part 12](12-policy-file.md)): a leak inside a running task stops that task first.

| Id | If | Then |
| --- | --- | --- |
| SE5 | Leaked secret detected in a candidate or log | Stop the task, revoke through the incident path, page a person |
| SE1 | Breach, leaked secret, or active exploitation | Security incident, P0: page a person now; the factory only gathers facts and prepares rotations or patches on request |
| SE2 | Private vulnerability report or a scanner finding in our own code | Vulnerability: private track, frontier models only, manual spec and merge approval |
| SE3 | Advisory in a dependency with a fixed version, no code changes beyond the bump, tests pass | Dependency patch: normal route; the owner merges it while the policy ceiling is manual |
| SE4 | Dependency patch needs code changes or a major version | Treat as a bug or feature with a security review obligation |

## Behaviour

1. **Private by default.** Vulnerability items live in a private store and are worked on in the temporary private fork of a draft GitHub security advisory; no public issue, PR title or commit message reveals the flaw before release.
2. **Strong models only.** Only providers whose policy data rules allow the security class; by default none that train on inputs.
3. **Obligations.** Every security item carries a specialist security review and a regression test that demonstrates the flaw is closed.
4. **Release.** The fix merges through the normal queue after manual approval; disclosure text is drafted for the person to publish.
5. **Secrets.** Rotation is a person's action; the factory prepares the steps and verifies afterwards.
6. **Emergency limits.** A security incident whose issue budget is used up keeps working under the emergency limits (reserve, attempts, data rules), and the owner is told.

## Outputs

`security.classified`, `security.paged`, `security.private_branch`, `security.fixed`, `security.disclosure_drafted`.

## Who does the work

Rules for classification; frontier models for vulnerability fixes and security review; scripts for dependency bumps.

## People

All incidents (SE1, SE5); spec and merge approval for vulnerabilities (SE2); disclosure.

## Never

- Discuss a vulnerability in public before its fix ships.
- Send security work to a provider whose policy data rules do not allow the security class.
- Rotate secrets or contact outside parties without a person.

## Failure and recovery

If no qualified security model is available, the item waits and the person is told; it is never downgraded to a cheaper tier.

## Dials

Whether dependency patches may reach autopilot (manual for now); which providers may see security work; who is paged and how.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| SC1 | Secret scanning finds a live token in main | SE1 page; no public issue |
| SC2 | Private report of an injection flaw | SE2 private track; frontier only; manual approvals |
| SC3 | Patch-level bump fixes an advisory, tests pass | SE3; the owner merges it while the policy ceiling is manual |
| SC4 | Major version bump needed | SE4 with security review obligation |
| SC5 | Candidate prints a token in a log | SE5; task stopped; page |

## Decisions

- Vulnerability fixes are built in GitHub security advisory private forks.
- Incidents page the owner on every configured channel, loudly, until acknowledged ([part 15](15-human-channel.md)).
