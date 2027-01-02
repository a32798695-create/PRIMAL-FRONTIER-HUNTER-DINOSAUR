#!/usr/bin/env python3
"""The map of the minimap and the map screen: the real land, painted like a field map. -> assets/textures/environment/terrain/map.webp (1 m per pixel, north up)"""
import json
import os
import pickle

from wnoise import fbm, mix, smoothstep  # first: it sets the thread count before numba starts
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import layout as L
from pack_arrays import TEX, flat_import
from splat import hexes, srgb

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/world")
N = 2048


def main():
    land, maps = np.load(os.path.join(OUT, "land_1.npz")), np.load(os.path.join(OUT, "maps.npz"))
    H, water, W = land["skin"][:N, :N].astype(np.float32), land["water"][:N, :N], maps["W"][:, :N, :N].astype(np.float32)
    forest = ndimage.gaussian_filter(maps["forest"][:N, :N].astype(np.float32), 5)
    c = np.arange(N) - 1024.0
    X, Z = np.meshgrid(c, c)
    col = lambda *h: hexes(*h)[0].astype(np.float32)  # noqa: E731
    # ground colours of the twelve layers, muted like water colours on paper
    pal = hexes("#8a8350", "#7d8648", "#98975a", "#c6a766", "#b08d62", "#8f7a5c", "#6f6b4a", "#b3a48a", "#d4bd8c", "#a39c8e", "#b9744c", "#86764c").astype(np.float32)
    wsum = np.stack([ndimage.gaussian_filter(w, 3.0) for w in W])
    wsum = (wsum / wsum.sum(0)) ** 1.6
    wsum /= wsum.sum(0)
    img = np.einsum("kij,kc->ijc", wsum, pal)
    img = mix(img, col("#66743f"), (smoothstep(0.15, 0.75, forest) * 0.62)[..., None])
    img *= (1 + 0.20 * fbm(X, Z, 120.0, 4, 401) + 0.10 * fbm(X, Z, 14.0, 3, 402))[..., None]
    # relief: light from the north-west as on every printed map, soft far shape plus sharp near shape
    def shade(h, k):
        gy, gx = np.gradient(h)
        n = np.sqrt((gx * k) ** 2 + (gy * k) ** 2 + 1)
        return (0.50 * gx * k + 0.50 * gy * k + 0.70) / n / 0.70
    s = 0.55 * shade(ndimage.gaussian_filter(H, 9.0), 1.5) + 0.45 * shade(ndimage.gaussian_filter(H, 1.6), 1.0)
    img *= np.clip(0.28 + 0.74 * s, 0.30, 1.45)[..., None] ** 0.9
    high = smoothstep(150, 300, H)
    img = mix(img, col("#cfc8b8") * np.clip(s, 0.4, 1.3)[..., None], (high * 0.45)[..., None])
    # contour lines every 10 m
    hs = ndimage.gaussian_filter(H, 2.2)
    gy, gx = np.gradient(hs)
    d = np.abs((hs / 10.0 + 0.5) % 1.0 - 0.5) * 10.0 / (np.hypot(gx, gy) + 0.02)
    big = np.abs((hs / 50.0 + 0.5) % 1.0 - 0.5) * 50.0 / (np.hypot(gx, gy) + 0.02)
    line = np.maximum(smoothstep(1.1, 0.4, d) * 0.20, smoothstep(1.5, 0.6, big) * 0.34) * smoothstep(1.3, 0.5, np.hypot(gx, gy))
    img = mix(img, col("#5a4128"), line[..., None])
    # water with a dark pen line and lighter shallows
    wet = np.nan_to_num(water - H, nan=-1.0, neginf=-1.0) > 0.03
    wet = ndimage.gaussian_filter(wet.astype(np.float32), 1.0)
    depth = np.clip(np.nan_to_num(water - H, nan=0.0, neginf=0.0), 0, 8)
    lake = mix(col("#8fb0a8"), col("#4f7f86"), smoothstep(0.1, 3.5, ndimage.gaussian_filter(depth, 2.0))[..., None])
    swamp = ndimage.gaussian_filter((maps["territory"][:N, :N] == [t[0] for t in L.TERRITORIES].index("swamp")).astype(np.float32), 45)
    lake = mix(lake, col("#7c8259"), (swamp * 0.6)[..., None])
    lake *= (1 + 0.10 * fbm(X, Z * 2.5, 30.0, 3, 403))[..., None]
    img = mix(img, lake, smoothstep(0.35, 0.6, wet)[..., None])
    shore = np.exp(-((wet - 0.45) / 0.16) ** 2)
    img = mix(img, col("#2f4a4a"), (shore * 0.75)[..., None])
    pic = Image.fromarray((np.clip(srgb(np.clip(img, 0, 1)), 0, 1) * 255).astype(np.uint8))
    # twice the size for clean pen strokes
    k = 2
    pic = pic.resize((N * k, N * k), Image.BICUBIC).convert("RGB")
    d = ImageDraw.Draw(pic, "RGBA")
    v = pickle.load(open(os.path.join(OUT, "vectors.pkl"), "rb"))
    for road in v["roads"]:
        p = [((x + 1024) * k, (z + 1024) * k) for x, z in np.asarray(road["points"])[:, :2]]
        d.line(p, fill=(72, 46, 26, 90), width=9 * k // 2, joint="curve")
        s_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(p), axis=0).T))])
        q = np.array(p)
        for a in np.arange(0, s_[-1], 15 * k):
            t = np.linspace(a, min(a + 10 * k, s_[-1]), 5)
            d.line([(float(np.interp(u, s_, q[:, 0])), float(np.interp(u, s_, q[:, 1]))) for u in t], fill=(226, 200, 150, 235), width=5 * k // 2)
    # trees as small stamps, one for about a dozen real ones
    info = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/world/plants.json")))
    info = info["plants"] if isinstance(info, dict) and "plants" in info else info
    info = list(info.values()) if isinstance(info, dict) else info
    raw = np.fromfile(os.path.join(OUT, "pack/trees.bin"), np.uint8).reshape(-1, 8)
    xy = raw[:, :4].copy().view("<u2").astype(np.float32) / 32.0
    kind = raw[:, 4]
    species = np.array([e["species"] for e in info])
    role = np.array([e["role"] for e in info])
    rng = np.random.default_rng(5)
    keep = (role[kind] == "tree") & (rng.random(len(kind)) < 0.085)
    keep |= (species[kind] == "redwood") & (rng.random(len(kind)) < 0.28)
    keep |= np.isin(species[kind], ["acacia", "willow"]) & (rng.random(len(kind)) < 0.22)
    xy, sp = xy[keep], species[kind][keep]
    o = np.argsort(xy[:, 1])
    for (x, z), name in zip(xy[o], sp[o]):
        x, z = x * k, z * k
        s_ = k * rng.uniform(4.2, 6.2) * (1.55 if name == "redwood" else 1.0)
        j = rng.uniform(0.86, 1.12)
        dark, lit, ink = [tuple(int(np.clip(q * j, 0, 255)) for q in t) for t in ((66, 82, 44), (112, 128, 66), (40, 46, 26))]
        if name in ("acacia",):
            dark, lit = (120, 112, 52), (160, 148, 74)
        if name in ("cypress", "willow"):
            dark, lit = (84, 92, 52), (126, 132, 76)
        d.ellipse([x - s_ * 0.9, z - s_ * 0.20, x + s_ * 1.5, z + s_ * 0.45], fill=(30, 26, 14, 70))
        if name in ("redwood", "spruce", "araucaria"):
            h = s_ * 2.9
            d.polygon([(x - s_ * 0.85, z), (x, z - h), (x + s_ * 0.85, z)], fill=(*dark, 255))
            d.polygon([(x - s_ * 0.85, z), (x, z - h), (x + s_ * 0.05, z)], fill=(*lit, 255))
            d.line([(x - s_ * 0.85, z), (x, z - h), (x + s_ * 0.85, z), (x - s_ * 0.85, z)], fill=(*ink, 190), width=2)
        elif name == "snag":
            d.line([(x, z), (x, z - s_ * 2)], fill=(*ink, 200), width=3)
        else:
            f = 0.62 if name == "acacia" else 1.0
            top = z - s_ * 1.5
            d.line([(x, z), (x, top)], fill=(*ink, 220), width=3)
            d.ellipse([x - s_ * 1.1, top - s_ * 0.95 * f, x + s_ * 1.1, top + s_ * 0.85 * f], fill=(*dark, 255), outline=(*ink, 190), width=2)
            d.ellipse([x - s_ * 0.95, top - s_ * 0.85 * f, x + s_ * 0.35, top + s_ * 0.25 * f], fill=(*lit, 255))
    a = np.asarray(pic.resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
    # paper: fibres, folds, darker rim
    a *= (1 + 0.05 * fbm(X, Z, 3.0, 2, 404) + 0.06 * fbm(X, Z, 300.0, 3, 405))[..., None]
    for p in (-341, 341):
        for q in (X, Z):
            f = np.exp(-((q - p) / 2.2) ** 2)
            a *= (1 - 0.10 * f + 0.05 * np.exp(-((q - p - 4) / 2.5) ** 2))[..., None]
    rim = np.minimum(np.minimum(X + 1024, 1023 - X), np.minimum(Z + 1024, 1023 - Z)) + 16 * fbm(X, Z, 60.0, 4, 406)
    a = mix(a, np.array([0.23, 0.17, 0.11], np.float32), (smoothstep(46, 0, rim) * 0.55)[..., None])
    a = mix(a, a.mean(-1, keepdims=True) * np.array([1.06, 1.0, 0.86], np.float32), 0.16)
    path = os.path.join(TEX, "terrain/map.webp")
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=86, method=5)
    flat_import(path, mode=2, mips=True, border=False)
    print("map %.1f MB" % (os.path.getsize(path) / 1e6))


if __name__ == "__main__":
    main()
