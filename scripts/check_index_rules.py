#!/usr/bin/env python3
"""Check that index.html agrees with the rule tables in spec/.

spec/ is the source of truth. index.html carries a copy of every rule table
for the main view. This check fails when:
- a rule id is missing, extra or out of order in index.html for its table;
- a story step lights a rule id that its table does not have;
- a station's "Full spec" link names a file that does not exist under spec/.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROW = re.compile(r"^\| ((?:TR|SZ|SE|C|Q|D|S|P|B|G|R|M|W)\d+) \|", re.M)


def prefix(rule_id):
    return re.sub(r"\d+$", "", rule_id)


def spec_ids():
    groups = {}
    for path in sorted((ROOT / "spec").glob("*.md")):
        for rule_id in ROW.findall(path.read_text()):
            groups.setdefault(prefix(rule_id), []).append(rule_id)
    return groups


def index_tables(html):
    start = html.index("const T={")
    end = html.index("const EX={", start)
    block = html[start:end]
    tables = {}
    for match in re.finditer(r'(\w+):\["[^"]*",\[(.*?)\]\]\]', block, re.S):
        rows = json.loads("[" + match.group(2) + "]]")
        tables[match.group(1)] = [row[0] for row in rows]
    return tables


def main():
    html = (ROOT / "index.html").read_text()
    errors = []
    tables = index_tables(html)
    groups = {}
    for ids in tables.values():
        for rule_id in ids:
            groups.setdefault(prefix(rule_id), []).append(rule_id)
    want = spec_ids()
    for key in sorted(set(want) | set(groups)):
        if want.get(key, []) != groups.get(key, []):
            errors.append(f"rule ids {key}: spec/ has {want.get(key, [])}, index.html has {groups.get(key, [])}")

    for match in re.finditer(r"t:'(\w+)',(?:g:\d+,)?m:\[([^\]]*)\]", html):
        table, lit = match.group(1), re.findall(r"'([^']+)'", match.group(2))
        for rule_id in lit:
            if rule_id not in tables.get(table, []):
                errors.append(f"story step lights {rule_id}, which table {table} does not have")

    spec_map = re.search(r"const SPEC=\{(.*?)\};", html, re.S)
    for name in re.findall(r"'(\d\d-[\w-]+\.md)'", spec_map.group(1) if spec_map else ""):
        if not (ROOT / "spec" / name).exists():
            errors.append(f"SPEC links to spec/{name}, which does not exist")

    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print(f"OK: index.html matches spec/ ({sum(len(v) for v in tables.values())} rule rows)")


if __name__ == "__main__":
    main()
