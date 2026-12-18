#!/usr/bin/env python3
"""Scan research sources for new items and render one digest per source.

Sources live in .github/research-sources.json: YouTube channels (read from
their public RSS feed) and GitHub repositories (read from the REST API).

Dedupe is by the permanent record, not a state file: an item is skipped when
its URL (or repository path) already appears in an existing research issue,
so a lost run or a deleted issue self-heals on the next run.

  python3 scripts/research_scan.py --check
      Validate the source config and print it. No network.

  python3 scripts/research_scan.py --out-dir out --corpus corpus.txt
      Fetch every enabled source, keep items published since --since (default
      7 days ago) that are not in the corpus (all existing research issues'
      text, one item per line is enough), and write one JSON digest per source
      to out/digests/<source>.json as {"title", "body", "items"}.

Exit 0 on success, 2 on a config error. A source that fails to fetch is
reported on stderr and skipped; it does not fail the run.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CONFIG = os.path.join(ROOT, ".github", "research-sources.json")
DEFAULT_MAX_ITEMS = 10
DEFAULT_DESCRIPTION_CHARS = 1200

ATOM = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/"}
CHANNEL_ID = re.compile(r'"channelId":"(UC[A-Za-z0-9_-]+)"')
CANONICAL = re.compile(r'canonical" href="https://www\.youtube\.com/channel/(UC[A-Za-z0-9_-]+)"')
KINDS = ("youtube-channel", "github-repo")
# A match only counts on whole identifiers: no longer id on either side.
ID_EDGE = r"[A-Za-z0-9_-]"
# Sentence punctuation after a repository path is not part of the name.
REPO_EDGE = (r"(?<![A-Za-z0-9_.-])", r"(?![A-Za-z0-9_-]|\.[A-Za-z0-9_-])")


class ConfigError(Exception):
    pass


def load_config(path):
    """Read and validate the sources file. Returns a list of source dicts."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ConfigError("the sources file must be a JSON object")
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ConfigError("sources must be a non-empty list")
    seen = set()
    out = []
    for index, source in enumerate(sources):
        where = f"sources[{index}]"
        if not isinstance(source, dict):
            raise ConfigError(f"{where} must be an object")
        ident = source.get("id")
        if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", ident or ""):
            raise ConfigError(f"{where}.id must be lowercase letters, digits and dashes")
        if ident in seen:
            raise ConfigError(f"duplicate source id {ident!r}")
        seen.add(ident)
        kind = source.get("kind")
        if kind not in KINDS:
            raise ConfigError(f"{where}.kind must be one of {', '.join(KINDS)}")
        if kind == "youtube-channel":
            if not (source.get("channel_id") or source.get("channel_url")):
                raise ConfigError(f"{where} needs channel_id or channel_url")
            channel_id = source.get("channel_id")
            if channel_id is not None and (
                    not isinstance(channel_id, str)
                    or not re.fullmatch(r"UC[A-Za-z0-9_-]+", channel_id)):
                raise ConfigError(f"{where}.channel_id must look like UC...")
        else:
            repo = source.get("repo")
            if not isinstance(repo, str) or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo or ""):
                raise ConfigError(f"{where}.repo must be owner/name")
        if "enabled" in source and not isinstance(source["enabled"], bool):
            raise ConfigError(f"{where}.enabled must be true or false")
        if "max_items" in source:
            limit = source["max_items"]
            if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
                raise ConfigError(f"{where}.max_items must be a positive integer")
        patterns = source.get("ignore_title_patterns", [])
        if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
            raise ConfigError(f"{where}.ignore_title_patterns must be a list of strings")
        for pattern in patterns:
            try:
                re.compile(pattern)
            except re.error as error:
                raise ConfigError(f"{where}.ignore_title_patterns: {pattern!r}: {error}") from error
        out.append(source)
    return out


def http_get(url, token=None, timeout=30):
    headers = {"User-Agent": "software-factory-research-scan"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")


def resolve_channel_id(channel_url, get=http_get):
    page = get(channel_url)
    match = CANONICAL.search(page) or CHANNEL_ID.search(page)
    if not match:
        raise ConfigError(f"could not find a channel id on {channel_url}")
    return match.group(1)


def parse_rss(text):
    """Parse a YouTube channel feed into items, newest first."""
    root = ET.fromstring(text)
    items = []
    for entry in root.findall("a:entry", ATOM):
        video_id = entry.findtext("a:id", default="", namespaces=ATOM)
        title = entry.findtext("a:title", default="", namespaces=ATOM) or ""
        published = entry.findtext("a:published", default="", namespaces=ATOM) or ""
        description = entry.findtext("m:group/m:description", default="", namespaces=ATOM) or ""
        video_id = video_id.removeprefix("yt:video:")
        if not video_id:
            continue
        try:
            when = dt.datetime.fromisoformat(published.replace("Z", "+00:00"))
        except ValueError:
            # An undated entry cannot be filtered, so it is dropped instead of
            # being treated as new today.
            print(f"research_scan: no usable date for video {video_id}; skipped",
                  file=sys.stderr)
            continue
        items.append({
            "id": video_id,
            "title": title,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "published": when.date().isoformat(),
            "description": description,
        })
    return items


def parse_repo(repo, payload):
    return {
        "id": payload.get("full_name") or repo,
        "title": payload.get("full_name") or repo,
        "url": payload.get("html_url") or f"https://github.com/{repo}",
        "published": (payload.get("pushed_at") or "")[:10],
        "description": payload.get("description") or "",
        "topics": payload.get("topics") or [],
        "stars": payload.get("stargazers_count"),
        "license": (payload.get("license") or {}).get("spdx_id") or "",
    }


def is_seen(item, corpus):
    """True when the corpus already mentions this item.

    Matches are bounded so a mention of ``owner/name-fork`` does not hide
    ``owner/name``. YouTube ids are case sensitive; repository paths are not.
    """
    url = item["url"]
    if url.startswith("https://www.youtube.com/watch?v="):
        video_id = item["id"]  # never lowercased: YouTube ids are case sensitive
        for needle in (f"youtu.be/{video_id}", f"watch?v={video_id}"):
            if re.search(rf"(?<!{ID_EDGE})" + re.escape(needle) + rf"(?!{ID_EDGE})", corpus):
                return True
        return False
    path = re.sub(r"^https?://(www\.)?github\.com/", "", url).strip("/")
    left, right = REPO_EDGE
    return re.search(left + re.escape(path) + right, corpus, re.IGNORECASE) is not None


def clip(text, limit=DEFAULT_DESCRIPTION_CHARS):
    text = re.sub(r"\n{3,}", "\n\n", (text or "").strip())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def collect(source, since, corpus, max_items, get=http_get, token=None, today=None):
    """Return the new items for one source, newest first."""
    today = today or dt.date.today()
    kind = source["kind"]
    if kind == "youtube-channel":
        channel_id = source.get("channel_id") or resolve_channel_id(source["channel_url"], get=get)
        feed = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
        items = parse_rss(feed)
    else:
        payload = json.loads(get(f"https://api.github.com/repos/{source['repo']}", token=token))
        items = [parse_repo(source["repo"], payload)]
    patterns = [re.compile(p, re.IGNORECASE) for p in source.get("ignore_title_patterns", [])]
    limit = min(source.get("max_items", max_items), max_items)
    new = []
    seen_ids = set()
    for item in items:
        if item["id"] in seen_ids:
            continue
        seen_ids.add(item["id"])
        published = item.get("published") or ""
        if not published:
            print(f"research_scan: {source['id']}: skipping {item['id']} without a date",
                  file=sys.stderr)
            continue
        if published < since.isoformat():
            continue
        if published > today.isoformat():
            # Clock skew or a bad feed date: not provably new, so it is dropped.
            print(f"research_scan: {source['id']}: skipping {item['id']} dated in the future",
                  file=sys.stderr)
            continue
        if any(pattern.search(item["title"]) for pattern in patterns):
            continue
        if is_seen(item, corpus):
            continue
        new.append(item)
        if len(new) >= limit:
            break
    return new


def render_digest(source, items, today):
    label = source.get("label") or source["id"]
    kind = source["kind"]
    title = f"Research digest: {label} ({today.isoformat()})"
    link = source.get("channel_url")
    if not link and source.get("repo"):
        link = f"https://github.com/{source['repo']}"
    if not link:
        link = items[0]["url"] if items else ""
    headline = f"Daily scan of [{label}]({link}) ({kind})." if link else f"Daily scan of {label} ({kind})."
    lines = [
        f"{headline} {len(items)} new item(s) not mentioned in an earlier research issue.",
        "",
    ]
    for item in items:
        lines.append(f"## [{item['title']}]({item['url']})")
        meta = [item.get("published") or "unknown date"]
        if item.get("stars") is not None:
            meta.append(f"★ {item['stars']}")
        if item.get("license"):
            meta.append(item["license"])
        if item.get("topics"):
            meta.append(", ".join(item["topics"][:8]))
        lines += [f"_{' · '.join(meta)}_", ""]
        description = clip(item.get("description", ""))
        if description:
            lines += [description, ""]
    lines += [
        "---",
        "",
        "Filed by the daily research scan (`.github/workflows/research-scan.yml`)."
        " The agent read follows as a comment.",
    ]
    return title, "\n".join(lines)


def read_corpus(paths):
    chunks = []
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as handle:
            chunks.append(handle.read())
    return "\n".join(chunks)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--check", action="store_true", help="validate the config and print sources")
    parser.add_argument("--out-dir", help="write digests to <out-dir>/digests/")
    parser.add_argument("--corpus", action="append", default=[],
                        help="text file with existing research issue text (repeatable)")
    parser.add_argument("--since", help="ISO date; default 7 days ago")
    parser.add_argument("--max-items", type=int, default=DEFAULT_MAX_ITEMS)
    parser.add_argument("--today", help="ISO date to use in titles (testing)")
    args = parser.parse_args(argv)

    try:
        sources = load_config(args.config)
    except (ConfigError, OSError, json.JSONDecodeError) as error:
        print(f"research_scan: {error}", file=sys.stderr)
        return 2

    if args.check:
        for source in sources:
            print(f"{source['id']}: {source['kind']} "
                  f"{source.get('channel_url') or source.get('repo')}")
        print(f"{len(sources)} source(s) OK")
        return 0

    if not args.out_dir:
        parser.error("--out-dir is required unless --check")
    if args.max_items < 1:
        parser.error("--max-items must be a positive integer")
    try:
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        since = (dt.date.fromisoformat(args.since) if args.since
                 else today - dt.timedelta(days=7))
    except ValueError as error:
        parser.error(f"--since/--today must be ISO dates: {error}")
    corpus = read_corpus(args.corpus) if args.corpus else ""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    digests = os.path.join(args.out_dir, "digests")
    # A fresh directory per run: a stale digest from an earlier run must never
    # be filed again because this run had nothing new for that source.
    if os.path.isdir(digests) and os.listdir(digests):
        print(f"research_scan: {digests} is not empty; refusing to mix runs",
              file=sys.stderr)
        return 2
    os.makedirs(digests, exist_ok=True)
    written = 0
    attempted = failed = 0
    taken = []  # urls already digested in this run, so sources cannot overlap
    for source in sources:
        if source.get("enabled", True) is False:
            continue
        attempted += 1
        try:
            items = collect(source, since, "\n".join([corpus, *taken]), args.max_items,
                            get=http_get, token=token, today=today)
        except Exception as error:  # one bad source must not fail the run
            print(f"research_scan: {source['id']}: {error}", file=sys.stderr)
            failed += 1
            continue
        if not items:
            print(f"{source['id']}: nothing new")
            continue
        taken.extend(item["url"] for item in items)
        title, body = render_digest(source, items, today)
        with open(os.path.join(digests, f"{source['id']}.json"), "w", encoding="utf-8") as handle:
            json.dump({"title": title, "body": body, "items": items}, handle, indent=2)
        written += 1
        print(f"{source['id']}: {len(items)} new item(s)")
    print(f"{written} digest(s) written")
    if attempted and failed == attempted:
        # Every source broke: a green run would hide that the scan is dead.
        print("research_scan: every enabled source failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
