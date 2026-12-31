#!/usr/bin/env python3
"""Render the detailed architecture map from architecture/model.json.

One source of truth for the diagram. Nodes and edges are first-class records; the
generator lays them out on a fixed column grid so the reader keeps their bearings as
facts change. The docs carry generated blocks that point back at these records.

Usage:
    python3 scripts/render_architecture.py            # write the SVG and its Mermaid text
    python3 scripts/render_architecture.py --check    # fail if a committed file is stale
"""
import json
import re
import sys
from pathlib import Path

from architecture_to_mermaid import to_mermaid
from build_index_rules import write_atomic

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "architecture" / "model.json"
OUT = ROOT / "spec" / "diagrams" / "00-architecture-map.svg"
OUT_MERMAID = OUT.with_suffix(".mmd")

TOP = 160
BOX_H = 92
PITCH = 150
COL_ORDER = {"left": 0, "spine": 1, "broker": 2, "external": 3}
LEGEND_GAP = 40


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(text, maxchars=34, maxlines=2):
    words, lines, cur = text.split(), [], ""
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
    if len(lines) == maxlines and " ".join(lines) != text:
        lines[-1] = lines[-1][: maxchars - 1].rstrip() + "…"
    return lines


def node_height(n):
    if n.get("number"):
        return BOX_H
    if n.get("items"):
        return 40 + len(n["items"]) * 19
    return 64


def layout(m):
    """Return {id: (x, y, w, h)} and canvas width/height."""
    cols = m["columns"]
    boxes = {}
    # group by (col, row) for stacking
    groups = {}
    for n in m["nodes"]:
        groups.setdefault((n["col"], round(n["row"], 2)), []).append(n)
    for (col, row), nodes in groups.items():
        cx = cols[col]["x"]
        cw = cols[col]["w"]
        rc = TOP + row * PITCH + BOX_H / 2
        total = sum(node_height(n) for n in nodes) + (len(nodes) - 1) * 10
        y = rc - total / 2
        for n in nodes:
            h = node_height(n)
            boxes[n["id"]] = (cx, y, cw, h)
            y += h + 10
    max_row = max(n["row"] for n in m["nodes"])
    width = max(c["x"] + c["w"] for c in cols.values()) + 40
    height = TOP + max_row * PITCH + BOX_H + 220
    return boxes, width, height


def anchor(box, side):
    x, y, w, h = box
    return {"right": (x + w, y + h / 2), "left": (x, y + h / 2),
            "top": (x + w / 2, y), "bottom": (x + w / 2, y + h)}[side]


def draw_edge(a, b, label, dashed, route=None, twoway=False):
    ca, cb = COL_ORDER[a["col"]], COL_ORDER[b["col"]]
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    off = 7 if twoway else 0
    if route == "gutter":
        gx = 12
        p1 = anchor(BOXES[a["id"]], "left"); p2 = anchor(BOXES[b["id"]], "left")
        line = (f'<polyline points="{p1[0]:.0f},{p1[1]:.0f} {gx},{p1[1]:.0f} {gx},{p2[1]:.0f} '
                f'{p2[0]:.0f},{p2[1]:.0f}" fill="none" stroke="#9ca3af" stroke-width="1.6"{dash} '
                f'marker-end="url(#arw)"/>')
        lab = (f'<text x="{gx + 4}" y="{(p1[1] + p2[1]) / 2:.0f}" font-size="10.5" fill="#6b7280" '
               f'paint-order="stroke" stroke="#ffffff" stroke-width="3">{esc(label)}</text>') if label else ""
        return line, lab
    if ca == cb:  # same column
        gx = COLS[a["col"]]["x"] + COLS[a["col"]]["w"] + 8
        up = a["row"] > b["row"]
        p1 = anchor(BOXES[a["id"]], "right"); p2 = anchor(BOXES[b["id"]], "right")
        if route == "side" or up:
            line = (f'<polyline points="{p1[0]:.0f},{p1[1]:.0f} {gx},{p1[1]:.0f} {gx},{p2[1]:.0f} '
                    f'{p2[0]:.0f},{p2[1]:.0f}" fill="none" stroke="#9ca3af" stroke-width="1.6"{dash} '
                    f'marker-end="url(#arw)"/>')
            lab = (f'<text x="{gx + 4}" y="{(p1[1] + p2[1]) / 2:.0f}" font-size="10.5" fill="#6b7280" '
                   f'paint-order="stroke" stroke="#ffffff" stroke-width="3">{esc(label)}</text>') if label else ""
            return line, lab
        p1 = anchor(BOXES[a["id"]], "bottom"); p2 = anchor(BOXES[b["id"]], "top")
        line = (f'<line x1="{p1[0]:.0f}" y1="{p1[1]:.0f}" x2="{p2[0]:.0f}" y2="{p2[1]:.0f}" '
                f'stroke="#9ca3af" stroke-width="1.6"{dash} marker-end="url(#arw)"/>')
        lab = (f'<text x="{(p1[0]+p2[0])/2 + 8:.0f}" y="{(p1[1]+p2[1])/2 - 5:.0f}" font-size="10.5" '
               f'fill="#6b7280" paint-order="stroke" stroke="#ffffff" stroke-width="3">{esc(label)}</text>') if label else ""
        return line, lab
    if ca < cb:
        p1, p2 = anchor(BOXES[a["id"]], "right"), anchor(BOXES[b["id"]], "left")
    else:
        p1, p2 = anchor(BOXES[a["id"]], "left"), anchor(BOXES[b["id"]], "right")
    p1 = (p1[0], p1[1] + off); p2 = (p2[0], p2[1] + off)
    line = (f'<line x1="{p1[0]:.0f}" y1="{p1[1]:.0f}" x2="{p2[0]:.0f}" y2="{p2[1]:.0f}" '
            f'stroke="#9ca3af" stroke-width="1.6"{dash} marker-end="url(#arw)"/>')
    lab = ""
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        lab = (f'<text x="{mx:.0f}" y="{my - 5:.0f}" font-size="10.5" fill="#6b7280" text-anchor="middle" '
               f'paint-order="stroke" stroke="#ffffff" stroke-width="3">{esc(label)}</text>')
    return line, lab


def draw_node(n, box, zones):
    x, y, w, h = box
    z = zones[n["zone"]]
    parts = [f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="10" '
             f'fill="{z["fill"]}" stroke="{z["stroke"]}" stroke-width="2"/>']
    tx = x + 14
    if n.get("number"):
        parts.append(f'<circle cx="{x + 26:.0f}" cy="{y + 30:.0f}" r="15" fill="{z["stroke"]}"/>')
        parts.append(f'<text x="{x + 26:.0f}" y="{y + 35:.0f}" text-anchor="middle" font-size="15" '
                     f'font-weight="700" fill="#ffffff">{n["number"]}</text>')
        tx = x + 50
    parts.append(f'<text x="{tx:.0f}" y="{y + 28:.0f}" font-size="16" font-weight="700" '
                 f'fill="#172033">{esc(n["label"])}</text>')
    ty = y + 50
    for line in wrap(n.get("sub", "")):
        parts.append(f'<text x="{tx:.0f}" y="{ty:.0f}" font-size="12" fill="#374151">{esc(line)}</text>')
        ty += 17
    for it in n.get("items", []):
        parts.append(f'<text x="{x + 14:.0f}" y="{ty:.0f}" font-size="12" fill="#4b5563">• {esc(it)}</text>')
        ty += 19
    return "\n".join(parts)


def render(m):
    global BOXES, COLS
    BOXES, W, H = layout(m)
    COLS = m["columns"]
    z = m["zones"]
    n_stages = sum(1 for n in m["nodes"] if n.get("number"))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'font-family="Inter, system-ui, sans-serif">',
           '<defs><marker id="arw" markerWidth="10" markerHeight="10" refX="8" refY="3" '
           'orient="auto" markerUnits="strokeWidth"><path d="M0,0 L8,3 L0,6 Z" fill="#9ca3af"/></marker></defs>',
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
           f'<text x="{W/2}" y="54" text-anchor="middle" font-size="26" font-weight="800" '
           f'fill="#111827">{esc(m["title"])}</text>',
           f'<text x="{W/2}" y="82" text-anchor="middle" font-size="14" fill="#6b7280">'
           f'Follow the numbered stages 1 to {n_stages} top to bottom. Columns left→right: operator · control · broker · external.</text>']

    by_id = {n["id"]: n for n in m["nodes"]}
    pairs = {(e["from"], e["to"]) for e in m["edges"]}
    lines, labels = [], []
    for e in m["edges"]:  # lines behind boxes
        twoway = (e["to"], e["from"]) in pairs
        ln, lab = draw_edge(by_id[e["from"]], by_id[e["to"]], e.get("label"),
                            e.get("dashed", False), e.get("route"), twoway)
        lines.append(ln)
        if lab:
            labels.append(lab)
    out.extend(lines)
    for n in m["nodes"]:
        out.append(draw_node(n, BOXES[n["id"]], z))
    out.extend(labels)  # labels on top, with white outline

    # Legend
    lx, ly = 40, H - 150
    out.append(f'<text x="{lx}" y="{ly}" font-size="16" font-weight="700" fill="#111827">Legend</text>')
    ly += 26
    for key in ["operator", "control", "untrusted", "broker", "external"]:
        zone = z[key]
        out.append(f'<rect x="{lx}" y="{ly - 14}" width="22" height="16" rx="3" fill="{zone["fill"]}" '
                   f'stroke="{zone["stroke"]}" stroke-width="2"/>')
        out.append(f'<text x="{lx + 30}" y="{ly}" font-size="13" fill="#374151">{esc(zone["label"])}</text>')
        lx += 240
    ly += 30
    for r in m["rules"]:
        out.append(f'<text x="40" y="{ly}" font-size="13" fill="#4b5563">• {esc(r)}</text>')
        ly += 22
    out.append("</svg>")
    return "\n".join(out)


BOXES = {}
COLS = {}


def gen_loop(m):
    stages = sorted((n for n in m["nodes"] if n.get("number")), key=lambda n: n["number"])
    lines = ["people / Sentry / maintenance crons"]
    for s in stages:
        lines.append(f"  -> {s['number']} {s['label']}: {s['sub']}")
    if m.get("feedback"):
        lines.append(f"  -> feedback: Observe -> {m['feedback']} -> Intake")
    lines.append("  -> dashboard: waiting, owner, next action, cost per accepted change")
    lines.append("")
    lines.append("SQLite authority anchors every transition, intent, reservation, event, and recovery path.")
    return "```text\n" + "\n".join(lines) + "\n```"


def gen_ladder(m):
    rev = next(n for n in m["nodes"] if n["id"] == "reviewers")
    items = rev["items"]
    chain = f"`{items[0]}` (automated first pass) " + " → ".join(f"`{i}`" for i in items[1:])
    return (chain + ": the ordered pool that review rules draw from. Review starts at the "
            "rung the risk requires and advances when a reviewer cannot establish acceptance. "
            "A change that drifts from spec resets checks and review on the new commit.")


def apply_blocks(text, blocks):
    for name, content in blocks.items():
        pat = re.compile(rf"(<!-- BEGIN GENERATED:{name} -->)(.*?)(<!-- END GENERATED:{name} -->)", re.S)
        text = pat.sub(lambda mo: mo.group(1) + "\n" + content + "\n" + mo.group(3), text)
    return text


# Documents with GENERATED blocks. A listed document that is missing, or that
# lacks a marker pair, is an error; every block must appear in some document.
DOCS = [ROOT / "spec.md"]
BLOCKS = ("loop", "ladder")


def read_doc(p):
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError as err:
        sys.exit(f"render_architecture: {p} is not valid UTF-8 ({err.reason} at byte {err.start})")


def check_markers(docs):
    """Exit with a message unless every doc exists and every block has one marker pair.

    Returns each document's text, so callers do not read it twice.
    """
    missing = [str(p) for p in docs if not p.exists()]
    if missing:
        sys.exit("render_architecture: listed document missing: " + ", ".join(missing)
                 + " (restore it or remove it from DOCS)")
    seen, texts = set(), {}
    for p in docs:
        t = texts[p] = read_doc(p)
        for n in re.findall(r"<!-- (?:BEGIN|END) GENERATED:(\S+) -->", t):
            if n not in BLOCKS:
                sys.exit(f"render_architecture: {p} has an unknown GENERATED block '{n}' (fix the name or add it to BLOCKS)")
        # A stray END marker counts too, so a block with only an END is reported.
        names = [n for n in BLOCKS if f"<!-- BEGIN GENERATED:{n} -->" in t or f"<!-- END GENERATED:{n} -->" in t]
        if not names:
            sys.exit(f"render_architecture: {p} has no GENERATED markers (add them or remove it from DOCS)")
        for n in names:
            begin, end = f"<!-- BEGIN GENERATED:{n} -->", f"<!-- END GENERATED:{n} -->"
            if t.count(begin) != 1 or t.count(end) != 1 or t.index(end) < t.index(begin):
                sys.exit(f"render_architecture: {p} needs exactly one BEGIN and one later END marker for '{n}'")
        seen.update(names)
    absent = [n for n in BLOCKS if n not in seen]
    if absent:
        sys.exit("render_architecture: no listed document has the GENERATED block(s): " + ", ".join(absent))
    return texts


def render_docs(m, docs=None):
    docs = DOCS if docs is None else docs
    texts = check_markers(docs)
    blocks = {"loop": gen_loop(m), "ladder": gen_ladder(m)}
    return {p: apply_blocks(texts[p], blocks) for p in docs}


def main():
    check = "--check" in sys.argv
    m = json.loads(MODEL.read_text(encoding="utf-8"))
    svg = render(m)
    mermaid = to_mermaid(m)
    docs = render_docs(m)
    if check:
        stale = False
        for path, text in ((OUT, svg), (OUT_MERMAID, mermaid)):
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                print(f"STALE: {path.relative_to(ROOT)}")
                stale = True
        for path, text in docs.items():
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                print(f"STALE: {path.relative_to(ROOT)}")
                stale = True
        if stale:
            sys.exit(1)
        print("OK: map and doc blocks are current")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for path, text in ((OUT, svg), (OUT_MERMAID, mermaid), *docs.items()):
        # Keep a CRLF checkout's line endings: the text was read with LF.
        crlf = path.exists() and b"\r\n" in path.read_bytes()
        write_atomic(path, text.replace("\n", "\r\n") if crlf else text)
    print(f"wrote {OUT.relative_to(ROOT)}, {OUT_MERMAID.name} and {len(docs)} doc block file(s)")


if __name__ == "__main__":
    main()