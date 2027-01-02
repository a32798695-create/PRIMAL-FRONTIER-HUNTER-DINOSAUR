#!/usr/bin/env python3
"""Collects every text that a player can see and compares it with data/ui/translations.csv.

  python3 tools/ui/strings.py                 report: missing and unused keys, broken placeholders; exit code 1 when something is missing
  python3 tools/ui/strings.py --missing FILE  writes the missing keys with the place where they are used

Texts are found in two ways: the text fields of the data files (weapons, species, territories, missions, achievements), and string
literals in scripts and scenes that read like human language. Literals that only look like it stand in tools/ui/not_text.txt."""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data" / "ui" / "translations.csv"
IGNORE = ROOT / "tools" / "ui" / "not_text.txt"
EXTRA = ROOT / "tools" / "ui" / "extra_texts.txt"    # texts that are put together at run time, one per line
FIELDS = r'(?:display_name|description|title|text|hint|goal|objective|summary|short|nickname|label|caption|story|ability_\d_text|name_text|subtitle|lines?|remark)'
STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
CALL_BEFORE = re.compile(r'(\.name = $|\.name\s*==|export_group|export_subgroup|export_category|push_error|push_warning|print|printerr|assert|check|equal|get_node|has_method|call|load|preload|OS\.|Input\.|InputMap|is_action|StringName|find_child|create_from_string|DirAccess|FileAccess|ProjectSettings|set_shader_parameter|get_meta|set_meta|has_meta|add_to_group|is_in_group|@export_enum|@onready|NodePath|ResourceLoader|RegEx|capitalize)\b[^"]*$')


def unescape(s):
    return s.replace("\\n", "\n").replace('\\"', '"').replace("\\t", "\t").replace("\\'", "'").replace("\\\\", "\\")


def human(s):
    """Looks like something to read: words, no path, no identifier, no pure format."""
    t = re.sub(r'%(\d*\.?\d*)[sdf%]|%\+?\d*\.?\d*[sdf]|\[/?[a-z_]+[^\]]*\]', ' ', s)
    if not re.search(r'[A-Za-z]{2,}', t):
        return False
    if re.match(r'^(res|user|uid)://', s) or re.match(r'^#?[0-9a-fA-F]{6,8}$', s):
        return False
    if re.match(r'^[a-z0-9_./:\-]+$', s):            # ids, paths, keys
        return False
    if re.match(r'^[A-Z][A-Za-z0-9]+$', s) and re.search(r'[a-z][A-Z]', s):   # NodeNames
        return False
    return True


def from_data():
    for p in sorted((ROOT / "data").rglob("*.tres")):
        if p.parts[-2] in ("audio", "ui"):
            continue
        src = p.read_text()
        for m in re.finditer(r'^(' + FIELDS + r')\s*=\s*"((?:[^"\\]|\\.)*)"', src, re.M):
            s = unescape(m.group(2))
            if re.search(r'[A-Za-z]{2,}', s):
                yield s, f"{p.relative_to(ROOT)} {m.group(1)}"
        # Packed arrays of texts
        for m in re.finditer(r'^(\w+)\s*=\s*PackedStringArray\((.*?)\)', src, re.M | re.S):
            for q in STRING.finditer(m.group(2)):
                s = unescape(q.group(1))
                if human(s) and (" " in s or s[:1].isupper()):
                    yield s, f"{p.relative_to(ROOT)} {m.group(1)}"


def from_tables(src):
    """Words in tables that reach tr() through the table: tr(WORDS[kind])."""
    for name in set(re.findall(r'tr(?:_static)?\((?:str\()?([A-Z][A-Z_0-9]+)[\[.]', src)):
        block = re.search(r'^const ' + name + r'\b.*?(?=^[a-z#@]|\Z)', src, re.M | re.S)
        for m in STRING.finditer(block.group(0) if block else ""):
            if block.group(0)[max(0, m.start() - 1)] not in "&^" and re.search(r'[A-Za-z]', m.group(1)):
                yield unescape(m.group(1))


def from_scripts():
    for p in sorted((ROOT / "scripts").rglob("*.gd")):
        src = p.read_text()
        for s in from_tables(src):
            yield s, f"{p.relative_to(ROOT)}"
        for no, line in enumerate(src.split("\n"), 1):
            code = line.strip()
            if code.startswith("#") or code.startswith("class_name") or code.startswith("extends"):
                continue
            for m in STRING.finditer(line):
                before = line[:m.start()]
                if before.count('"') % 2 == 1 or re.search(r'#[^"]*$', before) or before.endswith("&") or before.endswith("^"):
                    continue
                s = unescape(m.group(1))
                if re.search(r'\btr(_static)?\($', before) and re.search(r'[A-Za-z]', s):
                    yield s, f"{p.relative_to(ROOT)}:{no}"
                    continue
                if not human(s) or CALL_BEFORE.search(before.split(";")[-1]):
                    continue
                if not (" " in s.strip() or s[:1].isupper() or "tr(" in before[-4:]):
                    continue
                yield s, f"{p.relative_to(ROOT)}:{no}"


def from_scenes():
    for p in sorted((ROOT / "scenes").rglob("*.tscn")):
        for m in re.finditer(r'^(text|tooltip_text|placeholder_text|title|display_name|prompt\w*|verb|label)\s*=\s*"((?:[^"\\]|\\.)*)"', p.read_text(), re.M):
            s = unescape(m.group(2))
            if re.search(r'[A-Za-z]{2,}', s):
                yield s, f"{p.relative_to(ROOT)} {m.group(1)}"


def collect():
    skip = set()
    if IGNORE.exists():
        skip = {unescape(l) for l in IGNORE.read_text().split("\n") if l and not l.startswith("//")}
    found = {}
    for line in EXTRA.read_text().split("\n") if EXTRA.exists() else []:
        if line and not line.startswith("//"):
            found[unescape(line)] = ["tools/ui/extra_texts.txt"]
    for source in (from_data(), from_scripts(), from_scenes()):
        for s, where in source:
            if s not in skip:
                found.setdefault(s, []).append(where)
    return found


def read_csv():
    if not CSV.exists():
        return {}
    with CSV.open(newline="") as f:
        rows = list(csv.reader(f))
    return {r[0]: r[1] for r in rows[1:] if len(r) > 1}


def marks(s):
    return sorted(re.findall(r'%[-+0-9.]*[sdf%]|\{\w+\}', s))


def main():
    found, known = collect(), read_csv()
    missing = {k: v for k, v in found.items() if not known.get(k)}
    unused = [k for k in known if k not in found]
    broken = [k for k, v in known.items() if v and marks(k) != marks(v)]
    if "--missing" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--missing") + 1])
        out.write_text("\n".join(f"{k!r}\t{v[0]}" for k, v in missing.items()))
    else:
        for k, v in list(missing.items())[:40]:
            print("missing:", repr(k)[:90], " ", v[0])
        for k in broken:
            print("placeholders differ:", repr(k)[:90])
    print(f"texts: {len(found)}, translated: {len(found) - len(missing)}, missing: {len(missing)}, unused keys: {len(unused)}, broken placeholders: {len(broken)}")
    sys.exit(1 if missing or broken else 0)


if __name__ == "__main__":
    main()
