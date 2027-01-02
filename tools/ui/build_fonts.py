#!/usr/bin/env python3
"""Downloads the two OFL type families of the interface from npm and merges their unicode subsets into plain TTF files.

Needs: npm on PATH, `pip install fonttools brotli`.
Usage: tools/ui/build_fonts.py            writes assets/fonts/*.ttf and the licence texts
"""
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

from fontTools.merge import Merger, Options
from fontTools.ttLib import TTFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "fonts")
SUBSETS = ("latin", "latin-ext", "cyrillic")

# output file, npm package, weight
FONTS = [
    ("display.ttf", "sofia-sans-extra-condensed", 800),
    ("label.ttf", "sofia-sans-condensed", 700),
    ("text.ttf", "commissioner", 400),
    ("text_strong.ttf", "commissioner", 600),
]


def fetch(package: str, folder: str) -> str:
    target = os.path.join(folder, package)
    if os.path.isdir(target):
        return target
    name = subprocess.run(
        ["npm", "pack", "@fontsource/" + package, "--silent"], cwd=folder, check=True, capture_output=True, text=True
    ).stdout.strip().splitlines()[-1]
    with tarfile.open(os.path.join(folder, name)) as archive:
        archive.extractall(target, filter="data")
    return target


def merge(source: str, package: str, weight: int, out: str, folder: str) -> None:
    parts = []
    for subset in SUBSETS:
        woff = os.path.join(source, "package", "files", f"{package}-{subset}-{weight}-normal.woff2")
        font = TTFont(woff)
        font.flavor = None
        part = os.path.join(folder, f"{package}-{weight}-{subset}.ttf")
        font.save(part)
        parts.append(part)
    drop = ["DSIG", "STAT", "gasp", "prep", "fpgm", "cvt ", "meta"]
    Merger(options=Options(drop_tables=drop)).merge(parts).save(out)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        for file, package, weight in FONTS:
            source = fetch(package, folder)
            merge(source, package, weight, os.path.join(OUT, file), folder)
            family = package.replace("-extra-condensed", "").replace("-condensed", "")
            shutil.copyfile(os.path.join(source, "package", "LICENSE"), os.path.join(OUT, f"OFL-{family}.txt"))
            print(file, os.path.getsize(os.path.join(OUT, file)) // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
