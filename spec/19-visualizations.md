# 19 Visualizations

Two read-only views let anyone see the factory at a glance: a static Kanban of every issue, and an animated factory map with live statistics that zooms from the whole factory into each station and down to a single issue. Both read only the state files the ledger exports; neither can change anything.

## Responsibility

- **Owns:** the state-file format, the Kanban page, the zoomable factory map, and redaction of sensitive items.
- **Does not own:** any state or decision. Changes are made through GitHub labels or chat commands ([part 15](15-human-channel.md)).

## State files

The ledger ([part 11](11-ledger.md)) exports these after every change, atomically (write to a temporary file, then rename):

| File | Holds |
| --- | --- |
| `state/issues.json` | Every open and recently closed issue: title, type, priority with its meaning, station, lane, waiting-on, age, model tier in use |
| `state/lanes.json` | Each lane: task, station, status (running, waiting, stuck, repair), claimed files, checkpoint age |
| `state/stats.json` | Per station and per window (today, 7 days, 30 days): waiting, in progress, throughput, median time, pass rate, cost, human minutes, rule-row match counts |
| `state/events/<date>.jsonl` | The day's events, for replaying journeys |
| `state/meta.json` | Export time, the ledger sequence it was built from, policy version, schema version |

Security-class items are exported redacted: a placeholder title, no paths, no evidence.

Exports never include credentials, raw provider payloads, raw prompts or host file paths. A rebuild from the ledger at the same sequence produces the same files, byte for byte.

**Output safety.** Every view, export and digest is tested with hostile input: terminal control characters, HTML and script payloads, JSON embedding, forged log lines, oversized fields and secret-like strings. Issue titles and comments are always escaped, never rendered as markup.

## View 1: Kanban (static)

1. A static HTML page generated from `issues.json` and `lanes.json` on every export, with no server logic and no write actions.
2. Columns follow the route: Intake, Triage, Pool, Spec, Ready for development, Build, Review, Merge queue, Watch, Done. Two extra columns sit first so they are never missed: **Waiting on you** and **Stuck (Maestro)**.
3. Each card shows the title, type, priority with its meaning, lane, model tier, age, and what it waits on; it links to the GitHub issue and to its journey replay.
4. Filters: repository, type, priority, waiting on you. It works on a phone first.

## View 2: Factory map (animated, zoomable)

The same visual language as the issue-journeys page: stations, router diamonds, lanes that split and rejoin, Maestro tags on stuck lanes.

| Level | Shows | Click to |
| --- | --- | --- |
| L0 Factory | The whole route with live tokens for real issues; each station shows waiting, in progress, throughput, median time and cost for the chosen window | Open a station or service |
| L1 Station | That station's own diagram: its rule table with match counts, current items, and its internal steps, for example Build's lanes, ladder rungs with counts and check pass rates, or Maestro's ladder with how often each rung succeeded | Open a lane, a rule row or an issue |
| L2 Issue | The animated replay of one issue's real journey from its events, with each decision card, as in the journeys page | Jump to any step |

**Interaction**

- Zooming animates from the clicked part into its diagram; a breadcrumb (Factory, Build, Lane B) and the back gesture return.
- A window switch: live, today, 7 days, 30 days.
- Explainers: every station, router and service opens its "how it decides" panel. The rule rows in it are generated from the part specs' rule tables (`scripts/build_index_rules.py`, checked in CI), so they never drift; the surrounding explanations are hand-written and reviewed.
- Mobile-first: vertical map with a bottom sheet on phones, horizontal with an anchored panel on laptops.
- Live mode re-reads the state files every 10 seconds and animates only what changed.

## Who does the work

A static site generator run by the control plane on each export; the map is a client-side page that reads the state files.

## People

Never asked. These views reduce how often people need to ask the factory anything.

## Never

- Write to the ledger, GitHub or any state.
- Show security-class details, secrets or private evidence beyond what the viewer is allowed to see.
- Compute statistics differently from the ledger: all numbers come from `stats.json`.

## Failure and recovery

Stale state files (export older than 2 minutes): both views show a visible "data is N minutes old" banner. Schema mismatch: the views show the last good export and the banner.

## Dials

Refresh interval (10 seconds); windows offered; repositories shown; redaction rules per data class; which Tailscale identities may open the views.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| VZ1 | An issue moves to Review | Kanban and map show it within one export cycle |
| VZ2 | A security-class item exists | Shown redacted in both views |
| VZ3 | Click Build on the map | Zooms to Build with lane, rung and check counts equal to the ledger's |
| VZ4 | Open an issue's replay | Steps and rule ids match its ledger events exactly |
| VZ5 | Export stops for 5 minutes | Banner shows the data is 5 minutes old |
| VZ6 | Opened on a 390-pixel-wide phone | Fully usable: vertical map, bottom sheet, readable Kanban |
| VZ7 | Issue title contains a script tag | Shown as text in both views |
| VZ8 | State files rebuilt from the ledger | Identical to the last export at that sequence |
| VZ9 | Job with recorded model calls | Card shows estimated token cost and minutes; `stats.json` totals match the ledger |

## Decisions

- Both views are served privately from the factory host over loopback or Tailscale only. There is no public mode and no password login; only the owner opens them for now.
- Later, roles can be given their own filtered views; community reporters see only their own items' status.
- Each Kanban card shows the job's estimated token cost (priced from the registry, whether or not plan quota paid) and minutes, from M1; the daily digest totals them (owner, 2026-12-14).
