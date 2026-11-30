#!/usr/bin/env python3
"""Render the detailed architecture map from architecture/model.json.

One source of truth for the diagram. The docs (spec.md, module 00, GLOSSARY, GOALS)
carry generated blocks that point back at these records; this script renders the map
and can verify committed output is current.

Usage:
    python3 scripts/render_architecture.py            # write the SVG
    python3 scripts/render_architecture.py --check    # fail if committed SVG is stale
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "architecture" / "model.json"
OUT = ROOT / "specs" / "diagrams" / "00-architecture-map.svg"

# Layout geometry (a fixed grid keeps the reader oriented as facts change).
W = 1500
TOP = 150
BOX_W = 320
BOX_H = 92
GAP = 54
LEFT_X = 30
LEFT_W = 470
CX = 560           # center column x
RIGHT_X = 910
RIGHT_W = 560
LEGEND_Y = TOP + 9 * (BOX_H + GAP) + 30


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(text, maxchars=36, maxlines=2):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= maxchars:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
            if len(lines) == maxlines:
                break
    if cur and len(lines) < maxlines:
        lines.append(cur)
    if len(lines) == maxlines:
        # truncate the last line if the text did not fully fit
        joined = " ".join(lines)
        if len(joined) < len(text):
            lines[-1] = lines[-1][: maxchars - 1].rstrip() + "…"
    return lines


def stage_y(i: int) -> int:
    return TOP + i * (BOX_H + GAP)


def box(x, y, w, h, fill, stroke, title, sub=None, items=None, title_size=17):
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
             f'fill="{fill}" stroke="{stroke}" stroke-width="2"/>']
    parts.append(f'<text x="{x + 14}" y="{y + 26}" font-size="{title_size}" '
                 f'font-weight="700" fill="#172033">{esc(title)}</text>')
    ty = y + 48
    if sub:
        parts.append(f'<text x="{x + 14}" y="{ty}" font-size="13" fill="#374151">{esc(sub)}</text>')
        ty += 20
    if items:
        for it in items:
            parts.append(f'<text x="{x + 14}" y="{ty}" font-size="13" fill="#4b5563">• {esc(it)}</text>')
            ty += 19
    return "\n".join(parts)


def arrow(x1, y1, x2, y2, label=None, dashed=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    a = [f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#6b7280" '
         f'stroke-width="2"{dash} marker-end="url(#arw)"/>']
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        a.append(f'<text x="{mx + 8}" y="{my - 6}" font-size="12" fill="#6b7280">{esc(label)}</text>')
    return "\n".join(a)


def render(m):
    z = m["zones"]
    stages = m["stages"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{LEGEND_Y + 150}" '
           f'font-family="Inter, system-ui, sans-serif">',
           '<defs><marker id="arw" markerWidth="10" markerHeight="10" refX="8" refY="3" '
           'orient="auto" markerUnits="strokeWidth">'
           '<path d="M0,0 L8,3 L0,6 Z" fill="#6b7280"/></marker></defs>',
           f'<rect width="{W}" height="{LEGEND_Y + 150}" fill="#ffffff"/>',
           f'<text x="{W/2}" y="52" text-anchor="middle" font-size="26" font-weight="800" '
           f'fill="#111827">{esc(m["title"])}</text>',
           f'<text x="{W/2}" y="80" text-anchor="middle" font-size="14" fill="#6b7280">'
           f'Follow the numbered stages ① to ⑨ top to bottom. Color shows the trust zone.</text>']

    # Spine arrows first (behind boxes).
    for i in range(len(stages) - 1):
        y1 = stage_y(i) + BOX_H
        y2 = stage_y(i + 1)
        lbl = m["spine"][i] if i < len(m["spine"]) else None
        out.append(arrow(CX + BOX_W / 2, y1, CX + BOX_W / 2, y2, lbl))

    # Stage boxes.
    for i, s in enumerate(stages):
        zone = z[s["zone"]]
        y = stage_y(i)
        out.append(f'<circle cx="{CX + 26}" cy="{y + 30}" r="15" fill="{zone["stroke"]}"/>')
        out.append(f'<text x="{CX + 26}" y="{y + 35}" text-anchor="middle" font-size="15" '
                   f'font-weight="700" fill="#ffffff">{s["n"]}</text>')
        out.append(f'<rect x="{CX + 50}" y="{y}" width="{BOX_W - 50}" height="{BOX_H}" rx="10" '
                   f'fill="{zone["fill"]}" stroke="{zone["stroke"]}" stroke-width="2"/>')
        out.append(f'<text x="{CX + 64}" y="{y + 30}" font-size="17" font-weight="700" '
                   f'fill="#172033">{esc(s["label"])}</text>')
        for li, line in enumerate(wrap(s["sub"])):
            out.append(f'<text x="{CX + 64}" y="{y + 52 + li * 18}" font-size="12.5" '
                       f'fill="#374151">{esc(line)}</text>')

    # Left column (external sources / models / tools), stacked per anchor to avoid overlap.
    from collections import defaultdict
    groups = defaultdict(list)
    for n in m["left"]:
        groups[n["anchor"]].append(n)
    for anchor, nodes in groups.items():
        cy = stage_y(anchor - 1) + BOX_H / 2
        total = len(nodes) * 60 + (len(nodes) - 1) * 14
        y0 = cy - total / 2
        for i, node in enumerate(nodes):
            zone = z[node["zone"]]
            y = y0 + i * (60 + 14)
            out.append(box(LEFT_X, y, LEFT_W, 60, zone["fill"], zone["stroke"], node["label"]))
            out.append(arrow(LEFT_X + LEFT_W, y + 30, CX + 50, y + 30))

    # Right column (ladder / data / human gate).
    for n in m["right"]:
        zone = z[n["zone"]]
        cy = stage_y(n["anchor"] - 1) + BOX_H / 2
        h = 60 + (len(n.get("items", [])) * 19)
        y = cy - h / 2
        out.append(box(RIGHT_X, y, RIGHT_W, h, zone["fill"], zone["stroke"], n["label"],
                       items=n.get("items")))
        out.append(arrow(CX + BOX_W, cy, RIGHT_X, cy, dashed=(n["id"] == "human")))

    # Feedback loop: Observe feeds route health + eval map back to Intake.
    if m.get("feedback"):
        fx = CX - 40
        y1 = stage_y(0) + BOX_H / 2
        y9 = stage_y(len(stages) - 1) + BOX_H / 2
        out.append(f'<line x1="{fx}" y1="{y9}" x2="{fx}" y2="{y1}" stroke="#9ca3af" '
                   f'stroke-width="2" stroke-dasharray="6 5" marker-end="url(#arw)"/>')
        out.append(f'<text x="{fx + 6}" y="{(y1 + y9) / 2}" font-size="11" fill="#9ca3af">'
                   f'feedback: {esc(m["feedback"])}</text>')

    # Legend.
    lx = 40
    ly = LEGEND_Y
    out.append(f'<text x="{lx}" y="{ly}" font-size="16" font-weight="700" fill="#111827">Legend</text>')
    ly += 26
    for key in ["operator", "control", "untrusted", "broker", "external"]:
        zone = z[key]
        out.append(f'<rect x="{lx}" y="{ly - 14}" width="22" height="16" rx="3" '
                   f'fill="{zone["fill"]}" stroke="{zone["stroke"]}" stroke-width="2"/>')
        out.append(f'<text x="{lx + 30}" y="{ly}" font-size="13" fill="#374151">{esc(zone["label"])}</text>')
        lx += 230
    ly += 30
    for r in m["rules"]:
        out.append(f'<text x="40" y="{ly}" font-size="13" fill="#4b5563">• {esc(r)}</text>')
        ly += 22

    out.append("</svg>")
    return "\n".join(out)


def main():
    check = "--check" in sys.argv
    m = json.loads(MODEL.read_text())
    svg = render(m)
    if check:
        if not OUT.exists() or OUT.read_text() != svg:
            print(f"STALE: {OUT.relative_to(ROOT)} is out of date; run render_architecture.py")
            sys.exit(1)
        print(f"OK: {OUT.relative_to(ROOT)} is current")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()