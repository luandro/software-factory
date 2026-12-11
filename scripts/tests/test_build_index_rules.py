"""Tests for scripts/build_index_rules.py: good and broken fixtures."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_index_rules as b  # noqa: E402

TABLES = [("triage", "02-triage.md", "Decision rules", "Triage", "first")]

SPEC = """# Triage

## Decision rules

| Id | If | Then |
| --- | --- | --- |
| TR0 | Item written by a person | Skip triage ([part 01](01-intake.md)) |
| TR1 | Duplicate `a\\|b` | **Close** |

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| TG1 | x | y |
"""

PAGE = """<script>
{begin}
{end}
const SPEC={{triage:['02','02-triage.md']}};
const ISS=[{{steps:[{{at:'triage',g:1,t:'triage',m:['TR1'],ln:{{A:['x']}}}}]}}];
</script>
""".format(begin=b.BEGIN, end=b.END)


class BuildIndexRulesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "spec").mkdir()
        (self.root / "spec" / "02-triage.md").write_text(SPEC)
        (self.root / "index.html").write_text(PAGE)

    def tearDown(self):
        self.tmp.cleanup()

    def run_build(self, check=False):
        return b.run(self.root, check, TABLES)

    def test_build_then_check_passes(self):
        self.run_build()
        page = (self.root / "index.html").read_text()
        self.assertIn('["TR0", "Item written by a person", "Skip triage (part 01)"]', page)
        self.assertIn('["TR1", "Duplicate a|b", "Close"]', page)
        self.assertNotIn("TG1", page)
        self.assertIn("OK", self.run_build(check=True))

    def test_check_fails_when_spec_changes(self):
        self.run_build()
        spec = self.root / "spec" / "02-triage.md"
        spec.write_text(spec.read_text().replace("Skip triage", "Skip it"))
        with self.assertRaisesRegex(b.BuildError, "STALE"):
            self.run_build(check=True)

    def test_check_fails_when_page_edited_by_hand(self):
        self.run_build()
        page = self.root / "index.html"
        page.write_text(page.read_text().replace("Close", "Keep open"))
        with self.assertRaisesRegex(b.BuildError, "STALE"):
            self.run_build(check=True)

    def test_unknown_story_id_fails(self):
        page = self.root / "index.html"
        page.write_text(page.read_text().replace("m:['TR1']", "m:['TR9']"))
        with self.assertRaisesRegex(b.BuildError, "lights TR9"):
            self.run_build()

    def test_unknown_story_table_fails(self):
        page = self.root / "index.html"
        page.write_text(page.read_text().replace("t:'triage'", "t:'nope'"))
        with self.assertRaisesRegex(b.BuildError, "names table 'nope'"):
            self.run_build()

    def test_missing_markers_fail(self):
        page = self.root / "index.html"
        page.write_text(page.read_text().replace(b.END, ""))
        with self.assertRaisesRegex(b.BuildError, "marker"):
            self.run_build()

    def test_no_story_steps_fails(self):
        page = self.root / "index.html"
        page.write_text(page.read_text().replace("m:['TR1']", "x:['TR1']"))
        with self.assertRaisesRegex(b.BuildError, "no story steps"):
            self.run_build()

    def test_missing_spec_link_fails(self):
        page = self.root / "index.html"
        page.write_text(page.read_text().replace("'02-triage.md']", "'02-gone.md']"))
        with self.assertRaisesRegex(b.BuildError, "02-gone.md"):
            self.run_build()

    def test_missing_spec_map_fails(self):
        page = self.root / "index.html"
        page.write_text(page.read_text().replace("const SPEC=", "const LINKS="))
        with self.assertRaisesRegex(b.BuildError, "SPEC"):
            self.run_build()

    def test_unlisted_rule_table_fails(self):
        spec = self.root / "spec" / "03-pool.md"
        spec.write_text("## Dispatch rules\n\n| Id | If | Then |\n| --- | --- | --- |\n| D1 | a | b |\n")
        with self.assertRaisesRegex(b.BuildError, "not listed in TABLES"):
            self.run_build()

    def test_listed_table_missing_fails(self):
        spec = self.root / "spec" / "02-triage.md"
        spec.write_text(spec.read_text().replace("## Decision rules", "## Rows"))
        with self.assertRaisesRegex(b.BuildError, "no rule table under the heading"):
            self.run_build()

    def test_duplicate_rule_id_fails(self):
        spec = self.root / "spec" / "02-triage.md"
        spec.write_text(spec.read_text().replace("| TR1 |", "| TR0 |"))
        with self.assertRaisesRegex(b.BuildError, "TR0 is in both"):
            self.run_build()


class RealRepositoryTest(unittest.TestCase):
    def test_repository_is_current(self):
        self.assertIn("OK", b.run(b.ROOT, True))


if __name__ == "__main__":
    unittest.main()
