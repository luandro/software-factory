#!/usr/bin/env python3
"""Build the rule tables in index.html from the rule tables in spec/.

spec/ is the source of truth. index.html shows every router's rule table,
and this script writes them into index.html between the markers
BEGIN GENERATED:rules and END GENERATED:rules. Do not edit that block by hand.

  python3 scripts/build_index_rules.py          rewrite the block
  python3 scripts/build_index_rules.py --check  fail if the block is stale

Both modes also fail, with a message, when:
- a rule table in spec/ (a table under a heading that mentions "rules") is
  not listed in TABLES below, or a listed table is missing;
- a rule id appears twice;
- a story step lights a rule id that no generated table has;
- a story step names a table (t:'...') that does not exist;
- a station's "Full spec" link names a file that does not exist under spec/;
- any of the anchors this script relies on cannot be found.
"""
import html as html_lib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BEGIN = "/* BEGIN GENERATED:rules (scripts/build_index_rules.py; edit spec/, not this block) */"
END = "/* END GENERATED:rules */"

# key, part file, section heading, title shown in index.html, how the table is walked
TABLES = [
    ("triage", "02-triage-router.md", "Decision rules", "Triage", "first"),
    ("classify", "04-classifier-router.md", "Decision rules", "Classifier: type and priority", "per-output"),
    ("size", "04-classifier-router.md", "Size rules", "Classifier: size", "once"),
    ("order", "03-issue-pool-and-dispatcher.md", "Ordering rules", "Pool order (sort keys)", "together"),
    ("dispatch", "03-issue-pool-and-dispatcher.md", "Dispatch rules", "Pool dispatch", "first"),
    ("spec", "05-spec-loop.md", "Decision rules", "Spec", "first"),
    ("plan", "06-planner-router.md", "Decision rules", "Planner", "first"),
    ("build", "07-build-loop-and-checks.md", "Decision rules: who builds", "Build", "first"),
    ("gates", "07-build-loop-and-checks.md", "Decision rules: checks (all required, in order)", "Build checks", "all"),
    ("review", "08-review-loop.md", "Decision rules", "Review", "first"),
    ("merge", "09-merge-router-and-queue.md", "Decision rules", "Merge", "first"),
    ("watch", "10-watch.md", "Decision rules", "Watch", "first"),
    ("security", "16-security-track.md", "Decision rules", "Security track", "first"),
]

# How each kind of table is walked (spec/12-policy-file.md, Rule rows).
SEMANTICS = {
    "first": "top to bottom, first matching row wins; after its action the table is walked again",
    "per-output": "walked once for type and once for priority; for each, the first row that sets it wins; obligations always add",
    "once": "walked once, top to bottom; the first matching row wins",
    "all": "not a router: every check runs, in this order",
    "together": "not a router: all keys apply together and pick no action",
}


class BuildError(Exception):
    pass


def md_to_text(cell):
    """Plain text from a markdown table cell, HTML-escaped for index.html."""
    cell = cell.replace("\\|", "|")
    cell = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cell)
    cell = re.sub(r"\*\*([^*]+)\*\*", r"\1", cell)
    cell = re.sub(r"`([^`]+)`", r"\1", cell)
    return html_lib.escape(cell.strip(), quote=False)


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip() for c in cells[1:-1]]


def rule_tables(spec_dir):
    """Every table under a heading that mentions "rules": {(file, heading): rows}."""
    found = {}
    for path in sorted(Path(spec_dir).glob("*.md")):
        lines = path.read_text().split("\n")
        heading = ""
        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith("#"):
                heading = line.lstrip("#").strip()
            if line.startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("| ---"):
                header = split_row(line)
                rows = []
                j = i + 2
                while j < len(lines) and lines[j].startswith("|"):
                    rows.append(split_row(lines[j]))
                    j += 1
                if "rules" in heading.lower() and header and header[0] == "Id":
                    key = (path.name, heading)
                    if key in found:
                        raise BuildError(f"spec/{path.name}: two rule tables under '{heading}'")
                    found[key] = rows
                i = j
                continue
            i += 1
    return found


def build_tables(spec_dir, tables=TABLES):
    found = rule_tables(spec_dir)
    listed = {(f, h) for _, f, h, _, _ in tables}
    errors = [f"spec/{f}: rule table under '{h}' is not listed in TABLES in scripts/build_index_rules.py"
              for f, h in sorted(set(found) - listed)]
    out, seen = [], {}
    for key, fname, heading, title, sem in tables:
        if (fname, heading) not in found:
            errors.append(f"spec/{fname}: no rule table under the heading '{heading}' (listed as '{key}')")
            continue
        if sem not in SEMANTICS:
            errors.append(f"table '{key}': unknown walking semantics '{sem}'")
        rows = []
        for cells in found[(fname, heading)]:
            if not cells or not re.fullmatch(r"[A-Z]+\d+", cells[0]):
                errors.append(f"spec/{fname} '{heading}': row without a rule id: {cells}")
                continue
            if cells[0] in seen:
                errors.append(f"rule id {cells[0]} is in both '{seen[cells[0]]}' and '{key}'")
            seen[cells[0]] = key
            cells = (cells + ["", ""])[:3]
            rows.append([cells[0]] + [md_to_text(c) for c in cells[1:]])
        if not rows:
            errors.append(f"spec/{fname} '{heading}': table has no rows")
        out.append((key, title, rows, sem))
    if errors:
        raise BuildError("\n".join(errors))
    return out


def render_block(tables):
    lines = [BEGIN, "const SEM=" + json.dumps(SEMANTICS, ensure_ascii=False) + ";", "const T={"]
    body = []
    for key, title, rows, sem in tables:
        body.append(f"{key}:" + json.dumps([title, rows, sem], ensure_ascii=False))
    lines.append(",\n".join(body))
    lines.append("};")
    lines.append(END)
    return "\n".join(lines)


def replace_block(page, block):
    if page.count(BEGIN) != 1 or page.count(END) != 1:
        raise BuildError("index.html: expected exactly one BEGIN GENERATED:rules marker and one END marker")
    start = page.index(BEGIN)
    end = page.index(END) + len(END)
    if end < start:
        raise BuildError("index.html: END GENERATED:rules comes before BEGIN")
    return page[:start] + block + page[end:]


def story_steps(text):
    """Each story step object {at:'...', ...}, matched by counting braces outside strings."""
    steps = []
    for start in [m.start() for m in re.finditer(r"\{at:'", text)]:
        depth, quote, i = 0, None, start
        while i < len(text):
            ch = text[i]
            if quote:
                if ch == "\\":
                    i += 1
                elif ch == quote:
                    quote = None
            elif ch in "'\"`":
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        if depth != 0:
            raise BuildError(f"index.html: story step at {text[start:start + 40]}... has no closing brace")
        steps.append(text[start:i + 1])
    return steps


def check_page(page, tables, spec_dir):
    """Check story steps and spec links against the generated tables."""
    errors = []
    ids = {row[0] for _, _, rows, _ in tables for row in rows}
    keys = {key for key, _, _, _ in tables}
    rest = page[page.index(END):]

    steps = story_steps(rest)
    lit = [(step, re.search(r"\bm:\[([^\]]*)\]", step)) for step in steps]
    lit = [(step, m) for step, m in lit if m]
    if not lit:
        raise BuildError("index.html: found no story steps with m:[...]; the story format changed, update check_page")
    for step, m in lit:
        for rule_id in re.findall(r"'([^']*)'", m.group(1)):
            if rule_id not in ids:
                errors.append(f"story step at {step[:40]}... lights {rule_id}, which no rule table has")
        t = re.search(r"\bt:'(\w+)'", step)
        if t and t.group(1) not in keys:
            errors.append(f"story step at {step[:40]}... names table '{t.group(1)}', which does not exist")

    spec_map = re.search(r"const SPEC=\{(.*?)\};", page, re.S)
    if not spec_map:
        raise BuildError("index.html: const SPEC={...}; not found; update check_page")
    links = re.findall(r"\[\s*['\"]\d+['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\]", spec_map.group(1))
    if not links:
        raise BuildError("index.html: const SPEC has no ['NN','file.md'] entries; update check_page")
    for name in links:
        if not (Path(spec_dir) / name).exists():
            errors.append(f"SPEC links to spec/{name}, which does not exist")
    if errors:
        raise BuildError("\n".join(errors))
    return len(lit), len(links)


def run(root, check, tables=TABLES):
    root = Path(root)
    page_path = root / "index.html"
    page = page_path.read_text()
    built = build_tables(root / "spec", tables)
    new = replace_block(page, render_block(built))
    steps, links = check_page(new, built, root / "spec")
    rows = sum(len(r) for _, _, r, _ in built)
    if check:
        if new != page:
            raise BuildError("STALE: index.html rule tables differ from spec/; run python3 scripts/build_index_rules.py")
        return f"OK: index.html rule tables match spec/ ({rows} rows, {steps} story steps, {links} part links)"
    page_path.write_text(new)
    return f"Wrote {rows} rule rows to index.html ({steps} story steps, {links} part links checked)"


def main():
    try:
        print(run(ROOT, "--check" in sys.argv))
    except BuildError as err:
        print(err, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
