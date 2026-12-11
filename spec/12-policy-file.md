# 12 Policy file

The policy file holds every dial and every rule table in one versioned, reviewed file, so making the factory more or less autonomous is a one-line, reversible pull request.

## Responsibility

- **Owns:** rule tables for every router, automation levels per type and repository, thresholds, budgets, limits, protected paths, message templates, and data rules.
- **Does not own:** repository facts (commands, module map), which live in the repository profile ([part 18](18-repository-profile-and-context.md)).

## Where it lives and how it changes

1. A file in the factory's own repository (for example `policy/factory.yaml`), not in any target repository, so a candidate can never change it.
2. Changed only by a reviewed PR merged by a person. The factory may open policy PRs with evidence from its statistics, never merge them.
3. Each merged version gets a number; every decision records the version it used.
4. A new version is validated (schema, fixtures for every router) before it is loaded; a failing version is refused and the old one stays.

## Default dials

All behaviour that a team might reasonably disagree with is a dial in the policy file, changed by a reviewed PR. These are the defaults for the first repository.

| Dial | Default | Where it acts |
| --- | --- | --- |
| Automation per type | maintenance, reproduced bug, dependency patch: autopilot; feature, vulnerability, security incident: manual; every type spends 4 weeks in shadow in a repository before autopilot | Merge |
| Autopilot diff limit | 150 changed lines | Merge |
| Protected paths | auth, payments, data migrations, CI workflows, infrastructure | Review, Merge |
| Priority thresholds | P1 at 20 affected users per hour in Sentry; the owner's label may also grant evidence-based status | Classifier |
| Priority aging | One level per 72 hours waiting, never above P1 | Pool |
| Lanes | One per task, no fixed cap; limited only by plan quota, host capacity and file claims | Pool, Planner |
| Plan reserve and soak | 30% of each window for evidence-based P0 and P1; unused quota near window end runs maintenance, P3 and shadow work | Build, Pool |
| CI rounds per task | 2 | Build |
| Stuck limit | P0 10 min, P1 15 min, P2 30 min, P3 2 h | Maestro |
| Maestro attempts | P0 and P1: 8; P2: 6; P3: 4 | Maestro |
| Maintenance cap | 10 findings and 2 feature ideas per repository per week | Intake, Triage |
| Post-merge watch | 24 hours from deploy (or merge when no deploy events); automatic revert on | Watch |
| Human digest | One daily digest at 09:00 local; urgent items at once | Human channel |
| Low-stakes default deadline | 48 hours | Human channel |
| Data rules | Each repository has a data class; each provider lists the classes it may receive and whether it trains on inputs. Providers that train on inputs are allowed for public work | Model registry |
| Retention | Events forever; model transcripts 90 days | Ledger |

## Schema sketch

```yaml
version: 14
repos:
  transistir/example:
    lanes: unlimited          # limited by quota, host capacity and file claims
    protected_paths: [src/auth/**, src/payments/**, migrations/**, .github/**, infra/**]
    automation:            # manual | shadow | autopilot
      maintenance: autopilot
      bug_reproduced: autopilot
      dependency_patch: autopilot
      feature: manual
      vulnerability: manual
      security_incident: manual
    autopilot_diff_limit: 150
priority:
  p1_users_per_hour: 20
  owner_may_grant_evidence: true
  aging_hours_per_level: 72
  aging_ceiling: P1
budgets:
  plan_reserve_share: 0.30      # of each plan window, for evidence-based P0 and P1
  soak_from: 0.80               # share of a window elapsed after which unused quota runs maintenance, P3, shadow
  ci_rounds: 2
  attempts_per_rung: 2
maestro:
  stuck_minutes: {P0: 10, P1: 15, P2: 30, P3: 120}
  attempts: {P0: 8, P1: 8, P2: 6, P3: 4}
watch: {hours: 24, auto_revert: true}
humans:
  digest: "09:00 local"
  default_deadline_hours: 48
data:
  repo_class: {transistir/example: public}   # public | internal | private | security
  providers:
    free-catalog-a: {trains_on_inputs: true,  retains_days: 30, allow: [public]}
    cheap-b:        {trains_on_inputs: false, retains_days: 0,  allow: [public, internal, private]}
    frontier-c:     {trains_on_inputs: false, retains_days: 0,  allow: [public, internal, private, security]}
routers:
  triage: [...]   # TR0-TR5 rows
  classify: [...] # C1-C8 rows
  # spec, plan, build, gates, review, merge, watch
```

## Rule rows

Each router row has an id, a condition over named facts, an action, and optional obligations to add. Conditions use a small, side-effect-free expression language over the snapshot (no code execution). Rows are ordered; the first match wins. Every row must have at least one fixture.

## Data rules

Which model may see which work is fully configurable, and nothing about it is hard-coded.

1. Each repository has a data class: public, internal, private or security. A task inherits its repository's class; security items ([part 16](16-security-track.md)) are always class security.
2. Each provider entry lists the classes it may receive, whether it trains on inputs, and how long it retains them.
3. Providers that train on inputs are allowed wherever the policy lists them; the default allows them for public work only.
4. The build, review and spec routers only consider models whose provider allows the task's class. A gap is never filled by a less-trusted provider: the router climbs to a tier that is allowed.
5. Every model call records the provider, the class sent and the rule that allowed it.

## Who does the work

People write it; the control plane validates and loads it.

## People

All changes. The weekly digest includes policy suggestions from the statistics, each with evidence.

## Never

- Be changed by the factory itself, a model, a candidate or issue content.
- Load without passing validation and fixtures.
- Apply silently: each version change is announced in the digest.

## Failure and recovery

Invalid version: refused, old one kept, person told. Rollback is reverting the PR; in-flight tasks finish under the version they started with unless the new one is stricter.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| PO1 | PR sets maintenance to manual | After merge, next maintenance merge asks a person |
| PO2 | Version with a router row lacking a fixture | Refused |
| PO3 | Candidate PR in a target repo edits a file named policy | No effect on factory policy |
| PO4 | Stricter version loads mid-task | Task picks up the stricter rule at its next decision |

## Decisions

- Format: YAML validated by JSON Schema, in the factory repository.
- Only the owner approves policy PRs for now.
