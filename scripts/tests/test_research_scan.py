"""Tests for scripts/research_scan.py: config, feed parsing, dedupe and digests."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import research_scan as r  # noqa: E402

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"
      xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">
 <title>Channel</title>
 <entry>
  <id>yt:video:NEW1</id>
  <yt:videoId>NEW1</yt:videoId>
  <title>Fresh talk on harnesses</title>
  <published>2026-12-16T20:00:29+00:00</published>
  <media:group>
   <media:description>A talk about Rust harnesses.</media:description>
  </media:group>
 </entry>
 <entry>
  <id>yt:video:OLD1</id>
  <yt:videoId>OLD1</yt:videoId>
  <title>Old news</title>
  <published>2026-01-02T10:00:00+00:00</published>
  <media:group>
   <media:description>Too old.</media:description>
  </media:group>
 </entry>
</feed>
"""

REPO = {
    "full_name": "NVIDIA/auto-ontology",
    "html_url": "https://github.com/NVIDIA/auto-ontology",
    "pushed_at": "2026-12-10T12:00:00Z",
    "description": "Semantic layer for agents.",
    "topics": ["agents", "ontology"],
    "stargazers_count": 20400,
    "license": {"spdx_id": "Apache-2.0"},
}


def fake_get(url, token=None, timeout=30):
    if "feeds/videos.xml" in url:
        return FEED
    if url.startswith("https://api.github.com/repos/"):
        return json.dumps(REPO)
    if url.startswith("https://www.youtube.com/@"):
        return '<link rel="canonical" href="https://www.youtube.com/channel/UCabcDEF123">'
    raise AssertionError(f"unexpected url {url}")


class ResearchScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def config(self, sources):
        path = self.root / "sources.json"
        path.write_text(json.dumps({"sources": sources}), encoding="utf-8")
        return str(path)

    def test_load_config_accepts_both_kinds(self):
        path = self.config([
            {"id": "a", "kind": "youtube-channel", "channel_id": "UCabcDEF123"},
            {"id": "b", "kind": "github-repo", "repo": "owner/name"},
        ])
        self.assertEqual([s["id"] for s in r.load_config(path)], ["a", "b"])

    def test_load_config_rejects_bad_input(self):
        cases = [
            [{"id": "Bad Id", "kind": "github-repo", "repo": "o/n"}],
            [{"id": "a", "kind": "github-repo", "repo": "o/n"},
             {"id": "a", "kind": "github-repo", "repo": "o/m"}],
            [{"id": "a", "kind": "podcast"}],
            [{"id": "a", "kind": "github-repo", "repo": "not-a-repo"}],
            [{"id": "a", "kind": "youtube-channel"}],
            [{"id": "a", "kind": "youtube-channel", "channel_id": "bad",
              "ignore_title_patterns": "nope"}],
            [{"id": "a", "kind": "github-repo", "repo": "o/n", "max_items": 0}],
            [{"id": "a", "kind": "github-repo", "repo": "o/n", "max_items": "3"}],
            [{"id": "a", "kind": "github-repo", "repo": "o/n", "enabled": "yes"}],
            # An invalid regex would otherwise silently disable the source.
            [{"id": "a", "kind": "github-repo", "repo": "o/n",
              "ignore_title_patterns": ["("]}],
            # Wrong types must be a config error, not a traceback.
            [{"id": "a", "kind": "youtube-channel", "channel_id": 42}],
        ]
        for sources in cases:
            with self.subTest(sources=sources):
                with self.assertRaises(r.ConfigError):
                    r.load_config(self.config(sources))

    def test_load_config_rejects_non_object_root(self):
        path = self.root / "list.json"
        path.write_text("[]", encoding="utf-8")
        with self.assertRaises(r.ConfigError):
            r.load_config(str(path))

    def test_parse_rss(self):
        items = r.parse_rss(FEED)
        self.assertEqual([i["id"] for i in items], ["NEW1", "OLD1"])
        self.assertEqual(items[0]["url"], "https://www.youtube.com/watch?v=NEW1")
        self.assertEqual(items[0]["published"], "2026-12-16")
        self.assertEqual(items[0]["description"], "A talk about Rust harnesses.")

    def test_collect_filters_by_date_and_corpus(self):
        source = {"id": "chan", "kind": "youtube-channel", "channel_id": "UCabcDEF123"}
        since = dt.date(2026, 12, 10)
        items = r.collect(source, since, "", 10, get=fake_get)
        self.assertEqual([i["id"] for i in items], ["NEW1"])
        seen = "Earlier issue linked https://youtu.be/NEW1 here"
        self.assertEqual(r.collect(source, since, seen, 10, get=fake_get), [])
        full = "https://www.youtube.com/watch?v=NEW1"
        self.assertEqual(r.collect(source, since, full, 10, get=fake_get), [])

    def test_collect_ignore_patterns_and_max_items(self):
        source = {"id": "chan", "kind": "youtube-channel", "channel_id": "UCabc",
                  "ignore_title_patterns": ["^fresh"]}
        self.assertEqual([i["id"] for i in
                          r.collect(source, dt.date(2026, 1, 1), "", 10, get=fake_get)], ["OLD1"])
        source = {"id": "chan", "kind": "youtube-channel", "channel_id": "UCabc"}
        capped = r.collect(source, dt.date(2026, 1, 1), "", 1, get=fake_get)
        self.assertEqual([i["id"] for i in capped], ["NEW1"])

    def test_collect_repo(self):
        source = {"id": "repo", "kind": "github-repo", "repo": "NVIDIA/auto-ontology"}
        items = r.collect(source, dt.date(2026, 12, 1), "", 10, get=fake_get)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["license"], "Apache-2.0")
        self.assertEqual(items[0]["stars"], 20400)
        self.assertEqual(r.collect(source, dt.date(2026, 12, 1), "github.com/nvidia/auto-ontology",
                                   10, get=fake_get), [])
        # A bare owner/name mention counts too.
        self.assertEqual(r.collect(source, dt.date(2026, 12, 1), "see NVIDIA/auto-ontology",
                                   10, get=fake_get), [])
        # A longer, different repository must not hide it, on either side.
        for mention in ("https://github.com/NVIDIA/auto-ontology-fork",
                        "otherNVIDIA/auto-ontology"):
            with self.subTest(mention=mention):
                self.assertEqual(len(r.collect(source, dt.date(2026, 12, 1), mention,
                                               10, get=fake_get)), 1)
        # Sentence punctuation after the name is not part of it.
        for mention in ("https://github.com/NVIDIA/auto-ontology.",
                        "see NVIDIA/auto-ontology, then this"):
            with self.subTest(mention=mention):
                self.assertEqual(r.collect(source, dt.date(2026, 12, 1), mention,
                                           10, get=fake_get), [])

    def test_dedupe_is_case_sensitive_for_youtube_ids(self):
        source = {"id": "chan", "kind": "youtube-channel", "channel_id": "UCabc"}
        since = dt.date(2026, 12, 10)
        items = r.collect(source, since, "", 10, get=fake_get)
        self.assertEqual([i["id"] for i in items], ["NEW1"])
        # An id that only differs in case is a different video, not a duplicate.
        self.assertEqual(len(r.collect(source, since, "youtu.be/new1", 10, get=fake_get)), 1)
        # A longer id is not a prefix match either.
        self.assertEqual(r.collect(source, since, "youtu.be/NEW1x", 10, get=fake_get), items)

    def test_undated_entries_are_skipped(self):
        feed = FEED.replace("<published>2026-12-16T20:00:29+00:00</published>",
                            "<published>not a date</published>")
        items = r.parse_rss(feed)
        self.assertEqual([i["id"] for i in items], ["OLD1"])

    def test_future_dates_are_skipped(self):
        source = {"id": "chan", "kind": "youtube-channel", "channel_id": "UCabc"}
        items = r.collect(source, dt.date(2026, 1, 1), "", 10, get=fake_get,
                          today=dt.date(2026, 12, 1))
        self.assertEqual([i["id"] for i in items], ["OLD1"])

    def test_source_max_items_wins(self):
        source = {"id": "chan", "kind": "youtube-channel", "channel_id": "UCabc",
                  "max_items": 1}
        self.assertEqual(len(r.collect(source, dt.date(2026, 1, 1), "", 10, get=fake_get)), 1)

    def test_resolve_channel_id(self):
        self.assertEqual(
            r.resolve_channel_id("https://www.youtube.com/@chan", get=fake_get), "UCabcDEF123")

    def test_render_digest(self):
        source = {"id": "ai-engineer", "kind": "youtube-channel", "label": "AI Engineer",
                  "channel_url": "https://www.youtube.com/@aiDotEngineer/videos"}
        items = r.parse_rss(FEED)
        title, body = r.render_digest(source, items, dt.date(2026, 12, 17))
        self.assertEqual(title, "Research digest: AI Engineer (2026-12-17)")
        self.assertIn("## [Fresh talk on harnesses](https://www.youtube.com/watch?v=NEW1)", body)
        self.assertIn("A talk about Rust harnesses.", body)
        self.assertIn("2 new item(s)", body)
        self.assertIn("research-scan.yml", body)

    def test_render_digest_repo_metadata(self):
        source = {"id": "repo", "kind": "github-repo", "label": "auto-ontology",
                  "repo": "NVIDIA/auto-ontology"}
        items = [r.parse_repo("NVIDIA/auto-ontology", REPO)]
        _, body = r.render_digest(source, items, dt.date(2026, 12, 17))
        self.assertIn("★ 20400", body)
        self.assertIn("Apache-2.0", body)
        self.assertIn("agents, ontology", body)

    def test_clip(self):
        self.assertEqual(r.clip("  a\n\n\n\nb  "), "a\n\nb")
        self.assertEqual(r.clip("x" * 20, limit=10), "x" * 9 + "…")

    def test_main_check_ok_and_bad_config(self):
        path = self.config([{"id": "a", "kind": "github-repo", "repo": "o/n"}])
        self.assertEqual(r.main(["--config", path, "--check"]), 0)
        bad = self.root / "bad.json"
        bad.write_text('{"sources": []}', encoding="utf-8")
        self.assertEqual(r.main(["--config", str(bad), "--check"]), 2)

    def test_main_writes_digests(self):
        path = self.config([
            {"id": "chan", "kind": "youtube-channel", "channel_id": "UCabc"},
            {"id": "repo", "kind": "github-repo", "repo": "NVIDIA/auto-ontology"},
        ])
        out = self.root / "out"
        original = r.http_get
        r.http_get = fake_get
        try:
            code = r.main(["--config", path, "--out-dir", str(out),
                           "--since", "2026-12-10", "--today", "2026-12-17"])
        finally:
            r.http_get = original
        self.assertEqual(code, 0)
        digest = json.loads((out / "digests" / "chan.json").read_text(encoding="utf-8"))
        self.assertEqual(digest["title"], "Research digest: chan (2026-12-17)")
        self.assertEqual([i["id"] for i in digest["items"]], ["NEW1"])
        self.assertTrue((out / "digests" / "repo.json").exists())

    def test_main_refuses_to_reuse_a_digest_directory(self):
        path = self.config([{"id": "chan", "kind": "youtube-channel", "channel_id": "UCabc"}])
        out = self.root / "out"
        (out / "digests").mkdir(parents=True)
        (out / "digests" / "chan.json").write_text("{}", encoding="utf-8")
        self.assertEqual(r.main(["--config", path, "--out-dir", str(out),
                                 "--since", "2026-12-10", "--today", "2026-12-17"]), 2)

    def test_main_fails_when_every_source_fails(self):
        path = self.config([
            {"id": "a", "kind": "github-repo", "repo": "o/n"},
            {"id": "b", "kind": "github-repo", "repo": "o/m", "enabled": False},
        ])

        def broken(*args, **kwargs):
            raise OSError("network down")

        original = r.http_get
        r.http_get = broken
        try:
            self.assertEqual(r.main(["--config", path, "--out-dir", str(self.root / "o")]), 1)
        finally:
            r.http_get = original


if __name__ == "__main__":
    unittest.main()
