#!/usr/bin/env python3
"""Tree photographs -> two texture arrays and data/world/plants.json (sizes, roles, where each picture lies)."""
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage

from pack_arrays import ROOT, TEX, array_import
from plantmesh import SCRATCH

SIDE = 2048
CELL = {"redwood": (256, 512), "spruce": (128, 256), "cypress": (128, 256), "araucaria": (128, 256), "snag": (128, 256), "tree_fern": (128, 128), "cycad": (128, 128), "sapling": (128, 128)}


def linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)


def shrink(img, w, h):
    """Area average of one picture (H, W, C)."""
    a = np.stack([np.asarray(Image.fromarray(img[..., k].astype(np.float32), "F").resize((w, h), Image.BOX)) for k in range(img.shape[-1])], -1)
    return a


def bleed(rgb, alpha):
    """Colour of the nearest covered texel under transparent ones, so that small mip levels do not get a dark rim."""
    hole = alpha < 0.02
    if hole.all():
        return rgb
    idx = ndimage.distance_transform_edt(hole, return_distances=False, return_indices=True)
    out = rgb[idx[0], idx[1]]
    soft = np.stack([ndimage.gaussian_filter(out[..., k], 2.0) for k in range(3)], -1)
    return np.where(hole[..., None], soft, rgb)


def main():
    info = json.load(open(os.path.join(SCRATCH, "plants/plants.json")))
    frames = json.load(open(os.path.join(SCRATCH, "impostors/frames.json")))
    order = sorted(frames, key=lambda i: (-CELL.get(i.rsplit("_", 1)[0], (256, 256))[0] * CELL.get(i.rsplit("_", 1)[0], (256, 256))[1], i))
    shelves, color, shape = [], [], []      # shelf: layer, y, height, used width
    layer, top = 0, 0
    place = {}
    for i in order:
        w, h = CELL.get(i.rsplit("_", 1)[0], (256, 256))
        W, H = w * 8, h * 2
        for s in shelves:
            if s[2] == H and s[3] + W <= SIDE:
                place[i] = (s[0], s[3], s[1], w, h)
                s[3] += W
                break
        else:
            if top + H > SIDE:
                layer, top = layer + 1, 0
            shelves.append([layer, top, H, W])
            place[i] = (layer, 0, top, w, h)
            top += H
    n = layer + 1
    A = np.zeros((n * SIDE, SIDE, 4), np.uint8)
    B = np.zeros((n * SIDE // 2, SIDE // 2, 3), np.uint8)
    B[:] = (128, 128, 255)
    for i, (la, x, y, w, h) in place.items():
        c = np.asarray(Image.open(os.path.join(SCRATCH, "impostors/%s_c.png" % i)), np.float32) / 255
        q = np.asarray(Image.open(os.path.join(SCRATCH, "impostors/%s_n.png" % i)), np.float32) / 255
        for row in range(2):
            for k in range(8):
                src = np.s_[row * 768:(row + 1) * 768, k * 512:(k + 1) * 512]
                a = c[src][..., 3]
                m = shrink(np.concatenate([linear(c[src][..., :3]) * a[..., None], a[..., None], linear(q[src][..., :3]) * a[..., None]], -1), w, h)
                al = np.clip(m[..., 3], 0, 1)
                rgb = bleed(m[..., :3] / np.maximum(al, 1e-3)[..., None], al)
                nrm = bleed(m[..., 4:7] / np.maximum(al, 1e-3)[..., None], al)
                Y, X = la * SIDE + y + row * h, x + k * w
                A[Y:Y + h, X:X + w, :3] = np.clip(srgb(rgb) * 255 + 0.5, 0, 255)
                A[Y:Y + h, X:X + w, 3] = al * 255 + 0.5
                B[Y // 2:(Y + h) // 2, X // 2:(X + w) // 2] = np.clip(shrink(nrm, w // 2, h // 2) * 255 + 0.5, 0, 255)
    out = os.path.join(TEX, "plants")
    for arr, name, kw in ((A, "impostor_albedo", dict(quality=90, alpha_quality=95)), (B, "impostor_normal", dict(quality=90))):
        p = os.path.join(out, name + ".webp")
        Image.fromarray(arr).save(p, method=5, exact=True, **kw)
        array_import(p, n)
        print(os.path.relpath(p, ROOT), n, "layers %.1f MB" % (os.path.getsize(p) / 1e6))
    plants = []
    for name, p in info.items():
        for v, meta in enumerate(p["variants"]):
            i = "%s_%d" % (name, v)
            e = dict(id=i, species=name, role=p["role"], height=meta["height"], radius=meta["radius"], crown=meta["crown"], triangles=meta["triangles"])
            if i in place:
                la, x, y, w, h = place[i]
                e.update(layer=la, rect=[x / SIDE, y / SIDE, w / SIDE, h / SIDE], reach=frames[i]["radius"], mid=frames[i]["mid"], half=frames[i]["half"])
            plants.append(e)
    json.dump(plants, open(os.path.join(ROOT, "data/world/plants.json"), "w"), indent=1)
    print(len(plants), "plants")


if __name__ == "__main__":
    main()
