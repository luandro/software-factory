#!/usr/bin/env python3
"""Print architecture/model.json as Mermaid text, for language models and for GitHub.

The model is the source of the architecture map, so nothing is read from the SVG.
render_architecture.py writes the same text to spec/diagrams/00-architecture-map.mmd.

Usage:
    python3 scripts/architecture_to_mermaid.py [model.json]
"""
import json
import sys
from pathlib import Path

MODEL = Path(__file__).resolve().parent.parent / "architecture" / "model.json"


def quote(text):
    return '"' + text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;") + '"'


def to_mermaid(model):
    ids = [n["id"] for n in model["nodes"]]
    if len(set(ids)) != len(ids):
        raise ValueError("a node id is used twice")
    lines = ["---", "title: " + json.dumps(model["title"], ensure_ascii=False), "---", "flowchart TB",
             "  %% Generated from architecture/model.json by scripts/render_architecture.py. Do not edit."]
    lines += [f"  %% Rule: {rule}" for rule in model.get("rules", [])]
    # The n_ prefix keeps an id such as "end" from being read as a Mermaid keyword.
    for zone, about in model["zones"].items():
        lines.append(f"  subgraph z_{zone}[{quote(about['label'])}]")
        for n in model["nodes"]:
            if n["zone"] == zone:
                number = f"{n['number']}. " if n.get("number") else ""
                details = [n["sub"]] if n.get("sub") else []
                details += n.get("items", [])
                label = number + n["label"] + (": " + "; ".join(details) if details else "")
                lines.append(f"    n_{n['id']}[{quote(label)}]")
        lines.append("  end")
    for e in model["edges"]:
        for end in (e["from"], e["to"]):
            if end not in ids:
                raise ValueError(f"an edge names an unknown node: {end}")
        arrow = "-.->" if e.get("dashed") else "-->"
        label = f"|{quote(e['label'])}|" if e.get("label") else ""
        lines.append(f"  n_{e['from']} {arrow}{label} n_{e['to']}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else MODEL
    sys.stdout.write(to_mermaid(json.loads(path.read_text(encoding="utf-8"))))