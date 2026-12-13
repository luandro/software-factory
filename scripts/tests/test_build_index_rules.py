"""Tests for scripts/build_index_rules.py: good and broken fixtures."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_index_rules as b  # noqa: E402

TABLES = [
    ("triage", "02-triage.md", "Decision rules", "Triage", "first"),
    ("build", "07-build.md", "Decision rules", "Build", "first"),
]

TRIAGE = """# Triage

## Decision rules

| Id | If | Then |
| --- | --- | --- |
| TR0 | Item written by a person | Skip triage ([part 01](01-intake.md)) |
| TR1 | Duplicate \x60a\\|b\x60 | **Close** |
| TR2 | Has <b>markup</b> & </script> | Note it

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| TG1 | x | y |
"""

BUILD = """# Build

\x60\x60\x60toml
# Decision rules in a comment, not a heading
\x60\x60\x60

## Decision rules

|Id|If|Then|
|:---|:---:|---:|
| B1 | Mechanical change | Script |
"""

PAGE = """<script>
{begin}
{end}
const EX={{triage:['Triage','x',[],['triage'],'r'],build:['Build','x',[],['build'],'r'],src:['Sources','x',[],null,'r']}};
const SPEC={{triage:['02','02-triage.md'],build:['07','07-build.md']}};
const ISS=[{{title:'One',steps:[
{{at:'src',sig:['a {{brace}} in a string'],d:'x'}},
{{at:'triage',g:1,t:'triage',m:['TR1'],ln:{{A:['x']}},d:'it\\'s fine'}},
{{at:'build',t:'build',m:['B1']}}]}}];
const EXS=[null,[STX.src,{{h:['t','x'],b:[]}},null]];
</script>
""".format(begin=b.BEGIN, end=b.END)


class BuildIndexRulesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "spec").mkdir()
        self.write("spec/02-triage.md", TRIAGE)
        self.write("spec/07-build.md", BUILD)
        self.write("index.html", PAGE)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        (self.root / name).write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.root / name).read_text(encoding="utf-8")

    def mutate(self, name, old, new):
        text = self.read(name)
        self.assertIn(old, text, f"fixture {name} no longer contains {old!r}")
        self.write(name, text.replace(old, new, 1))

    def run_build(self, check=False, tables=TABLES):
        return b.run(self.root, check, tables)

    def assertFails(self, pattern, check=False, tables=TABLES):
        with self.assertRaisesRegex(b.BuildError, pattern):
            self.run_build(check, tables)

    # Good fixtures

    def test_build_then_check_passes(self):
        self.run_build()
        page = self.read("index.html")
        self.assertIn('["TR0", "Item written by a person", "Skip triage (part 01)"]', page)
        self.assertIn('["TR1", "Duplicate a|b", "Close"]', page)
        self.assertNotIn("TG1", page)
        self.assertIn("OK", self.run_build(check=True))

    def test_html_is_escaped_and_script_cannot_close(self):
        self.run_build()
        page = self.read("index.html")
        self.assertIn("Has &lt;b&gt;markup&lt;/b&gt; &amp; &lt;/script&gt;", page)
        block = page[page.index(b.BEGIN):page.index(b.END)]
        self.assertNotIn("</script", block)

    def test_row_without_closing_pipe_keeps_its_last_cell(self):
        self.run_build()
        self.assertIn('"Note it"]', self.read("index.html"))

    def test_fenced_code_and_separator_variants(self):
        self.run_build()
        self.assertIn('["B1", "Mechanical change", "Script"]', self.read("index.html"))

    def test_write_leaves_no_temp_files(self):
        self.run_build()
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".index-")], [])

    # Drift

    def test_check_fails_when_spec_changes(self):
        self.run_build()
        self.mutate("spec/02-triage.md", "Skip triage", "Skip it")
        self.assertFails("STALE", check=True)

    def test_check_fails_when_page_edited_by_hand(self):
        self.run_build()
        self.mutate("index.html", '"Close"', '"Keep open"')
        self.assertFails("STALE", check=True)

    # Broken spec tables

    def test_unlisted_rule_table_fails(self):
        self.write("spec/03-pool.md", "## Dispatch rules\n\n| Id | If | Then |\n| --- | --- | --- |\n| D1 | a | b |\n")
        self.assertFails("not listed in TABLES")

    def test_unlisted_rule_table_with_other_header_fails(self):
        self.write("spec/03-pool.md", "## Dispatch rules\n\n| Rule | If | Then |\n| --- | --- | --- |\n| D1 | a | b |\n")
        self.assertFails("not listed in TABLES")

    def test_listed_table_missing_fails(self):
        self.mutate("spec/02-triage.md", "## Decision rules", "## Rows")
        self.assertFails("no rule table under the heading")

    def test_two_tables_under_one_heading_fail(self):
        self.mutate("spec/02-triage.md", "## Acceptance fixtures", "## Decision rules")
        self.assertFails("two rule tables")

    def test_duplicate_rule_id_in_one_table_fails(self):
        self.mutate("spec/02-triage.md", "| TR1 |", "| TR0 |")
        self.assertFails("TR0 appears twice: in 'triage' and 'triage'")

    def test_duplicate_rule_id_across_tables_fails(self):
        self.mutate("spec/07-build.md", "| B1 |", "| TR1 |")
        self.mutate("index.html", "m:['B1']", "m:['TR1']")
        self.assertFails("TR1 appears twice: in 'triage' and 'build'")

    def test_row_without_rule_id_fails(self):
        self.mutate("spec/02-triage.md", "| TR1 |", "| tr1 |")
        self.assertFails("row without a rule id")

    def test_row_with_too_many_cells_fails(self):
        self.mutate("spec/02-triage.md", "| **Close** |", "| Close | extra |")
        self.assertFails("has 4 cells")

    def test_table_without_rows_fails(self):
        self.mutate("spec/07-build.md", "| B1 | Mechanical change | Script |\n", "")
        self.mutate("index.html", ",\n{at:'build',t:'build',m:['B1']}", "")
        self.assertFails("table has no rows")

    def test_unknown_semantics_fails(self):
        tables = [TABLES[0], ("build", "07-build.md", "Decision rules", "Build", "sideways")]
        self.assertFails("unknown walking semantics 'sideways'", tables=tables)

    # Broken page

    def test_missing_markers_fail(self):
        self.mutate("index.html", b.END, "")
        self.assertFails("marker")

    def test_end_before_begin_fails(self):
        page = self.read("index.html")
        self.write("index.html", page.replace(b.BEGIN + "\n" + b.END, b.END + "\n" + b.BEGIN))
        self.assertFails("END GENERATED:rules comes before BEGIN")

    def test_unknown_story_id_fails(self):
        self.mutate("index.html", "m:['TR1']", "m:['TR9']")
        self.assertFails("lights TR9")

    def test_id_from_another_station_fails(self):
        self.mutate("index.html", "m:['TR1']", "m:['B1']")
        self.assertFails("lights B1, which no table of station 'triage' has")

    def test_table_the_station_does_not_show_fails(self):
        self.mutate("index.html", "g:1,t:'triage'", "g:1,t:'build'")
        self.assertFails("names table 'build', which station 'triage' does not show")

    def test_unknown_station_fails(self):
        self.mutate("index.html", "{at:'build'", "{at:'nowhere'")
        self.assertFails("station 'nowhere' is not in EX")

    def test_station_showing_unknown_table_fails(self):
        self.mutate("index.html", "['build'],'r']", "['build','gone'],'r']")
        self.assertFails("shows table 'gone'")

    def test_no_story_steps_fails(self):
        self.mutate("index.html", "m:['TR1']", "x:['TR1']")
        self.mutate("index.html", "m:['B1']", "x:['B1']")
        self.assertFails("no story steps")

    def test_unreadable_story_fails_loudly(self):
        self.mutate("index.html", "d:'x'", "d:x")
        self.assertFails("cannot read")

    def test_missing_spec_link_fails(self):
        self.mutate("index.html", "'02-triage.md']", "'02-gone.md']")
        self.assertFails("02-gone.md")

    def test_missing_spec_map_fails(self):
        self.mutate("index.html", "const SPEC=", "const LINKS=")
        self.assertFails("const SPEC")

    def test_row_with_too_few_cells_fails(self):
        self.mutate("spec/02-triage.md", "| TR0 | Item written by a person | Skip triage ([part 01](01-intake.md)) |", "| TR0 | Item written by a person |")
        self.assertFails("row TR0 has 2 cells but the header has 3")

    def test_script_close_is_escaped_in_json(self):
        self.assertNotIn("</", b.js_json(["</script>"]))

    def test_string_ending_in_backslash_fails_cleanly(self):
        with self.assertRaisesRegex(b.BuildError, "backslash"):
            b.JsParser("'abc\\").value()

    def test_spec_number_must_match_file(self):
        self.mutate("index.html", "['02','02-triage.md']", "['03','02-triage.md']")
        self.assertFails("says part 03 but links to 02-triage.md")

    def test_spec_entry_must_be_a_station(self):
        self.mutate("index.html", "const SPEC={triage:", "const SPEC={nowhere:")
        self.assertFails("SPEC entry 'nowhere' is not a station")

    def test_story_step_that_is_not_an_object_fails_cleanly(self):
        self.mutate("index.html", "{at:'build',t:'build',m:['B1']}", "'oops'")
        self.assertFails("is not an object")

    def test_station_tables_that_are_not_a_list_fail_cleanly(self):
        self.mutate("index.html", "['build'],'r']", "'build','r']")
        self.assertFails("not a list of names")

    def test_write_keeps_file_mode(self):
        page = self.root / "index.html"
        page.chmod(0o644)
        self.run_build()
        self.assertEqual(page.stat().st_mode & 0o777, 0o644)

    def test_unknown_flag_exits_with_usage(self):
        with self.assertRaises(SystemExit) as caught:
            b.main(["--chek"])
        self.assertEqual(caught.exception.code, 2)

    def test_missing_story_list_fails(self):
        self.mutate("index.html", "const ISS=", "const STORIES=")
        self.assertFails("const ISS")

    def test_example_artifacts_must_match_story_steps(self):
        self.mutate("index.html", "[STX.src,", "[")
        self.assertFails("EXS\\[1\\] has 2 example artifacts")


if __name__ == "__main__":
    unittest.main()
