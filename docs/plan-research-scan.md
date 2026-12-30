# Research scan

Status: manual only. The daily schedule ran from 2026-12-18 to 2026-12-22 and the
owner turned it off: it filed six digests in four days and nobody acted on one.
Start it by hand when you want a digest (`.github/workflows/research-scan.yml`,
Run workflow). A model key is optional.

## What it does

When started by hand, one GitHub Actions run:

1. Reads every existing issue labelled `research` into a corpus file.
2. Scans each source in `.github/research-sources.json` for items published in
   the last 7 days that the corpus does not already mention.
3. Files **one issue per source** labelled `research` with the new items, their
   links and descriptions.
4. Runs `jcode run` on a short prompt to write a **research read** (relevance to
   the factory, ideas, what to verify, roadmap verdict) and posts it as a
   comment on that issue.

Sources today: the [In The World of AI](https://www.youtube.com/@intheworldofai/videos)
and [AI Engineer](https://www.youtube.com/@aiDotEngineer/videos) YouTube channels,
plus the NVIDIA/auto-ontology repository.

## Why it is shaped this way

- **No state file.** Dedupe is against the permanent record (the text of existing
  research issues). A lost run, a deleted issue or a fresh runner all self-heal;
  nothing can drift. The cost is one paginated GitHub API read per run (the corpus
  is never truncated at an arbitrary issue count), and identifier matches are
  bounded so `owner/name-fork` does not hide `owner/name`.
- **RSS, not scraping.** A channel's public feed
  (`youtube.com/feeds/videos.xml?channel_id=...`) is small, stable, and carries
  title, date and description. Channel ids are the `UC...` values, recorded in the
  config so no HTML is parsed.
- **No video or audio download.** The description usually names the project and
  the idea; that is enough to file a pointer. Subtitles could be added later
  (yt-dlp) but YouTube rate-limits subtitle fetches (HTTP 429 was observed while
  designing this), so it is not on the critical path.
- **One issue per source per run, not per item.** Keeps the issue list readable
  and batches the owner's attention, which the "respectful of human time" goal
  asks for. Items are sections inside.
- **Issues before reads.** Filing is deterministic and cheap; the agent read is
  best effort (`continue-on-error`) and can fail without losing the pointers.
- **The agent is advisory.** It writes a comment; it never edits the spec, opens
  PRs, or decides the roadmap. Rules and the owner do that.
- **Public repositories only.** A job on a public repo with a model
  secret could leak that secret if a scanned item contained a prompt injection.
  The agent runs with `--tool-profile none` so it cannot act on injected text, the
  digest is fenced and labelled as untrusted data, and the step is the only place
  the model key is in scope (it holds no GitHub token, and checkout does not
  persist one). Keep private repositories out of this workflow (scan them from
  the private factory host instead). Agent stderr is never published: failures
  are reported as a warning without the text.

## Model access

`jcode run` needs a provider login. On a runner, set one of these repository
secrets, whichever provider you use: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, or
`OPENAI_COMPAT_API_KEY` for a custom endpoint. Optional repository variables:

| Variable | Default | Meaning |
| --- | --- | --- |
| `RESEARCH_MODEL_PROVIDER` | `auto` | passed as `--provider` |
| `RESEARCH_MODEL` | provider default | passed as `--model` |
| `RESEARCH_MODEL_API_BASE` | unset | base URL of any OpenAI-compatible endpoint |
| `JCODE_VERSION` | latest release | release tag pinned for the installer |

The CLI is installed from a pinned release archive whose SHA-256 is checked
against the release's `SHA256SUMS`, not from an installer piped into bash.

With `RESEARCH_MODEL_API_BASE` set the provider becomes `openai-compatible`, which
accepts any model name, so `RESEARCH_MODEL` can be whatever the endpoint serves
(vLLM, Ollama, OpenRouter, a gateway). `OPENAI_COMPAT_API_KEY` is then required.
Without any key the scan still files issues and the agent steps are skipped
entirely (`AGENT_KEY_SET` gates them), so a run without a key is green, not red.
Pin `JCODE_VERSION` if you want the installed CLI to be reproducible.

## Adding a source

Edit `.github/research-sources.json`:

```json
{ "id": "some-channel", "kind": "youtube-channel", "label": "Some Channel",
  "channel_url": "https://www.youtube.com/@somechannel/videos",
  "channel_id": "UC...", "max_items": 10,
  "ignore_title_patterns": ["#shorts"] }
```

or for a repository:

```json
{ "id": "some-repo", "kind": "github-repo", "repo": "owner/name" }
```

`channel_id` is optional: without it the script resolves the id from the channel
page. Set `"enabled": false` to pause a source. Run
`python3 scripts/research_scan.py --check` to validate, or dispatch the workflow
with `dry_run` to fetch and inspect digests without filing anything.

## Noise controls

- `ignore_title_patterns` per source drops recurring formats (shorts). Patterns
  are validated (and compiled) by `--check`, so a typo cannot silently disable a
  source.
- `max_items` caps one digest, per source or globally.
- Items without a usable date are skipped rather than treated as new; future
  dates are clamped to today.
- Description text is clipped (1200 chars) and kept as data, so sponsor blocks do
  not become claims; the agent prompt says to ground claims in the digest only.
- Dedupe covers repeats across days and across sources.

## Follow-ups (not done)

- Subtitle transcripts for videos whose description names no project (watch the
  429s, back off, cache by video id).
- A per-item split into separate issues once volume makes batching unhelpful.
- A `research/` index page in `index.html` if the label list gets long.
- Auto-closing a digest issue when every item was mentioned elsewhere.
