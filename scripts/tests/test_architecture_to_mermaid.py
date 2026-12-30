"""Tests for scripts/architecture_to_mermaid.py."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import architecture_to_mermaid as a  # noqa: E402


def model(**changes):
    base = {
        "title": "Map",
        "zones": {"control": {"label": "Control plane"}},
        "nodes": [
            {"id": "one", "zone": "control", "number": 1, "label": "First", "sub": "reads"},
            {"id": "end", "zone": "control", "label": 'Say "hi" <b> & go', "items": ["x", "y"]},
        ],
        "edges": [{"from": "one", "to": "end", "label": "next"}, {"from": "end", "to": "one", "dashed": True}],
        "rules": ["Keep it small."],
    }
    return {**base, **changes}


class MermaidTest(unittest.TestCase):
    def test_boxes_arrows_and_rules(self):
        text = a.to_mermaid(model())
        self.assertIn('n_one["1. First: reads"]', text)
        self.assertIn('n_one -->|"next"| n_end', text)
        self.assertIn("n_end -.-> n_one", text)
        self.assertIn("%% Rule: Keep it small.", text)

    def test_special_characters_are_escaped(self):
        self.assertIn('n_end["Say &quot;hi&quot; &lt;b&gt; &amp; go: x; y"]', a.to_mermaid(model()))

    def test_an_unknown_node_and_a_repeated_id_are_errors(self):
        with self.assertRaises(ValueError):
            a.to_mermaid(model(edges=[{"from": "one", "to": "gone"}]))
        with self.assertRaises(ValueError):
            a.to_mermaid(model(nodes=model()["nodes"] * 2))

    def test_the_real_model_comes_through_whole(self):
        real = json.loads(a.MODEL.read_text(encoding="utf-8"))
        lines = a.to_mermaid(real).splitlines()
        self.assertEqual(sum(line.startswith("    n_") for line in lines), len(real["nodes"]))
        self.assertEqual(sum(line.startswith("  n_") for line in lines), len(real["edges"]))


if __name__ == "__main__":
    unittest.main()
