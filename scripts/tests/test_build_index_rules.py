"""Tests for scripts/build_index_rules.py: good and broken fixtures."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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

\x60\x60\x60\x60markdown
A shorter fence does not close a longer one:
\x60\x60\x60
## Decision rules

| Id | If | Then |
| --- | --- | --- |
| B9 | Inside a fence | Must be ignored |
\x60\x60\x60\x60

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

    def rows(self, key):
        """The rows index.html shows for one table, read back from the generated block."""
        return b.js_const(self.read("index.html"), "T")[key][1]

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
        self.assertEqual(self.rows("triage")[2], ["TR2", "Has &lt;b&gt;markup&lt;/b&gt; &amp; &lt;/script&gt;", "Note it"])

    def test_fenced_code_and_separator_variants(self):
        self.run_build()
        self.assertEqual(self.rows("build"), [["B1", "Mechanical change", "Script"]])

    def test_table_inside_a_fence_is_ignored(self):
        self.mutate("spec/07-build.md", "| B9 | Inside a fence | Must be ignored |", "| B9 | Inside a fence | Must be ignored |\n| B8 | Also fenced | Ignored |")
        self.run_build()
        self.assertNotIn("B9", self.read("index.html"))
        self.assertNotIn("B8", self.read("index.html"))

    def test_rows_without_leading_pipe_and_short_separator(self):
        self.mutate("spec/07-build.md", "|Id|If|Then|\n|:---|:---:|---:|\n| B1 | Mechanical change | Script |", "Id | If | Then\n-|-|-\nB1 | Mechanical change | Script\nB2 | Escaped \\| pipe | ends in \\|")
        self.mutate("index.html", "{at:'build',t:'build',m:['B1']}", "{at:'build',t:'build',m:['B1','B2']}")
        self.run_build()
        self.assertEqual(self.rows("build"), [["B1", "Mechanical change", "Script"], ["B2", "Escaped | pipe", "ends in |"]])

    def test_split_row_keeps_escaped_pipe_in_last_cell(self):
        self.assertEqual(b.split_row("| a | b \\| |"), ["a", "b \\|"])
        self.assertEqual(b.split_row("| a | b \\|"), ["a", "b \\|"])
        self.assertEqual(b.split_row("a | b"), ["a", "b"])

    def test_two_column_table_and_non_first_semantics(self):
        self.write("spec/07-build.md", "## Decision rules\n\n| Id | Check |\n| --- | --- |\n| B1 | Lint passes |\n")
        tables = [TABLES[0], ("build", "07-build.md", "Decision rules", "Build", "all")]
        self.run_build(tables=tables)
        t = b.js_const(self.read("index.html"), "T")
        self.assertEqual(t["build"], ["Build", [["B1", "Lint passes", ""]], "all"])
        self.assertEqual(t["triage"][2], "first")

    def test_write_leaves_no_temp_files(self):
        self.run_build()
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".index-")], [])
        page = self.read("index.html")
        self.assertEqual(page.count(b.BEGIN), 1)
        self.assertIn(b.render_block(b.build_tables(self.root / "spec", TABLES)), page)

    def test_check_never_writes(self):
        self.run_build()
        before = self.read("index.html")
        self.run_build(check=True)
        self.assertEqual(self.read("index.html"), before)
        self.mutate("spec/02-triage.md", "Skip triage", "Skip it")
        stale = self.read("index.html")
        self.assertFails("STALE", check=True)
        self.assertEqual(self.read("index.html"), stale)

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
        # The first cell is not an id, so only the Rule header marks this as a rule table.
        self.write("spec/03-pool.md", "## Dispatch rules\n\n| Rule | If | Then |\n| --- | --- | --- |\n| any | a | b |\n")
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
        self.assertFails("expected exactly one BEGIN GENERATED:rules marker and one END marker")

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

    def test_empty_story_list_fails(self):
        page = self.read("index.html")
        start = page.index("const ISS=") + len("const ISS=")
        end = page.index("]}];", start) + len("]}]")
        self.write("index.html", page[:start] + "[]" + page[end:])
        self.assertFails("const ISS is not a non-empty list of stories")

    def test_steps_without_rule_ids_fail(self):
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

    def test_story_step_with_a_list_for_a_name_fails_cleanly(self):
        for bad in ("{at:['build'],t:'build',m:['B1']}", "{at:'build',t:'build',m:[['B1']]}"):
            with self.subTest(bad):
                self.write("index.html", PAGE)
                self.mutate("index.html", "{at:'build',t:'build',m:['B1']}", bad)
                self.assertFails("needs text in at and in every m entry")

    def test_station_tables_that_are_not_a_list_fail_cleanly(self):
        self.mutate("index.html", "['build'],'r']", "'build','r']")
        self.assertFails("not a list of names")

    def test_write_keeps_file_mode(self):
        page = self.root / "index.html"
        page.chmod(0o640)
        self.run_build()
        self.assertEqual(page.stat().st_mode & 0o777, 0o640)

    def test_unknown_flag_exits_with_usage(self):
        with self.assertRaises(SystemExit) as caught:
            b.main(["--chek"])
        self.assertEqual(caught.exception.code, 2)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        old, b.ROOT = b.ROOT, self.root
        old_tables, b.TABLES = b.TABLES, TABLES
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    b.main(list(args))
                    code = 0
                except SystemExit as caught:
                    code = caught.code
        finally:
            b.ROOT, b.TABLES = old, old_tables
        return code, out.getvalue(), err.getvalue()

    def test_cli_writes_then_checks(self):
        code, out, _ = self.run_cli()
        self.assertEqual((code, out.startswith("Wrote 4 rule rows")), (0, True))
        code, out, _ = self.run_cli("--check")
        self.assertEqual((code, out.startswith("OK:")), (0, True))
        self.mutate("spec/02-triage.md", "Skip triage", "Skip it")
        code, _, err = self.run_cli("--check")
        self.assertEqual(code, 1)
        self.assertIn("STALE", err)

    def test_missing_story_list_fails(self):
        self.mutate("index.html", "const ISS=", "const STORIES=")
        self.assertFails("const ISS")

    def test_example_artifacts_must_match_story_steps(self):
        self.mutate("index.html", "[STX.src,", "[")
        self.assertFails("EXS\\[1\\] has 2 example artifacts")

    def test_cli_reports_a_missing_or_undecodable_file_without_a_traceback(self):
        (self.root / "index.html").unlink()
        code, _, err = self.run_cli("--check")
        self.assertEqual(code, 1)
        self.assertIn("index.html", err)
        (self.root / "index.html").write_bytes(b"\xff not utf-8")
        code, _, err = self.run_cli("--check")
        self.assertEqual(code, 1)
        self.assertIn("utf-8", err)

    def test_story_list_that_is_not_a_list_fails_cleanly(self):
        page = self.read("index.html")
        start = page.index("const ISS=") + len("const ISS=")
        end = page.index("]}];", start) + len("]}]")
        self.write("index.html", page[:start] + "5" + page[end:])
        self.assertFails("const ISS is not a non-empty list of stories")

    def test_story_that_is_not_an_object_fails_cleanly(self):
        self.mutate("index.html", "const ISS=[", "const ISS=['oops',")
        self.assertFails("has no steps list")

    def test_example_entry_that_is_not_a_list_fails_cleanly(self):
        self.mutate("index.html", "const EXS=[null,[STX.src,{{h:['t','x'],b:[]}},null]];".replace("{{", "{").replace("}}", "}"),
                    "const EXS=[null,5];")
        self.assertFails(r"EXS\[1\] is not a list")

    def test_example_list_must_have_one_entry_per_story_plus_the_tour(self):
        self.mutate("index.html", "const EXS=[null,", "const EXS=[null,null,")
        self.assertFails("EXS has 3 entries; expected 2")

    def test_table_wider_than_three_columns_says_so(self):
        self.write("spec/07-build.md", "## Decision rules\n\n| Id | If | Then | Why |\n|-|-|-|-|\n| B1 | a | b | c |\n")
        with self.assertRaises(b.BuildError) as caught:
            self.run_build()
        self.assertIn("row B1 has 4 cells; at most 3 fit", str(caught.exception))
        self.assertNotIn("but the header has", str(caught.exception))

    def test_duplicate_id_after_a_short_row_is_reported(self):
        self.mutate("spec/07-build.md", "| B1 | Mechanical change | Script |", "| B1 | short |\n| B1 | Mechanical change | Script |")
        self.assertFails("B1 appears twice")

    def test_row_with_empty_id_cell_fails(self):
        self.mutate("spec/02-triage.md", "| TR1 |", "|  |")
        self.assertFails("row without a rule id")

    def test_rule_table_is_detected_by_its_first_id_alone(self):
        # "Key" is not an accepted header name, so only the id in the first row marks this as a rule table.
        self.write("spec/03-pool.md", "## Dispatch rules\n\n| Key | If | Then |\n| --- | --- | --- |\n| D1 | a | b |\n")
        self.assertFails("not listed in TABLES")

    def test_reference_that_starts_like_a_keyword_is_read_whole(self):
        self.assertEqual(b.JsParser("[nullable,true.x,null]", refs=True).value(),
                         [{"ref": "nullable"}, {"ref": "true.x"}, None])

    def test_string_escapes_are_decoded_as_javascript_does(self):
        self.assertEqual(b.JsParser(r"'a\nb\t\x41\u0042\u{43}\'\q'").value(), "a\nb\tABC'q")
        with self.assertRaisesRegex(b.BuildError, "escape"):
            b.JsParser(r"'\u00'").value()

    def test_line_continuations_and_padded_escapes_are_decoded(self):
        for end in ("\n", "\r", "\r\n"):
            self.assertEqual(b.JsParser("'abc\\" + end + "def'").value(), "abcdef")
        self.assertEqual(b.JsParser(r"'\u{0001F600}'").value(), "\U0001F600")
        with self.assertRaisesRegex(b.BuildError, "escape"):
            b.JsParser(r"'\u{110000}'").value()

    def test_backtick_strings_are_read_and_expressions_rejected(self):
        self.assertEqual(b.JsParser("\x60plain\x60").value(), "plain")
        with self.assertRaisesRegex(b.BuildError, "template string"):
            b.JsParser("\x60a ${x}\x60").value()

    def test_crlf_page_keeps_its_line_endings(self):
        path = self.root / "index.html"
        path.write_bytes(PAGE.replace("\n", "\r\n").encode("utf-8"))
        self.run_build()
        data = path.read_bytes()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertIn("OK", self.run_build(check=True))

    def test_write_works_without_fchmod(self):
        page = self.root / "index.html"
        page.chmod(0o640)
        with mock.patch.object(b.os, "fchmod", create=True, side_effect=AttributeError("no fchmod")):
            self.run_build()
        self.assertEqual(page.stat().st_mode & 0o777, 0o640)


if __name__ == "__main__":
    unittest.main()
