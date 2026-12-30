<a id="readme-top"></a>

<div align="center">

<a href="https://luandro.github.io/software-factory/">
  <img src="docs/assets/factory-flow.svg" alt="Animated overview: issues move from intake through classify, spec, plan, sandboxed lanes, review, merge and a 24-hour watch, with every step written to the ledger" width="100%">
</a>

<h1>Software Factory</h1>

<p>
  <b>Turn issues into small, verified pull requests, without a person in every turn.</b>
  <br>
  Rules decide, models do bounded work in sandboxes, and you are asked only what is yours to decide.
  <br><br>
  <a href="https://luandro.github.io/software-factory/"><b>Open the interactive tour »</b></a>
  <br><br>
  <a href="spec.md">Read the spec</a>
  ·
  <a href="GOALS.md">Goals</a>
  ·
  <a href="spec/milestones.md">Milestones</a>
  ·
  <a href="GLOSSARY.md">Glossary</a>
</p>

<p>
  <a href="https://github.com/luandro/software-factory/actions/workflows/architecture.yml"><img alt="Spec checks" src="https://github.com/luandro/software-factory/actions/workflows/architecture.yml/badge.svg"></a>
  <a href="https://github.com/luandro/software-factory/actions/workflows/research-scan.yml"><img alt="Research scan" src="https://github.com/luandro/software-factory/actions/workflows/research-scan.yml/badge.svg"></a>
  <a href="https://luandro.github.io/software-factory/"><img alt="GitHub Pages" src="https://img.shields.io/badge/tour-GitHub%20Pages-2563eb"></a>
  <img alt="Status" src="https://img.shields.io/badge/status-walking%20skeleton-a15c00">
  <img alt="Control plane" src="https://img.shields.io/badge/control%20plane-Rust-b7410e">
</p>

</div>

<details>
  <summary><b>Table of contents</b></summary>
  <ol>
    <li><a href="#about-the-project">About the project</a></li>
    <li><a href="#how-it-works">How it works</a></li>
    <li><a href="#built-with">Built with</a></li>
    <li><a href="#getting-started">Getting started</a></li>
    <li><a href="#repository-map">Repository map</a></li>
    <li><a href="#research-scan">Research scan</a></li>
    <li><a href="#roadmap">Roadmap</a></li>
    <li><a href="#contributing">Contributing</a></li>
    <li><a href="#acknowledgments">Acknowledgments</a></li>
  </ol>
</details>

## About the project

The Software Factory turns issues from people, Sentry, a maintenance cron and security alerts into small, verified pull requests, and merges them without a human in each turn. A person is called only when a decision is genuinely theirs: intent, taste, risky approvals.

This repository is the **blueprint**: the single source of truth for how the factory behaves. The code that runs it lives in `transistir/factory-runtime` (private for now).

The design follows five goals, in order; when a choice is unclear, the higher goal wins ([GOALS.md](GOALS.md)):

1. **Safe.** Never sacrifice quality. Escalate or wait, never downgrade. Nothing certifies its own work.
2. **Autonomous.** People decide intent and risky approvals; the factory runs the loop.
3. **Economical.** Least plan quota per accepted change. Plans, not money.
4. **Respectful of human time.** Few, batched, self-contained messages, each with a recommendation; never the same question twice.
5. **General.** Any repository joins with a profile and a policy entry, with no code changes.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## How it works

The animation above follows three issues through the loop. Each station is one part of the [spec](spec/README.md):

| Station | What happens | Spec |
| --- | --- | --- |
| Intake | One front door; every request is recorded before work starts | [01](spec/01-intake-and-sources.md), [02](spec/02-triage-router.md) |
| Classify | Written rules set type, priority (P0–P3) and size (S/M/L); a model's proposal counts only above the confidence floor, never for P0 | [04](spec/04-classifier-router.md) |
| Spec | An agreed, testable spec; you approve features before any code exists | [05](spec/05-spec-loop.md) |
| Plan | The smallest tasks, one lane each, with declared files | [06](spec/06-planner-router.md) |
| Lanes | Each task builds in a fresh sandbox with no credentials, then pinned checks verify it | [07](spec/07-build-loop-and-checks.md), [17](spec/17-execution-environment.md) |
| Review | Independent reviewers picked by rules; a credible finding sends the lane back for repair | [08](spec/08-review-loop.md) |
| Merge | One pull request at a time, re-tested on the newest main; protected areas need you | [09](spec/09-merge-router-and-queue.md) |
| Watch | 24 hours after each merge, with a revert ready; automatic revert is switched on per type | [10](spec/10-watch.md) |
| Learn | Reflection and scores feed better routing | [13](spec/13-model-registry-and-provider-cron.md), [18](spec/18-repository-profile-and-context.md) |
| Maestro | Detects stuck work and recovers it from the last checkpoint | [14](spec/14-maestro.md) |
| Ledger | SQLite, append-only; every step is an event, and every decision can be replayed | [11](spec/11-ledger.md) |

Want the whole picture? The [detailed loop diagram](spec/diagrams/00-architecture-loop.svg) and the [architecture map](spec/diagrams/00-architecture-map.svg) show every component, and the [interactive tour](https://luandro.github.io/software-factory/) walks five stories step by step.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Built with

| Layer | Choice |
| --- | --- |
| Control plane | Rust (Cargo workspace), CLI `factory` |
| Ledger | SQLite in WAL mode, one writer, nightly backup to Cloudflare R2 |
| Config | TOML policy file, model registry, repository profiles, role definitions and eval suites, validated by JSON Schema |
| Workers | One fresh sandbox per attempt, broker-only egress, no credentials |
| Harnesses | Claude Code, Codex, OpenCode, and [Freehand](https://github.com/microsoft/FreeHand) for frontier models |
| Human channel | Telegram first, GitHub as the permanent record |

The full stack, with what is decided and what is still open, is in [docs/stack.md](docs/stack.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Getting started

The blueprint is plain Markdown plus a few generators that keep the diagrams and the interactive tour in sync with the spec.

### Prerequisites

- Python 3 (standard library only)

### Read

1. [GOALS.md](GOALS.md): what the factory is for.
2. [spec.md](spec.md): purpose, architecture and the global invariants.
3. [spec/README.md](spec/README.md): the 20 parts, each with rule tables, fixtures and decisions.
4. [GLOSSARY.md](GLOSSARY.md): the words used everywhere.

### Check your changes

```sh
git clone https://github.com/luandro/software-factory.git
cd software-factory
python3 scripts/render_architecture.py --check   # diagrams match architecture/model.json
python3 scripts/build_index_rules.py --check     # the tour's rule tables match spec/
python3 -m unittest discover scripts/tests       # generator tests
```

Run `python3 scripts/build_index_rules.py` without `--check` to regenerate the tour's rule tables after editing a rule table in `spec/`.

### Preview the tour locally

```sh
python3 -m http.server 8000
# open http://localhost:8000/
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Repository map

```text
spec.md                 the entry point: purpose, goals, invariants
spec/                   20 part specs, milestones, diagrams
GOALS.md, GLOSSARY.md   tie-breaking goals and shared vocabulary
architecture/model.json source of the generated architecture map (SVG, and Mermaid text for LLMs)
docs/                   stack, development plan, assets
index.html              the interactive tour served on GitHub Pages
scripts/                generators and their tests
.github/research-sources.json  sources read by the research scan
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Research scan

A GitHub Action that you start by hand (`.github/workflows/research-scan.yml`, Run workflow) reads the sources in [.github/research-sources.json](.github/research-sources.json): the [In The World of AI](https://www.youtube.com/@intheworldofai/videos) and [AI Engineer](https://www.youtube.com/@aiDotEngineer/videos) channels through their public RSS feeds, plus the [NVIDIA/auto-ontology](https://github.com/NVIDIA/auto-ontology) repository through the API.

For each source it files one issue labelled `research` with the items published in the last 7 days that no earlier research issue mentions, then an agent posts a short research read as a comment: relevance to the factory, ideas worth adopting, what to verify, and whether it is a roadmap candidate. The agent is advisory; it never edits the spec or opens pull requests.

- Dedupe is against the permanent record (the text of existing `research` issues), so there is no state file to drift.
- One issue per source per run, so the owner's attention stays batched.
- `python3 scripts/research_scan.py --check` validates the config; dispatch the workflow with `dry_run` to inspect digests without filing anything.
- Design notes: [docs/plan-research-scan.md](docs/plan-research-scan.md). Optional model settings (`RESEARCH_MODEL`, `RESEARCH_MODEL_API_BASE`) and their secrets are documented there.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Roadmap

| Milestone | Scope |
| --- | --- |
| SK Walking skeleton | One labelled issue on the pilot through the thinnest form of every stage; the owner merges by hand |
| M0 Foundations | Ledger, policy file, repository profile, role definitions, factory fork, effect log, permit gate, credential broker |
| M1 Shadow routing | Intake, triage, classifier and pool live on the pilot; decisions recorded, no code changed |
| M2 Build and verify | One lane: build loop, checks, checkpoints, basic Maestro; the owner merges |
| M3 Spec and review | Spec loop, review loop, human channel |
| M4 Lanes and merge queue | Parallel lanes, merge router in shadow, watch and revert |
| M5 Autopilot | Autopilot by owner grant, type by type, with automatic demotion on regression |

Gates for each milestone are in [spec/milestones.md](spec/milestones.md); open work is tracked in [issues](https://github.com/luandro/software-factory/issues).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Contributing

The spec is the single source of truth, so changes are deliberate:

1. Open an issue or a branch describing the change.
2. Edit the spec and run the three checks above.
3. Open a pull request. CI runs the same checks, and the owner reviews every change to the spec ([CODEOWNERS](.github/CODEOWNERS)).

Keep the plain style: short sentences, one idea each, and a rule table or fixture for every behaviour.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Acknowledgments

- README layout adapted from [Best-README-Template](https://github.com/othneildrew/Best-README-Template).
- [Freehand](https://github.com/microsoft/FreeHand), [Mermaid](https://mermaid.js.org/) and [Shields.io](https://shields.io/).

<p align="right">(<a href="#readme-top">back to top</a>)</p>
