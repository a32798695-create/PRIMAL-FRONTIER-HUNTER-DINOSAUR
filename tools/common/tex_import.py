#!/usr/bin/env python3
"""Writes Godot import settings for textures used in 3D: VRAM compression and mipmaps, normal maps marked as such.

Without this a headless import stores every texture uncompressed (slow loading, four to eight times the memory on a phone).
Run it after creating textures and before tools/common/import.sh. Safe to run again.

Usage: tools/common/tex_import.py [options] file_or_folder...
  --hq            colour maps (*_albedo, *_color, *_diffuse) in BPTC / ASTC 4x4: only for heroes (animals, weapons, hands), because
                  encoding takes about 15 s per 2048 map on the CPU. Normal and ORM maps stay in the fast formats, which suit them.
  --lossless      no VRAM compression but mipmaps (height maps, data textures: add --no-mips if needed)
  --no-mips
  --limit N       largest side in pixels inside the game
Files ending in _normal/_n/_nrm are treated as normal maps.
"""
import argparse
import os
import re
import sys

EXT = (".png", ".webp", ".jpg", ".jpeg", ".tga")


def settings(path, a):
    stem = os.path.splitext(os.path.basename(path))[0]
    normal = bool(re.search(r"_(normal|nrm|n)$", stem))
    return {
        "compress/mode": "0" if a.lossless else "2",
        "compress/high_quality": "true" if a.hq and re.search(r"(albedo|color|diffuse)", stem) else "false",
        "compress/normal_map": "1" if normal else "2",
        "mipmaps/generate": "false" if a.no_mips else "true",
        "process/fix_alpha_border": "true",
        "process/size_limit": str(a.limit),
        "detect_3d/compress_to": "0",
    }


def write(path, want):
    imp = path + ".import"
    if not os.path.exists(imp):
        body = ['[remap]', '', 'importer="texture"', 'type="CompressedTexture2D"', '', '[deps]', '', '[params]', '']
        body += [f"{k}={v}" for k, v in want.items()]
        open(imp, "w").write("\n".join(body) + "\n")
        return True
    text = open(imp).read()
    new = text
    for k, v in want.items():
        line = re.compile(rf"^{re.escape(k)}=.*$", re.M)
        new = line.sub(lambda _m: f"{k}={v}", new) if line.search(new) else new.rstrip("\n") + f"\n{k}={v}\n"
    if new != text:
        open(imp, "w").write(new)
        return True
    return False


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="+")
    p.add_argument("--hq", action="store_true")
    p.add_argument("--lossless", action="store_true")
    p.add_argument("--no-mips", action="store_true")
    p.add_argument("--limit", type=int, default=0)
    a = p.parse_args()
    files = []
    for q in a.paths:
        if os.path.isdir(q):
            files += [os.path.join(r, f) for r, _d, fs in os.walk(q) for f in fs if f.lower().endswith(EXT)]
        else:
            files.append(q)
    changed = sum(write(f, settings(f, a)) for f in files)
    print(f"{len(files)} textures, {changed} import files written; now run tools/common/import.sh")


if __name__ == "__main__":
    sys.exit(main())
