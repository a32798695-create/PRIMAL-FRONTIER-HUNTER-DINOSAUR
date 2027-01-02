#!/usr/bin/env python3
"""Copies finished import results (.godot/imported) from the sibling worktrees into this one, so that big textures are compressed
only once per machine. Only files whose source has exactly the same content and import settings are taken; Godot checks the sums again.
Usage: tools/common/share_imports.py [other checkouts ...]   (default: the main checkout and every folder in .worktrees)"""
import hashlib
import os
import re
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MAIN = ROOT.split("/.worktrees/")[0]


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def settings(path):
    """Import settings without the parts that differ between checkouts."""
    return [l for l in open(path, encoding="utf-8") if not l.startswith(("uid=", "dest_files", "path"))]


others = sys.argv[1:] or [MAIN] + sorted(os.path.join(MAIN, ".worktrees", d) for d in os.listdir(os.path.join(MAIN, ".worktrees")))
others = [o for o in others if os.path.abspath(o) != ROOT and os.path.isdir(os.path.join(o, ".godot/imported"))]
os.makedirs(os.path.join(ROOT, ".godot/imported"), exist_ok=True)
taken = open_left = 0
for folder, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if not d.startswith(".") and d != "builds"]
    for f in files:
        if not f.endswith(".import") or f.endswith(".glsl.import"):  # shaders may include other files, and compile at once
            continue
        rel = os.path.relpath(os.path.join(folder, f), ROOT)
        source = rel[:-7]
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        found = re.search(r"dest_files=\[(.*?)\]", text, re.S)
        dest = re.findall(r'"res://([^"]+)"', found[1]) if found else []
        if not dest or not os.path.exists(os.path.join(ROOT, source)):
            continue
        base = re.match(r"(.*-[0-9a-f]{32})\.", dest[0])
        if not base:
            continue
        sums = base[1] + ".md5"
        if all(os.path.exists(os.path.join(ROOT, d)) for d in dest + [sums]):
            continue
        open_left += 1
        for o in others:
            if not all(os.path.exists(os.path.join(o, p)) for p in dest + [sums, rel, source]):
                continue
            want = 'source_md5="%s"' % md5(os.path.join(ROOT, source))
            if want not in open(os.path.join(o, sums)).read() or settings(os.path.join(o, rel)) != settings(os.path.join(ROOT, rel)):
                continue
            for p in dest + [sums]:
                shutil.copy2(os.path.join(o, p), os.path.join(ROOT, p))
            taken += 1
            open_left -= 1
            break
print("shared imports: %d taken, %d left to import" % (taken, open_left))
