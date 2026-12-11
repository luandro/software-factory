"""Tests for scripts/render_architecture.py document handling."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import render_architecture as r  # noqa: E402


class RenderDocsTest(unittest.TestCase):
    def test_missing_listed_document_fails_with_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit) as caught:
                r.render_docs({}, [Path(tmp) / "gone.md"])
        self.assertIn("listed document missing", str(caught.exception.code))
        self.assertIn("gone.md", str(caught.exception.code))

    def test_listed_documents_exist(self):
        for path in r.DOCS:
            self.assertTrue(path.exists(), path)


if __name__ == "__main__":
    unittest.main()
