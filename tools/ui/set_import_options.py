#!/usr/bin/env python3
"""Sets the import options that differ from Godot's defaults for interface pictures (mip maps, because icons are shown
far below their native size). Run after the first import of new files, then import again."""
import glob
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MIPMAPS = ["assets/icons/**/*.png.import", "assets/ui/textures/*.png.import", "assets/ui/logo/*.png.import", "assets/ui/art/*.import"]


def main() -> None:
    changed = 0
    for pattern in MIPMAPS:
        for path in glob.glob(os.path.join(ROOT, pattern), recursive=True):
            text = open(path, encoding="utf-8").read()
            new = re.sub(r"mipmaps/generate=false", "mipmaps/generate=true", text)
            if new != text:
                open(path, "w", encoding="utf-8").write(new)
                changed += 1
    print(changed, "import files changed")


if __name__ == "__main__":
    main()
