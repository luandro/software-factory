"""Tests for scripts/render_architecture.py document handling."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
        text = GOOD.replace("<!-- BEGIN GENERATED:loop -->\nold\n<!-- END GENERATED:loop -->",
                            "<!-- END GENERATED:loop -->\nold\n<!-- BEGIN GENERATED:loop -->")
        self.assertIn("<!-- END GENERATED:loop -->\nold\n<!-- BEGIN", text)
        self.assertExits([self.doc(text)], "later END marker for 'loop'")

    def test_end_marker_without_begin_fails(self):
        text = GOOD.replace("<!-- BEGIN GENERATED:ladder -->\n", "")
        self.assertExits([self.doc(text)], "exactly one BEGIN and one later END marker for 'ladder'")

    def test_undecodable_document_fails_with_message(self):
        path = self.dir / "bad.md"
        path.write_bytes(b"\xff\xfe not utf-8")
        self.assertExits([path], "is not valid UTF-8")

    def test_apply_blocks_replaces_only_marked_text(self):
        out = r.apply_blocks("keep\n" + GOOD, {"loop": "NEW LOOP", "ladder": "NEW LADDER"})
        self.assertEqual(out, "keep\n# Doc\n<!-- BEGIN GENERATED:loop -->\nNEW LOOP\n<!-- END GENERATED:loop -->\n"
                              "<!-- BEGIN GENERATED:ladder -->\nNEW LADDER\n<!-- END GENERATED:ladder -->\n")

    def test_render_docs_fills_both_blocks(self):
        model = {"nodes": [{"id": "intake", "number": 1, "label": "Intake", "sub": "normalize"},
                           {"id": "reviewers", "items": ["ocr", "sol", "opus"]}]}
        path = self.doc(GOOD)
        out = r.render_docs(model, [path])[path]
        self.assertIn("  -> 1 Intake: normalize", out)
        self.assertIn("`ocr` (automated first pass) `sol` → `opus`", out)
        self.assertNotIn("old", out)
        self.assertEqual(path.read_text(encoding="utf-8"), GOOD)

    def test_duplicate_markers_fail(self):
        self.assertExits([self.doc(GOOD + "<!-- BEGIN GENERATED:loop -->\n")], "exactly one BEGIN")

    def test_unknown_block_name_fails(self):
        extra = "<!-- BEGIN GENERATED:laddr -->\nold\n<!-- END GENERATED:laddr -->\n"
        self.assertExits([self.doc(GOOD + extra)], "unknown GENERATED block 'laddr'")

    def test_failed_write_leaves_the_document_whole(self):
        doc = self.doc(GOOD, "spec.md")
        replace = os.replace

        def fail_on_document(source, target):
            if Path(target) == doc:
                raise OSError("disk full")
            replace(source, target)

        with mock.patch("os.replace", side_effect=fail_on_document), self.assertRaises(OSError):
            self.write_docs(doc, "new text")
        self.assertEqual((self.dir / "map.svg").read_text(encoding="utf-8"), "svg")
        self.assertEqual(doc.read_text(encoding="utf-8"), GOOD)

    def test_write_keeps_the_line_endings_of_the_document(self):
        doc = self.doc("", "spec.md")
        doc.write_bytes(b"old\r\ntext\r\n")
        self.write_docs(doc, "new\ntext\n")
        self.assertEqual(doc.read_bytes(), b"new\r\ntext\r\n")

    def write_docs(self, doc, text):
        model = self.doc("{}", "model.json")
        with mock.patch.multiple(r, ROOT=self.dir, MODEL=model, OUT=self.dir / "map.svg",
                                 OUT_MERMAID=self.dir / "map.mmd", DOCS=[doc],
                                 render=lambda m: "svg", to_mermaid=lambda m: "mmd",
                                 render_docs=lambda m: {doc: text}), \
                mock.patch.object(r.sys, "argv", ["render_architecture.py"]):
            r.main()


if __name__ == "__main__":
    unittest.main()
