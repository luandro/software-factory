#!/usr/bin/env python3
"""Build the rule tables in index.html from the rule tables in spec/.

spec/ is the source of truth. index.html shows every router's rule table,
and this script writes them into index.html between the markers
BEGIN GENERATED:rules and END GENERATED:rules. Do not edit that block by hand.

  python3 scripts/build_index_rules.py          rewrite the block
  python3 scripts/build_index_rules.py --check  fail if the block is stale

Both modes also fail, with a message, when:
- a rule table in spec/ is not listed in TABLES below, or a listed table is
  missing. A rule table is a table under a heading that mentions "rules" whose
  first column holds rule ids: its header is Id, Rule id or Rule, or its first
  cell looks like an id (D1, TR3);
- a rule id appears twice;
- a rule table row has no rule id, a different number of cells from its header,
  or more than 3 cells;
- a story step lights a rule id, or names a table (t:'...'), that its
  station (EX[at][3] in index.html) does not show;
- a station's "Full spec" link names a file that does not exist under spec/;
- any of the anchors this script relies on cannot be found.
"""
import html as html_lib
import json
import os
import re
import sys
import tempfile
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


ID = re.compile(r"[A-Z]+\d+")
SEPARATOR = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
FENCE = re.compile(r"^\s*(\x60{3,}|~{3,})(.*)$")


def read_text(path, newline=None):
    try:
        with open(path, encoding="utf-8", newline=newline) as handle:
            return handle.read()
    except UnicodeDecodeError as err:
        raise BuildError(f"{path} is not valid utf-8 ({err.reason} at byte {err.start})")


def md_to_text(cell):
    """Plain text from a markdown table cell, HTML-escaped for index.html."""
    cell = cell.replace("\\|", "|")
    cell = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cell)
    cell = re.sub(r"\*\*([^*]+)\*\*", r"\1", cell)
    cell = re.sub(r"\x60([^\x60]+)\x60", r"\1", cell)
    return html_lib.escape(cell.strip(), quote=False)


def split_row(line):
    r"""Cells of a markdown table row.

    Leading and closing pipes are optional, and an escaped pipe (\|) stays inside
    its cell, also at the end of the last cell.
    """
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())]
    if len(cells) > 1 and cells[0] == "":
        cells = cells[1:]
    if len(cells) > 1 and cells[-1] == "":
        cells = cells[:-1]
    return cells


def is_separator(line, header):
    """A GFM delimiter row for this header: one cell per header cell, hyphens of any length."""
    if not SEPARATOR.match(line):
        return False
    if "|" not in line and len(header) > 1:
        return False
    return len(split_row(line)) == len(header)


def markdown_tables(text):
    """(heading, header cells, rows) for every table outside fenced code blocks."""
    lines = text.split("\n")
    heading, fenced, i = "", None, 0
    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line)
        if fenced:
            # A fence closes only with the same character, at least as long, and nothing after it.
            if fence and fence.group(1)[0] == fenced[0] and len(fence.group(1)) >= fenced[1] and not fence.group(2).strip():
                fenced = None
            i += 1
            continue
        if fence:
            fenced = (fence.group(1)[0], len(fence.group(1)))
            i += 1
            continue
        if re.match(r"#{1,6}\s", line):
            heading = line.lstrip("#").strip()
        if "|" in line and i + 1 < len(lines) and is_separator(lines[i + 1], split_row(line)):
            header = split_row(line)
            rows, j = [], i + 2
            # GFM rows may omit the leading pipe; the table ends at a blank line or a line without a pipe.
            while j < len(lines) and lines[j].strip() and "|" in lines[j] and not re.match(r"#{1,6}\s", lines[j]):
                rows.append(split_row(lines[j]))
                j += 1
            yield heading, header, rows
            i = j
            continue
        i += 1


def is_rule_table(heading, header, rows):
    """A table under a heading that mentions rules, keyed by an id column."""
    if "rules" not in heading.lower():
        return False
    first = header[0].strip().lower() if header else ""
    return first in ("id", "rule id", "rule") or bool(rows and ID.fullmatch(rows[0][0]))


def rule_tables(spec_dir):
    """Every rule table in spec/: {(file, heading): rows}."""
    found = {}
    for path in sorted(Path(spec_dir).glob("*.md")):
        for heading, header, rows in markdown_tables(read_text(path)):
            if not is_rule_table(heading, header, rows):
                continue
            key = (path.name, heading)
            if key in found:
                raise BuildError(f"spec/{path.name}: two rule tables under '{heading}'")
            found[key] = (header, rows)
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
        header, table_rows = found[(fname, heading)]
        for cells in table_rows:
            where = f"spec/{fname} '{heading}'"
            if not cells or not ID.fullmatch(cells[0]):
                errors.append(f"{where}: row without a rule id: {cells}")
                continue
            if cells[0] in seen:
                errors.append(f"rule id {cells[0]} appears twice: in '{seen[cells[0]]}' and '{key}'")
                continue
            seen[cells[0]] = key
            if len(cells) != len(header):
                errors.append(f"{where}: row {cells[0]} has {len(cells)} cells but the header has {len(header)}"
                              " (escape a pipe inside a cell as \\|)")
                continue
            if len(cells) > 3:
                errors.append(f"{where}: row {cells[0]} has {len(cells)} cells; at most 3 fit the table in index.html")
                continue
            cells = (cells + ["", ""])[:3]
            rows.append([cells[0]] + [md_to_text(c) for c in cells[1:]])
        if not rows:
            errors.append(f"spec/{fname} '{heading}': table has no rows")
        out.append((key, title, rows, sem))
    if errors:
        raise BuildError("\n".join(errors))
    return out


def js_json(value):
    """JSON that is safe inside an inline <script>."""
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def render_block(tables):
    lines = [BEGIN, "const SEM=" + js_json(SEMANTICS) + ";", "const T={"]
    lines.append(",\n".join(f"{key}:" + js_json([title, rows, sem]) for key, title, rows, sem in tables))
    lines.append("};")
    lines.append(END)
    return "\n".join(lines)


def block_span(page):
    if page.count(BEGIN) != 1 or page.count(END) != 1:
        raise BuildError("index.html: expected exactly one BEGIN GENERATED:rules marker and one END marker")
    start, end = page.index(BEGIN), page.index(END)
    if end < start:
        raise BuildError("index.html: END GENERATED:rules comes before BEGIN")
    return start, end + len(END)


def replace_block(page, block):
    start, end = block_span(page)
    return page[:start] + block + page[end:]


ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


class JsParser:
    """Reads the JavaScript literals index.html uses: objects, arrays, strings, numbers, null."""

    def __init__(self, text, refs=False):
        self.text, self.i, self.refs = text, 0, refs

    def fail(self, what):
        raise BuildError(f"index.html: cannot read {what} near: {self.text[self.i:self.i + 40]!r}")

    def space(self):
        while self.i < len(self.text) and self.text[self.i] in " \t\r\n":
            self.i += 1

    def value(self):
        self.space()
        ch = self.text[self.i:self.i + 1]
        if ch == "{":
            return self.obj()
        if ch == "[":
            return self.arr()
        if ch in ("'", '"', "\x60"):
            return self.string()
        m = re.compile(r"-?\d+(\.\d+)?|(?:null|true|false)(?![\w$.])").match(self.text, self.i)
        if not m and self.refs:
            ref = re.compile(r"[A-Za-z_$][\w$]*(\.[A-Za-z_$][\w$]*)*").match(self.text, self.i)
            if ref:
                self.i = ref.end()
                return {"ref": ref.group(0)}
        if not m:
            self.fail("a value")
        self.i = m.end()
        word = m.group(0)
        if word in ("null", "true", "false"):
            return {"null": None, "true": True, "false": False}[word]
        return float(word) if "." in word else int(word)

    def string(self):
        quote, self.i, out = self.text[self.i], self.i + 1, []
        while self.i < len(self.text):
            ch = self.text[self.i]
            if ch == "\\":
                if self.i + 1 >= len(self.text):
                    self.fail("a string ending in a backslash")
                out.append(self.escape())
                continue
            if ch == quote:
                self.i += 1
                return "".join(out)
            if quote == "\x60" and self.text.startswith("$" + "{", self.i):
                self.fail("a template string with an expression")
            out.append(ch)
            self.i += 1
        self.fail("a string")

    def escape(self):
        """The text one backslash escape stands for."""
        ch = self.text[self.i + 1]
        if ch not in "xu":
            self.i += 3 if self.text.startswith("\r\n", self.i + 1) else 2
            # A backslash before a line break continues the string; any other character stands for itself.
            return "" if ch in "\r\n" else ESCAPES.get(ch, ch)
        digits = r"x([0-9a-fA-F]{2})" if ch == "x" else r"u(?:([0-9a-fA-F]{4})|\{([0-9a-fA-F]+)\})"
        m = re.compile(digits).match(self.text, self.i + 1)
        code = int(next(g for g in m.groups() if g), 16) if m else None
        if code is None or code > 0x10FFFF:
            self.fail("a string escape")
        self.i = m.end()
        return chr(code)

    def arr(self):
        self.i += 1
        out = []
        while True:
            self.space()
            if self.text[self.i:self.i + 1] == "]":
                self.i += 1
                return out
            out.append(self.value())
            self.space()
            if self.text[self.i:self.i + 1] == ",":
                self.i += 1
            elif self.text[self.i:self.i + 1] != "]":
                self.fail("an array")

    def obj(self):
        self.i += 1
        out = {}
        while True:
            self.space()
            if self.text[self.i:self.i + 1] == "}":
                self.i += 1
                return out
            if self.text[self.i:self.i + 1] in ("'", '"'):
                key = self.string()
            else:
                m = re.compile(r"[A-Za-z_$][\w$]*").match(self.text, self.i)
                if not m:
                    self.fail("an object key")
                key, self.i = m.group(0), m.end()
            self.space()
            if self.text[self.i:self.i + 1] != ":":
                self.fail("an object")
            self.i += 1
            out[key] = self.value()
            self.space()
            if self.text[self.i:self.i + 1] == ",":
                self.i += 1
            elif self.text[self.i:self.i + 1] != "}":
                self.fail("an object")


def js_const(page, name, refs=False):
    """The literal assigned by 'const NAME=' in index.html; refs=True reads names like STX.src as references."""
    m = re.search(r"\bconst " + re.escape(name) + r"\s*=\s*", page)
    if not m:
        raise BuildError(f"index.html: const {name}=... not found; update check_page")
    return JsParser(page[m.end():], refs).value()


def story_steps(page):
    """Every step of every story in const ISS, read as literals."""
    stories = js_const(page, "ISS")
    if not isinstance(stories, list) or not stories:
        raise BuildError("index.html: const ISS is not a non-empty list of stories; update check_page")
    steps = []
    for story in stories:
        if not isinstance(story, dict) or not isinstance(story.get("steps"), list):
            raise BuildError(f"index.html: story {str(story)[:40]} has no steps list; update check_page")
        steps.extend(story["steps"])
    return steps


def check_page(page, tables, spec_dir):
    """Check the page's stations, stories, example artifacts and spec links against the generated tables."""
    errors = []
    keys = {key for key, _, _, _ in tables}
    ids = {key: {row[0] for row in rows} for key, _, rows, _ in tables}

    stations = js_const(page, "EX")
    if not isinstance(stations, dict) or not stations:
        raise BuildError("index.html: const EX is not a non-empty object; update check_page")
    shown = {}
    for name, entry in stations.items():
        if not isinstance(entry, list):
            raise BuildError(f"index.html: EX entry '{name}' is not a list; update check_page")
        tabs = entry[3] if len(entry) > 3 and entry[3] else []
        if not isinstance(tabs, list) or not all(isinstance(tk, str) for tk in tabs):
            raise BuildError(f"index.html: EX entry '{name}' has tables {tabs!r}, not a list of names; update check_page")
        for tk in tabs:
            if tk not in keys:
                errors.append(f"station '{name}' shows table '{tk}', which does not exist")
        shown[name] = [tk for tk in tabs if tk in keys]

    steps = story_steps(page)
    stories = js_const(page, "ISS")
    examples = js_const(page, "EXS", refs=True)
    if not isinstance(examples, list):
        raise BuildError("index.html: const EXS is not a list; update check_page")
    # EXS[0] belongs to the tour, which is added in front of ISS at run time.
    if len(examples) != len(stories) + 1:
        errors.append(f"EXS has {len(examples)} entries; expected {len(stories) + 1} (the tour, then one per story)")
    for k, story in enumerate(stories):
        ex = examples[k + 1] if k + 1 < len(examples) else None
        if ex is not None and not isinstance(ex, list):
            raise BuildError(f"index.html: EXS[{k + 1}] is not a list; update check_page")
        if ex is not None and len(ex) != len(story.get("steps", [])):
            errors.append(f"EXS[{k + 1}] has {len(ex)} example artifacts but story '{story.get('title')}' has {len(story.get('steps', []))} steps; they pair by position")
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get("m", []), list):
            raise BuildError(f"index.html: story step {str(step)[:40]} is not an object with an m list; update check_page")
        if not isinstance(step.get("at"), str) or not all(isinstance(i, str) for i in step.get("m") or []):
            raise BuildError(f"index.html: story step {str(step)[:40]} needs text in at and in every m entry; update check_page")
    lit = [s for s in steps if s.get("m")]
    if not lit:
        raise BuildError("index.html: found no story steps with m:[...]; the story format changed, update check_page")
    for step in steps:
        at = step.get("at")
        label = f"story step at '{at}' ({str(step.get('d', ''))[:40]}...)"
        if at not in stations:
            errors.append(f"{label}: station '{at}' is not in EX")
            continue
        tabs = shown[at]
        if step.get("t") and step["t"] not in tabs:
            errors.append(f"{label}: names table '{step['t']}', which station '{at}' does not show")
        for rule_id in step.get("m") or []:
            if not any(rule_id in ids[tk] for tk in tabs):
                errors.append(f"{label}: lights {rule_id}, which no table of station '{at}' has")

    spec_map = js_const(page, "SPEC")
    if not isinstance(spec_map, dict) or not spec_map:
        raise BuildError("index.html: const SPEC is not a non-empty object; update check_page")
    links = 0
    for station, entry in spec_map.items():
        if not (isinstance(entry, list) and len(entry) == 2 and all(isinstance(x, str) for x in entry)):
            raise BuildError(f"index.html: SPEC entry '{station}' is not ['NN','NN-part.md']; update check_page")
        number, name = entry
        links += 1
        if station not in stations:
            errors.append(f"SPEC entry '{station}' is not a station in EX")
        if not re.fullmatch(r"\d\d-[\w-]+\.md", name) or not name.startswith(number + "-"):
            errors.append(f"SPEC entry '{station}' says part {number} but links to {name}")
        elif not (Path(spec_dir) / name).is_file():
            errors.append(f"SPEC links to spec/{name}, which does not exist")
    if errors:
        raise BuildError("\n".join(errors))
    return len(lit), links


def write_atomic(path, text):
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".index-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.chmod(tmp, mode)  # not os.fchmod, which Windows lacks before Python 3.13
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def run(root, check, tables=None):
    tables = TABLES if tables is None else tables
    root = Path(root)
    page_path = root / "index.html"
    page = read_text(page_path, newline="")  # keep a CRLF checkout's line endings
    built = build_tables(root / "spec", tables)
    eol = "\r\n" if "\r\n" in page else "\n"
    new = replace_block(page, render_block(built).replace("\n", eol))
    steps, links = check_page(new, built, root / "spec")
    rows = sum(len(r) for _, _, r, _ in built)
    if check:
        if new != page:
            raise BuildError("STALE: index.html rule tables differ from spec/; run python3 scripts/build_index_rules.py")
        return f"OK: index.html rule tables match spec/ ({rows} rows, {steps} story steps that light rules, {links} part links)"
    write_atomic(page_path, new)
    return f"Wrote {rows} rule rows to index.html ({steps} story steps that light rules, {links} part links checked)"


USAGE = "usage: build_index_rules.py [--check]"


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if any(a != "--check" for a in args):
        print(USAGE, file=sys.stderr)
        sys.exit(2)
    try:
        print(run(ROOT, "--check" in args))
    except (BuildError, OSError) as err:
        print(err, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
