"""Tests for scripts/render_architecture.py document handling."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import render_architecture as r  # noqa: E402

GOOD = """# Doc
<!-- BEGIN GENERATED:loop -->
old
<!-- END GENERATED:loop -->
<!-- BEGIN GENERATED:ladder -->
old
<!-- END GENERATED:ladder -->
"""


class RenderDocsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def doc(self, text, name="doc.md"):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def assertExits(self, docs, words):
        with self.assertRaises(SystemExit) as caught:
            r.check_markers(docs)
        self.assertIn(words, str(caught.exception.code))

    def test_good_document_passes(self):
        r.check_markers([self.doc(GOOD)])

    def test_missing_listed_document_fails_with_message(self):
        self.assertExits([self.dir / "gone.md"], "listed document missing")

    def test_document_without_markers_fails(self):
        self.assertExits([self.doc("# No blocks\n")], "has no GENERATED markers")

    def test_block_absent_from_every_document_fails(self):
        text = GOOD.split("<!-- BEGIN GENERATED:ladder -->")[0]
        self.assertExits([self.doc(text)], "ladder")

    def test_end_before_begin_fails(self):
        text = GOOD.replace("<!-- BEGIN GENERATED:loop -->", "@@").replace("<!-- END GENERATED:loop -->", "<!-- BEGIN GENERATED:loop -->").replace("@@", "<!-- END GENERATED:loop -->")
        self.assertExits([self.doc(text)], "later END marker for 'loop'")

    def test_duplicate_markers_fail(self):
        self.assertExits([self.doc(GOOD + "<!-- BEGIN GENERATED:loop -->\n")], "exactly one BEGIN")


if __name__ == "__main__":
    unittest.main()
