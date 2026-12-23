#!/usr/bin/env python3
"""progress.py PORT RPX [--write]: how much of the game's code is decompiled, named and described.

PORT is a checkout of ZeldaWWHDRecomp (its recompiler finds the functions), RPX the USA game's own cking.rpx.
Per share, by count and by code bytes:

- C: functions with verified source in wwhd_src/ (the address comment above each definition);
- named: those, and the callees a unit names in an `ext` line, unless the name is only the address;
- noted: functions whose address a page under docs/ mentions.

--write puts the table in the README between `<!-- progress -->` and `<!-- /progress -->`.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK = re.compile(r"^\s*/\* (02[0-9A-F]{6})\b[^*]*\*/[ \t]*\n?(?:\s*//[^\n]*\n)*([^\n]*)", re.M)
EXT = re.compile(r"^\s*ext (02[0-9A-F]{6})\s+([^\n]*)", re.M)
ADDRESS = re.compile(r"\b(?:0x)?(02[0-9A-Fa-f]{6})\b")
FUNCTION_NAME = re.compile(r"([~\w:]+)\s*\(")
BEGIN, END = "<!-- progress -->", "<!-- /progress -->"


def functions(port, rpx):
    sys.path.insert(0, str(port / "tools/recomp"))
    from recomp import Recompiler
    r = Recompiler(str(rpx))
    return {a: r.func_end(a) - a for a in r.sorted_entries}


def is_named(address, declaration):
    found = FUNCTION_NAME.search(declaration)
    return not found or address.lower() not in found.group(1).lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port", type=Path)
    ap.add_argument("rpx", type=Path)
    ap.add_argument("--write", action="store_true", help="put the table in README.md")
    a = ap.parse_args()
    size = functions(a.port, a.rpx)
    source, named, noted = set(), set(), set()
    for path in (ROOT / "wwhd_src").rglob("*"):
        if path.suffix not in (".cpp", ".h"):
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in (MARK, EXT) if path.suffix == ".cpp" else (EXT,):
            for address, declaration in pattern.findall(text):
                if pattern is MARK:
                    source.add(int(address, 16))
                if is_named(address, declaration):
                    named.add(int(address, 16))
    for path in (ROOT / "docs").rglob("*.md"):
        noted.update(int(x, 16) for x in ADDRESS.findall(path.read_text(encoding="utf-8")))
    total = sum(size.values())
    lines = [f"Of {len(size):,} functions the recompiler finds ({total:,} bytes of code):", "",
             "| | Functions | Share | Share of code bytes |", "|---|---:|---:|---:|"]
    for label, found in (("Verified C++", source), ("Named", named), ("Mentioned in `docs/`", noted)):
        found = found & size.keys()
        lines.append(f"| {label} | {len(found):,} | {len(found) / len(size):.1%} "
                     f"| {sum(size[f] for f in found) / total:.1%} |")
    table = "\n".join(lines)
    print(table)
    if a.write:
        readme = ROOT / "README.md"
        text = readme.read_text(encoding="utf-8")
        head, rest = text.split(BEGIN)
        readme.write_text(head + BEGIN + "\n" + table + "\n" + END + rest.split(END)[1], encoding="utf-8")


if __name__ == "__main__":
    main()
