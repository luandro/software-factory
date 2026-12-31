# 12 Policy file

The policy file holds every dial and the values the rule tables read in one versioned, reviewed file, alongside the rule rows the running factory loads, generated from the part specs, so making the factory more or less autonomous is a one-line, reversible pull request.

## Responsibility

- **Owns:** the values every rule reads and the rule rows the running factory loads, generated from the part specs that define them and never edited by hand, automation levels per type and repository, thresholds, plan-quota shares, limits, protected paths, message templates, and data rules.
- **Does not own:** repository facts (commands, module map), which live in the repository profile ([part 18](18-repository-profile-and-context.md)).

## Where it lives and how it changes

1. Two TOML files: the factory-wide defaults in the factory repository (`policy/factory.toml`), and each target repository's own entry in that repository (`.factory/policy.toml`, see [Where settings live](#where-settings-live)). A candidate can change neither: both are protected paths, and both are read from the default branch, never from a candidate.
2. Both are changed only by a PR merged by a person. The factory may open policy PRs with evidence from its statistics, never merge them.
3. Each merged version gets a number; every decision records the version it used.
4. A new version is validated (schema, the [configuration contract](#configuration-contract), fixtures for every router) before it is loaded; a failing version is refused and the old one stays.
5. The host file ([below](#where-settings-live)) has no PR, so it has its own rule. Only the owner changes it, on the factory machine, by hand or through `factory setup` run with the owner's password. It belongs to root and the control-plane user can only read it; `factory doctor` fails when that user, or anyone else but root, can write it or the folder that holds it. A new content hash is validated like any version before it is loaded, is written to the ledger with the automation ceilings, data-class minimums, diff limits, release gate, label owners and protected paths before and after, and is announced in the digest, never with contacts or quiet hours.

## Where settings live

> **Not built yet.** Until M0-10 is built ([development plan](../docs/development-plan.md)), the factory repository's single `policy/factory.toml` and its profiles stay in force, and there is no host file. No repository adds a `.factory/` folder before then, and a repository without one is not out of order.

Settings live next to what they describe, so a new repository joins by adding one folder to itself, and another organisation runs the factory with no repository of settings to keep in step.

- **Each target repository** holds its own settings in `.factory/`: `profile.toml` (the repository's facts: commands, runner, environment and warm-image recipe, protected areas, systems that run code on push; [part 18](18-repository-profile-and-context.md)) and `policy.toml` (its policy entry: data class, requested automation levels, added protected paths, a lower autopilot diff limit, review bots heard, connected sources, and nothing else).
- **The factory repository** holds what every deployment shares: the code, every JSON Schema, role definitions, eval suites, scorers, the model registry ([part 13](13-model-registry-and-provider-cron.md)) and the factory-wide default dials (`policy/factory.toml`). It names no target repository; its own tests use a neutral fixture repository.
- **The host file** on the factory machine (`/etc/factory/host.toml`, never in a repository) holds what one deployment decides and what is personal: the target repositories this factory works on, the ceiling of automation, the minimum data class and the highest autopilot diff limit it allows each one, the people whose labels count there, any protected paths it adds, whether it has a release gate ([part 09](09-merge-router-and-queue.md#release-gate)), people routing with contacts and quiet hours ([part 15](15-human-channel.md)), and the provider accounts the registry's entries use. Credentials stay in the environment and the credential broker, never in any of these files.

Settings in a target repository are safe from the code the factory writes there because of four rules:

1. **Read from the default branch only.** The factory reads `.factory/` at the tip of the default branch, never from a candidate, a feature branch, a fork or a pull request, and never at a task's base commit, which can be on a feature branch ([part 06](06-planner-router.md)) or out of date. It reads the tip again before every decision: a task keeps the settings it started with, except that a stricter setting applies from its next decision ([Failure and recovery](#failure-and-recovery)).
2. **Always protected.** `.factory/**` is a protected path in every repository, whatever its profile says. A candidate that touches it is refused; the factory may propose a settings change only as a PR of its own for the owner (profile drift, policy evidence), never merge it.
3. **Only a weaker safeguard waits for the owner.** The owner accepts a repository's settings once, at onboarding; the repository is ineligible until then. After that a merged change to `.factory/` applies by itself and is listed in the digest, and work never pauses for it. Two kinds of change wait for the owner, because the host file does not limit them:
   - **Less protection:** a protected path or a protected area's path removed or narrowed, an area declared absent, or a tool added to a role.
   - **Different proof:** the commands, the runner, the environment, the warm-image recipe or its check script, since these decide what a passing test means; the publish and staging commands; and a connected source removed or pointed elsewhere, or less watch evidence required ([part 10](10-watch.md)), since these decide what an unwatched failure looks like. A new recipe or script does not run before the owner accepts it.

   Each new version is compared, list entry by list entry, with the settings in force: what the owner accepted plus every change that applied since. So a protected path that applied by itself also waits for the owner before it can go. The settings in force are kept on the factory machine with the accepted content.

   While a change waits, the value in force stays, the other changes in the same commit apply, and work goes on. A `.factory/` that is invalid by itself holds the repository's work ([configuration contract](#configuration-contract)). When it is valid, but not together with the values that stay in force, none of it applies: the settings in force are checked again and stay, and the whole commit waits for the owner. The schema marks every key as free or waiting; a key with no mark waits. A change to the systems that run code on push keeps its own confirmation ([part 17](17-execution-environment.md)). All that waits for one repository is one request in the digest: each setting before and after, what the change allows in plain words, and a link to the PR. It is sent at once only when the accepted value no longer works and blocks the repository.

   The owner accepts with `factory confirm settings <repository>` and a password typed for that one command. Agents run under the owner's user and GitHub account, so a merge, a label or a command without the password accepts nothing. The acceptance names the exact content of `.factory/`; the accepted content is kept on the factory machine where only root can write, and `settings.confirmed` records its hash in the ledger. A revert to content accepted earlier is a change like any other.
4. **The host has the last word.** A repository can ask for less automation, a stricter data class and more protections, never more automation than the host's ceiling, a looser data class than the host's minimum, a higher diff limit, or fewer protections than the host adds: the effective automation level is the lowest of what the repository asks, the host's ceiling and the factory-wide ceiling for that type, the effective data class the stricter of the repository's and the host's, the effective `autopilot_diff_limit` the lowest of the repository's, the host's and the factory-wide value, and protected paths only add. Who may start work with a label is set in the host file alone. Any other safety dial in `.factory/policy.toml` is an unknown key and is refused. The host has no word above the factory-wide ceiling: a type that `policy/factory.toml` keeps manual, such as a security incident, stays manual whatever the other two say.

The factory repository is a target like any other: its `.factory/` and its `policy/` are protected the same way, so a candidate for the factory cannot change the defaults or checks it is judged by.

## Default dials

All behaviour that a team might reasonably disagree with is a dial in the policy file, changed by a reviewed PR. These are the defaults for the first repository; a key the policy file leaves out takes its default from this table.

| Dial | Default | Where it acts |
| --- | --- | --- |
| Automation per type | Ceiling: maintenance, reproduced bug: autopilot; dependency patch (for now), feature, vulnerability, security incident: manual. Autopilot types start in shadow; only an owner grant activates autopilot, after 4 local weeks, 10 qualifying decisions and no unsafe call (after a regression: 2 fresh weeks and 10 new clean decisions); once their ceiling is raised, dependency patches may pool up to half their decisions from the owner's other repositories; a confirmed regression always returns the type to shadow; manual types never use shadow or autopilot; behind a release gate, features may earn autopilot too and the 4 weeks and 2 weeks do not apply ([part 09](09-merge-router-and-queue.md)) | Merge |
| Autopilot diff limit | 150 changed lines; 400 behind a release gate, with a second reviewer over 150 ([part 09](09-merge-router-and-queue.md#release-gate)) | Merge |
| Release gate | Off; the owner turns it on per repository in the host file, only where a merge publishes nothing; at most one publish card a week, except for P0, P1 and the revert of a published change | Merge, Human channel |
| Protected paths | auth, payments, data migrations, CI workflows, infrastructure, what coding agents and hooks obey (`.claude/**`, `.mcp.json`, `AGENTS.md` and `CLAUDE.md` at any depth, hook scripts), and the configuration files, listed in the repository profile, of every system that runs code on a push or on a pull request from the factory fork (for example `vercel.json`, `netlify.toml`; [part 18](18-repository-profile-and-context.md)) | Review, Merge |
| Effect read settle delay | 2 minutes before the first read of an unknown effect, so an eventually consistent destination can show it ([part 11](11-ledger.md)) | Ledger |
| Effect read window | 24 hours of reads for a destination that cannot be read; then the owner checks by hand ([part 11](11-ledger.md)) | Ledger |
| Priority thresholds | P1 at 20 affected users per hour in Sentry; the owner's label may also grant evidence-based status | Classifier |
| Priority aging | One level per 72 hours waiting, never above P1 | Pool |
| Lanes | Each repository starts with 1. Over a rolling 4 weeks with at least 20 dispatched tasks, add one lane when ready tasks with no declared-file overlap wait a median of more than 1 day and under 20% of ready tasks overlap; drop one when integration failures plus forced re-reviews exceed 10% of merges. Automatic, no owner grant, told in the digest; never bypasses an owner gate ([part 03](03-issue-pool-and-dispatcher.md)) | Pool, Planner |
| Size thresholds | Starting defaults in the policy file, tuned by the owner: Small is one module and at most 150 changed lines; Medium is 2 or 3 modules; confidence floor 0.7. The criteria themselves are defined in [part 04](04-classifier-router.md) | Classifier |
| Plan reserve and soak | 30% of each window for evidence-based P0 and P1; unused quota near window end runs maintenance, P3, shadow work and eval suites, then scorers; evaluation jobs use at most 10% of a window, except the suite rerun after a rollback ([part 13](13-model-registry-and-provider-cron.md)), and never quota still held as reserve | Build, Pool |
| CI rounds per task | 2 | Build |
| Stuck limit | While no attempt is running: P0 10 min, P1 15 min, P2 30 min, P3 2 h | Maestro |
| Maestro attempts | P0 and P1: 8; P2: 6; P3: 4 | Maestro |
| Maintenance cap | 10 findings and 2 feature ideas per repository per week | Intake |
| Backlog grooming | Weekly, only over open, unstarted, factory-generated P3 advice, reflection proposals and maintenance findings with no defect evidence, security status or owner commitment; clef worth-pursuing score: keep at 0.7 or above, close below 0.3, otherwise park; uncertain items stay unchanged; related items merged into one issue, keeping every reference | Intake |
| Issue budget | Set by the owner at spec approval; otherwise a default number of attempts and total attempt minutes by priority, because the quota reader cannot tell which issue used a plan window (owner, 2026-12-22); cumulative across every quota-consuming attempt and never refilled by window resets, model switches, aging or re-planning; when used up the issue parks and asks; an evidence-based P1 gets one automatic extension of its original budget from the reserve while the ask is pending; P0 and security incidents continue under their emergency limits | Pool, Build, Maestro |
| Owner backpressure | An optional senior pre-check per waiting question, skipped when no budget or permitted provider is left and never required before asking the owner; at 5 distinct unresolved owner decisions across all repositories (undelivered asks included), new owner-bound work is deferred before it spends anything, resuming below 5; evidence-based P0 and P1 and security incidents are exempt | Pool, Human channel |
| Post-merge watch | 24 hours from deploy (or merge when no deploy events); automatic revert on; a window without telemetry is unobserved, extended once by 24 hours, then the owner is asked (a project that sends neither Sentry nor deploy events gets a CI-only watch instead, [part 10](10-watch.md)); the factory pings an external dead-man switch every 10 minutes (no payload, only a ping token), which alerts the owner when pings stop | Watch |
| Human digest | One daily digest at 09:00 local; urgent items at once | Human channel |
| Low-stakes default deadline | 48 hours | Human channel |
| Model source | None; when the policy names one: a snapshot at most 120 minutes old, at most 3 smoke runs in one selection, a named senior check ([part 08](08-review-loop.md), R7), and a coding score of at least 25 for an unranked model other than the pinned one ([part 13](13-model-registry-and-provider-cron.md#model-source)) | Build |
| Data rules | Each repository has a data class; each provider lists the classes it may receive and whether it trains on inputs. Providers that train on inputs are allowed for public work | Model registry |
| Sandbox limits | The most one sandbox may ask for: 4 CPU, 8 GB memory, 20 GB disk; 2 CPU, 4 GB and 10 GB when the profile does not say. Fixed for every sandbox: 512 processes, 60 minutes and 50 MB of console output per attempt; artifacts such as videos count against disk ([part 18](18-repository-profile-and-context.md)) | Eligibility, Pool |
| Slots | Reserved per run while it lasts: build 0.5 CPU and 4 GB, verify 2 CPU and 4 GB, browser 4 CPU and 8 GB; each node keeps 1 CPU, 3 GB and 20 GB of disk for itself ([part 20](20-nodes-and-council.md)) | Pool, Nodes |
| Nodes | Lost after 2 minutes of silence; an attempt without a lead ends after 10 minutes; a majority confirmation is void 5 seconds after its request started, and an open model stream needs one every 30 seconds; council thresholds over 7 days ([part 20](20-nodes-and-council.md)) | Nodes |
| Retention | Events forever; model transcripts 90 days; checkouts and Git directories 14 days; the two newest warm images per repository | Ledger, Nodes |

## Schema sketch

The factory-wide defaults, in the factory repository (`policy/factory.toml`), are the last block. The two blocks before it are what a target repository and the host file add.

```toml
# .factory/policy.toml, in the target repository. These are the only keys it may set.
schema_version = 1
data_class = "public"        # public | internal | private | security; the host's minimum applies if stricter
protected_paths = ["src/auth/**", "src/payments/**", "migrations/**", "infra/**", "vercel.json"]  # list every configuration file the profile lists (here a preview-deploy service uses vercel.json); a missing one makes the repository ineligible
autopilot_diff_limit = 100   # may only lower the limit
review_bots = "all"          # none | all: which installed review bots the factory hears
sources = ["github"]         # connected sources

[automation]                 # what it asks for: manual | autopilot; the lowest of the three levels applies
maintenance = "autopilot"
bug_reproduced = "autopilot"
feature = "manual"
```

```toml
# /etc/factory/host.toml, on the factory machine, never in a repository
schema_version = 1

[repos."transistir/example"]
data_class_minimum = "public"
label_owners = ["example-owner"]  # GitHub logins whose labels count; no repository can add one
protected_paths = [".claude/**", "**/AGENTS.md"]
autopilot_diff_limit = 150   # may only lower the limit; leave it out to use the factory-wide value
release_gate = false         # true only where a merge publishes nothing; then [release_gate] below applies. For its 400 lines, leave autopilot_diff_limit out here and in .factory/policy.toml; for features, set feature = "autopilot" in both

[repos."transistir/example".automation]   # ceiling; a type left out is manual
maintenance = "autopilot"
bug_reproduced = "autopilot"
```

```toml
# policy/factory.toml, in the factory repository
schema_version = 1           # shape of this file; changes only with the loader
version = 14                 # content of this file; changes with every merged PR
protected_paths = [".github/**"]  # every repository; the host's and a repository's own list add to this one and the defaults
autopilot_diff_limit = 150   # the most any repository or host may allow; [release_gate] replaces it where the gate is on

[automation]                 # ceiling for every repository: manual | autopilot; the ledger holds the effective level
maintenance = "autopilot"    # ceiling; starts in shadow, autopilot only after an owner grant
bug_reproduced = "autopilot" # a confirmed regression always returns the type to shadow
dependency_patch = "manual"  # until the verifier can accept a lockfile change (part 09)
feature = "manual"
vulnerability = "manual"
security_incident = "manual"

[shadow]
shadow_weeks = 4             # local weeks in shadow before the first grant
reactivation_weeks = 2       # fresh local weeks after a demotion
shadow_min_decisions = 10    # qualifying decisions per type and repository; one unsafe call resets the count
shadow_pool_low_risk = ["dependency_patch"]  # no effect while its ceiling is manual; may count the same owner's other repositories
shadow_pool_max_fraction = 0.5               # at most half the required decisions are pooled

[release_gate]               # replaces the values of the same name above, only where the host file turns the gate on (part 09)
feature = "autopilot"        # ceiling; the owner still approves each spec, and grants the type after its trial
autopilot_diff_limit = 400
second_review_over = 150     # changed lines; the second reviewer is from another model family
shadow_weeks = 0
reactivation_weeks = 0
publish_card_days = 7        # at most one card in this many days; P0, P1 and the revert of a published change at once

[lanes]                      # per repository; changes are automatic, reported in the digest, no owner grant
start = 1
window_weeks = 4
min_tasks = 20               # dispatched in the window before the rule acts
add_median_wait_hours = 24   # ready tasks whose declared files overlap no running task
add_overlap_below = 0.20     # share of ready tasks overlapping on declared files
drop_failures_above = 0.10   # integration failures plus forced re-reviews, per merge

[priority]
p1_users_per_hour = 20
owner_may_grant_evidence = true
aging_hours_per_level = 72
aging_ceiling = "P1"

[size]                       # starting defaults, tuned by the owner
small_max_modules = 1
small_max_lines = 150        # does not follow autopilot_diff_limit
medium_max_modules = 3
confidence_floor = 0.7

[quota]
plan_reserve_share = 0.30    # of each plan window, for evidence-based P0 and P1
soak_from = 0.80             # share of a window elapsed after which unused quota runs maintenance, P3, shadow, eval suites, then scorers
eval_share = 0.10            # most of a window evaluation jobs may use, except a rollback's suite rerun (part 13)
eval_runs_per_day = 20       # used instead until live quota readings exist; same exception

[limits]
ci_rounds = 2
attempts_per_rung = 2
repairs_per_task = 3
largest_task_lines = 150      # planner P5; does not follow autopilot_diff_limit

[build]                      # the default builder (part 13, Start small)
harness = "opencode"
route = "openrouter"
model = "vendor/model:free"  # pinned; with a source it is the fallback
timeout_minutes = 30
senior_check = "entry-id"    # required when model is free: who checks its work (part 08, R7); a frontier entry in production; --senior-check replaces it for one run

[build.source]               # optional: the default builder is a free pool (part 13, Model source)
name = "free-models"
max_age_minutes = 120        # older snapshot: only the pinned model
max_candidates = 3           # most smoke runs in one selection
min_coding = 25              # coding floor for an unranked model; not for the pinned one

[sandbox]                    # the most a repository profile may ask for, per sandbox
max_cpu = 4
max_memory_gb = 8
max_disk_gb = 20
default_cpu = 2              # used when the profile does not say
default_memory_gb = 4
default_disk_gb = 10
processes = 512              # these three are fixed for every sandbox; a profile cannot change them
attempt_minutes = 60
console_output_mb = 50       # artifacts count against disk

[slots]                      # reserved while a run needs them; sized by the repository's measured use (part 20); disk is the sum of the run's trees
build = { cpu = 0.5, memory_gb = 4 }
verify = { cpu = 2, memory_gb = 4 }
browser = { cpu = 4, memory_gb = 8 }

[nodes]                      # part 20
keep_cpu = 1                 # what each node keeps for itself
keep_memory_gb = 3
keep_disk_gb = 20
lost_after_seconds = 120
attempt_without_lead_minutes = 10
confirmation_seconds = 5     # counted from before the request; a later confirmation allows nothing
stream_confirm_seconds = 30  # from the start of the last successful request; then an open model stream is closed
checkout_days = 14
warm_images_kept = 2

[maestro]
stuck_minutes = { P0 = 10, P1 = 15, P2 = 30, P3 = 120 }
attempts = { P0 = 8, P1 = 8, P2 = 6, P3 = 4 }

[watch]
hours = 24
auto_revert = true
unobserved_extend_hours = 24   # silence is not health: missing telemetry means unobserved, never clear (CI-only watch: part 10)
effect_read_settle_seconds = 120  # wait before the first read of an unknown effect
effect_read_window_hours = 24     # stop reading an unreadable destination after this; the owner checks by hand
heartbeat_minutes = 10         # pings to an external dead-man switch: no payload, only a ping token; alerts the owner when pings stop

[humans]
digest = "09:00 local"
default_deadline_hours = 48
pending_owner_limit = 5      # distinct unresolved owner decisions, all repositories, undelivered asks included
precheck_with_senior_reviewers = true   # one cheapest qualified senior check per question, charged to the issue

[budget]                     # cumulative per issue; attempts are [maestro] attempts; the owner overrides per issue at spec approval
attempt_minutes_total = { P0 = 480, P1 = 360, P2 = 240, P3 = 120 }   # wall time of all attempts together
p1_grace_extensions = 1      # evidence-based P1: one extension of the original budget, from the reserve, while the ask is pending

[grooming]
schedule = "weekly"
keep_at = 0.7
close_below = 0.3            # in between: park; uncertain or ineligible items stay unchanged

[data.providers]
free-catalog-a = { trains_on_inputs = true,  retains_days = 30, allow = ["public"] }
cheap-b        = { trains_on_inputs = false, retains_days = 0,  allow = ["public", "internal", "private"] }
frontier-c     = { trains_on_inputs = false, retains_days = 0,  allow = ["public", "internal", "private", "security"] }

# Tables that are not routers: every row applies.
[gates]                      # build checks (part 07): all run, in this order, on every candidate
order = ["G0", "G1", "G2", "G3", "G4"]

[pool]                       # queue sort keys (part 03): applied together, pick no action
order_keys = ["Q1", "Q2", "Q3", "Q4", "Q5"]

# Routers: generated from the part specs' rule tables, never edited by hand; one [[routers.<name>]] entry per row, in walking order, walked as Rule rows says:
# first match wins and the table is walked again, except classify (once per output) and size (once).
# Routers: triage, classify, size, dispatch, spec, plan, build, review, merge, watch, security.
[[routers.classify]]
id = "C2"
when = "sentry.users_per_hour >= priority.p1_users_per_hour"
then = { priority = "P1", evidence_based = true }
```

## Rule rows

Each router row has an id, a condition over named facts, an action, and optional obligations to add. Conditions use a small, side-effect-free expression language over the snapshot (no code execution). Every row must have at least one fixture.

How a table is walked is the same for every router:

1. **First match wins.** Rows are walked top to bottom and the first row whose condition holds decides. No router applies every matching row at once.
2. **One action per walk.** `next_action` returns that row's action. After its result is recorded, the table is walked again on the new snapshot; a row whose work is already done no longer matches. Routers that build up a set (the reviewers a change needs, the activities of the spec loop) do it this way, one row per walk.
3. **Several outputs, one walk each.** A router that sets independent outputs walks its table once per output, and for each output the first row that sets it wins. The classifier does this for type and priority.
4. **Obligations only accumulate.** Any matching row that adds an obligation adds it to the issue's sticky set, because requirements only ratchet up (spec.md, invariant 3). Adding an obligation is recorded, but it is not the walk's decision.
5. **No match.** When no row matches, the station has nothing left to do and hands the work on. A router that must always decide ends with a catch-all row (for example C6).

Two tables in the policy file are not routers and are not walked this way. `[gates]` lists the build checks, which all run, in order, on every candidate ([part 07](07-build-loop-and-checks.md)). `[pool]` lists the queue's sort keys, which apply together ([part 03](03-issue-pool-and-dispatcher.md)).

## Configuration contract

These rules hold for every settings TOML file, wherever it lives: the policy defaults, each repository's `.factory/policy.toml` and `.factory/profile.toml`, the host file, the model registry, role definitions, eval suites and scorers.

1. **Shape and content.** `schema_version` is the shape of a file; one the running binary does not know is refused. The policy file's `version` numbers its content; the other files are identified by content hash.
2. **Unknown keys are refused**, with the key and file named, so a misspelt dial cannot silently fall back to its default. A key that is left out takes its default; one that has no default, such as a repository's `data_class`, is refused.
3. **Layers.** A value comes from the most specific level that sets it: the issue (only where a rule allows it, such as the budget), then the repository (`.factory/policy.toml`), then the host file, then the factory-wide value, then the default. A repository may set only the keys listed for `.factory/policy.toml` above. Automation levels, the data class and the autopilot diff limit are the exceptions to the order: the effective level is the lowest of what the repository asks, the host's ceiling and the factory-wide ceiling, the effective data class is the stricter of the repository's and the host's minimum, and the effective diff limit is the lowest value any level sets. A list set at a lower level replaces the one above it. Behind a release gate, the factory-wide `[release_gate]` values replace the factory-wide values of the same name before the lowest is taken; the host file and the repository can still only lower them.
4. **Protections only add.** `protected_paths` is the exception to rule 3: every level adds to the one above, the defaults included, and an empty list removes nothing. The default areas (auth, payments, data migrations, CI workflows, infrastructure) become paths in each repository's profile, which lists the paths of every area or states that the repository has none. Every rule that reads protected paths uses the combined list: the profile's area paths plus the factory-wide, host and repository lists, and `.factory/**` ([part 18](18-repository-profile-and-context.md)).
5. **References resolve.** Every role a registry entry, suite or scorer names has a definition; a role has at most one suite, and every variant a task names has a prompt file; every provider in the registry has a data rule; every repository with a profile has a policy entry, and the environment its profile asks for fits the `[sandbox]` limits. That an entry passed its role's suite is checked from the ledger when its stage rises ([part 13](13-model-registry-and-provider-cron.md)).
6. **One set.** A set is the factory revision the running binary was built from, the host file, and each target repository's `.factory/` at one commit of its default branch, the settings commit. They are checked together before the work starts, and every decision records the factory revision, the target's settings commit (and, when a stricter setting from a newer one applied, that commit and the setting), the host file's hash and the host values it used (the repository's automation ceiling, data-class minimum, diff limit, release gate, label owners and added protected paths, never contacts or quiet hours), and the hash of the settings in force with any change that was waiting, so replay uses the same settings even after the host file changes. If any check fails, that repository's work waits and the person is told; a failing factory-wide set refuses to load and the old one stays, and with no old set the factory does not start. The same checks run in CI on every PR to the factory repository. A target repository runs a check the factory publishes on every PR that touches `.factory/`, onboarding included: it validates the proposed `.factory/` files against the schemas of the factory's latest release, the unknown-key rule and their references inside the repository, and it needs neither the host file nor a `.factory/` on the base. The cross-check with the host file and the running revision happens at `factory setup` and again each time the factory loads the repository's settings; a mismatch holds that repository's work and tells the person.

## Data rules

Which model may see which work is configurable per provider and per repository. One limit is still in the code: the free builder pool (rule 6).

1. Each repository has a data class: public, internal, private or security. A task inherits its repository's class; security items ([part 16](16-security-track.md)) are always class security.
2. Each provider entry lists the classes it may receive, whether it trains on inputs, and how long it retains them.
3. Providers that train on inputs are allowed wherever the policy lists them; the default allows them for public work only.
4. Every model call, including grooming, reflection and pre-checks, only considers models qualified for the role whose provider allows the task's class; with no permitted qualified provider, the item is left unchanged. A gap is never filled by a less-trusted provider: the router climbs to a tier that is allowed. Evaluation jobs may call entries that are not qualified yet, because they are what qualifies them, and so may the two smoke-only cases part 13 names; every other data rule applies to both ([part 13](13-model-registry-and-provider-cron.md)).
5. Every model call records the provider, the class sent and the rule that allowed it.
6. A free builder pool (`[build.source]`) serves only public repositories and never a security issue; merging the policy that names it is the owner's approval of the pool ([part 13](13-model-registry-and-provider-cron.md#model-source)). Until M1-05 brings per-provider rules, the code itself limits the pool to public, non-security work.

## Decision records

Every change to policy, quota rules, routing, sandbox or approval rules carries a decision record in its pull request: the rule before and after, the evidence (run ids), the risk accepted, the approver, the policy version, and when to revisit it. Tuning a model proposes is only a proposal until a person merges it.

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
| PO5 | Policy PR sets `auto_rever = false` under `[watch]` | Refused; the message names the key and the file |
| PO6 | A repository sets `protected_paths = []` | The default and factory-wide protected paths still apply |
| PO7 | Registry entry names a role with no definition | The whole set is refused; the old one stays |
| PO8 | File carries a `schema_version` newer than the binary knows | Refused; the old set stays |
| PO9 | Candidate changes a file under `.factory/` | Refused as a protected change; the factory's own settings proposals go in a separate PR for the owner |
| PO10 | Candidate's branch carries a `.factory/policy.toml` that raises automation | No effect: settings are read from the tip of the default branch |
| PO11 | The owner has never accepted the repository's `.factory/` settings | Ineligible; the owner is asked once, with the settings shown |
| PO12 | `.factory/policy.toml` asks for autopilot above the host's ceiling | The host's ceiling applies; the decision records the value of every level |
| PO13 | `.factory/policy.toml` sets data class public where the host's minimum is internal | Internal applies; work goes only to providers allowed for internal |
| PO14 | A merged PR changes the test command in `.factory/profile.toml` and adds a protected path | The new path applies at the next decision; the accepted test command stays in force, work goes on, and the owner gets one request in the digest |
| PO15 | A feature branch that tasks merge into (P4) carries a `.factory/profile.toml` that drops a protected area; the next task's base commit is on that branch | No effect: the default branch's settings apply to every task of the plan |
| PO16 | The host file and `.factory/policy.toml` both set autopilot for `security_incident`, which `policy/factory.toml` keeps manual | Manual applies and the type never enters shadow; the decision records the value of every level |
| PO17 | `.factory/policy.toml` sets `autopilot_diff_limit = 500`, the host file 100 and `policy/factory.toml` 150 | 100 applies; the decision records the value of every level |
| PO18 | `.factory/policy.toml` sets `label_owners` or `shadow_min_decisions` | Refused as an unknown key; the accepted settings stay in force |
| PO19 | An agent running as the owner's user runs `factory confirm settings` without the password | Refused; the change keeps waiting |
| PO20 | A merged PR changes `.factory/Dockerfile` | The new recipe does not run; the accepted image stays in use until the owner accepts |
| PO21 | A merged PR adds a protected path, which applies by itself; a later one removes it | The path stays protected and the removal waits for the owner |
| PO22 | A merged PR removes Sentry from `sources` and says no deploy event is required | The watch keeps requiring the evidence in force; the change waits for the owner |

## Decisions

- Sandbox maximum: 4 CPU, 8 GB memory and 20 GB disk; 60 minutes per attempt (owner, 2026-12-16).
- Settings live with what they describe: each target repository's in its `.factory/`, the shared defaults, registry and roles in the factory repository, and what one deployment decides or what is personal in the host file on the factory machine; no separate settings repository (owner, 2026-12-21).
- The owner is asked about a settings change only when it weakens a protection or changes what counts as proof; everything else applies by itself within the host file's limits, and nothing pauses while a change waits. This replaces a required code-owner review, which one owner cannot give on their own PRs (owner, 2026-12-31).
- The lowest autopilot diff limit wins, and only the host file says whose labels count (owner, 2026-12-31).
- Format: TOML validated by JSON Schema; the schemas are in the factory repository. The model registry (`registry.toml`, [part 13](13-model-registry-and-provider-cron.md)), repository profiles ([part 18](18-repository-profile-and-context.md)) and people routing ([part 15](15-human-channel.md)) use the same format. There is no second configuration format: the Markdown files beside role definitions and scorers ([part 13](13-model-registry-and-provider-cron.md)) hold prose only, never settings.
- Every router is first-match. Most are walked again after each action; the classifier walks once per output and its size table once, as described under Rule rows.
- Only the owner approves policy PRs for now.
