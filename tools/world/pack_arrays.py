#!/usr/bin/env python3
"""Stacks single layers into the strips that Godot imports as Texture2DArray and writes their import settings.
Usage: pack_arrays.py ground|bark|foliage ..."""
import os
import sys

import numpy as np
from PIL import Image

from gen_maps import LAYERS

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
TEX = os.path.join(ROOT, "assets/textures/environment")

ARRAY_IMPORT = """[remap]

importer="2d_array_texture"
type="CompressedTexture2DArray"

[deps]

source_file="res://{res}"

[params]

compress/mode=2
compress/high_quality={hq}
compress/high_quality_mode={hqm}
compress/lossy_quality=0.9
compress/hdr_compression=1
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
slices/horizontal=1
slices/vertical={n}
"""

FLAT_IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://{res}"

[params]

compress/mode={mode}
compress/high_quality={hq}
compress/high_quality_mode={hqm}
compress/normal_map={normal}
compress/channel_pack=0
mipmaps/generate={mips}
mipmaps/preserve_alpha_test_coverage={cover}
mipmaps/alpha_test_threshold=0.5
process/fix_alpha_border={border}
process/size_limit=0
detect_3d/compress_to=0
"""


def write_import(path, text):
    """Keeps uid and destination lines of an existing file and only replaces the parameters."""
    imp = path + ".import"
    if os.path.exists(imp):
        old = open(imp).read()
        new = text.split("[params]")[1]
        want = dict(l.split("=", 1) for l in new.splitlines() if "=" in l)
        lines = []
        for l in old.splitlines():
            k = l.split("=", 1)[0]
            lines.append("%s=%s" % (k, want.pop(k)) if k in want else l)
        lines += ["%s=%s" % kv for kv in want.items()]
        out = "\n".join(lines) + "\n"
        if out == old:
            return
        text = out
    open(imp, "w").write(text)


def array_import(path, n, hq=True, max_quality=True):
    write_import(path, ARRAY_IMPORT.format(res=os.path.relpath(path, ROOT), n=n, hq=str(hq).lower(), hqm=1 if max_quality else 2))


def flat_import(path, mode=2, hq=False, normal=False, mips=True, cover=False, border=True, max_quality=True):
    write_import(path, FLAT_IMPORT.format(res=os.path.relpath(path, ROOT), mode=mode, hq=str(hq).lower(), hqm=1 if max_quality else 2, normal=1 if normal else 2,
                                          mips=str(mips).lower(), cover=str(cover).lower(), border=str(border).lower()))


def ground():
    src = os.path.join(ROOT, ".scratch/ground")
    a = np.concatenate([np.asarray(Image.open(os.path.join(src, n + "_a.png"))) for n in LAYERS], 0)
    b = np.concatenate([np.asarray(Image.open(os.path.join(src, n + "_b.png")))[..., :3] for n in LAYERS], 0)
    os.makedirs(os.path.join(TEX, "terrain"), exist_ok=True)
    pa = os.path.join(TEX, "terrain/ground_albedo.webp")
    pb = os.path.join(TEX, "terrain/ground_normal_rough.jpg")
    Image.fromarray(a).save(pa, quality=90, method=5, exact=True)
    Image.fromarray(b).save(pb, quality=90, subsampling=0, optimize=True)
    array_import(pa, len(LAYERS))
    array_import(pb, len(LAYERS))
    for p in (pa, pb):
        print(os.path.relpath(p, ROOT), "%.1f MB" % (os.path.getsize(p) / 1e6))


if __name__ == "__main__":
    for what in sys.argv[1:]:
        globals()[what]()
