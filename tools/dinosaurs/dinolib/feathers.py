"""Plumage that stands off the body: bent cards with an alpha map (second surface of the model) and the painted feather sheet."""
import os

import numpy as np
from PIL import Image

from .curves import normalize, smoothstep
from .noise import fbm

CELLS = 8          # feathers side by side on the sheet
W, H = 1024, 512


class Cards:
    def __init__(self, sc, rig):
        self.sc, self.rig, self.list = sc, rig, []

    def add(self, root, direction, normal, length, width, cell, bone, droop=.0, twist=0.0, middle=False, rows=4, tip_bone=None):
        """root, direction, normal in author space (right side). droop bends the tip against the normal (share of the length).
        cell: column of the feather sheet. tip_bone takes over towards the tip."""
        root, d, n = np.asarray(root, float), normalize(np.asarray(direction, float)), np.asarray(normal, float)
        n = normalize(n - d * (n @ d))
        side = np.cross(d, n)
        if twist:
            a = np.radians(twist)
            side, n = side * np.cos(a) + n * np.sin(a), n * np.cos(a) - side * np.sin(a)
        t = np.linspace(0, 1, rows)
        mid = root + np.outer(t * length, d) - np.outer(droop * length * t ** 2, n)
        v = np.stack([mid - side * width * .5, mid + side * width * .5], 1).reshape(-1, 3)
        # Rounded normals make a flat card look like a vaulted vane.
        nn = np.stack([normalize(n - side * .45), normalize(n + side * .45)], 0)
        nrm = np.tile(nn, (rows, 1))
        u0, u1 = (cell + .03) / CELLS, (cell + .97) / CELLS
        uv = np.stack([np.tile([u0, u1], rows), np.repeat(1 - t * .985 - .005, 2)], 1)
        f = []
        for i in range(rows - 1):
            a = 2 * i
            f += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
        w = np.zeros((len(v), len(self.rig.names)))
        w[:, self.rig.index[bone]] = 1.0
        if tip_bone:
            k = np.repeat(t, 2) * .8
            w[:, self.rig.index[bone]], w[:, self.rig.index[tip_bone]] = 1 - k, k
        self.list.append((v, nrm, np.tile(d, (len(v), 1)), uv, w, np.array(f), middle))

    def mesh(self):
        from . import rig as rig_mod
        out = {k: [] for k in ("v", "n", "t", "w", "uv", "weights", "f", "kind")}
        start, flip = 0, np.array([1.0, 1.0, -1.0])
        for left in (False, True):
            for v, n, t, uv, w, f, middle in self.list:
                if left and middle:
                    continue
                if left:
                    v, n, t, w, f = v * flip, n * flip, t * flip, rig_mod.mirror_weights(self.rig, w), f[:, ::-1]
                for k, x in zip(("v", "n", "t", "w", "uv", "weights", "f", "kind"), (v, n, t, np.full(len(v), -1.0 if left else 1.0), uv, w, f + start, np.full(len(v), 2))):
                    out[k].append(x)
                start += len(v)
        return {k: np.concatenate(x) for k, x in out.items()}


def sheet(path, feathers):
    """feathers: up to 8 dicts {base, tip, bar (colour), bars (count), bar_amount, edge (colour), taper, loose, splits}. uv v = 1 at the root."""
    rgb = np.zeros((H, W, 3), np.float32)
    al = np.zeros((H, W), np.float32)
    w = W // CELLS
    yy, xx = np.mgrid[0:H, 0:w].astype(np.float32)
    t = (yy + .5) / H                       # 0 root (top of the image) .. 1 tip
    x = (xx + .5) / w * 2 - 1
    for i, fd in enumerate(feathers):
        rng = np.random.default_rng(40 + i)
        taper, loose = fd.get("taper", .72), fd.get("loose", .25)
        centre = .10 * np.sin(t * 2.3) * fd.get("bend", 1.0)
        q = x - centre
        side = np.sign(q)
        half = np.sqrt(np.clip(t / .10, 0, 1)) * (1 - smoothstep(taper, 1.0, t) ** 1.5) * fd.get("width", .78) + .02
        lead = fd.get("lead", .8)
        half = half * np.where(side > 0, 1.0, lead)
        # Barbs run outwards and towards the tip; their number along the shaft is constant.
        barb = (t * 1.0 - np.abs(q) * .20) * fd.get("barbs", 62)
        k = np.floor(barb).astype(int)
        r1 = rng.random(400)[np.clip(k + 40, 0, 399)]
        # Tufts: groups of barbs that hold together and leave gaps between them.
        g = np.floor((barb + 3) / 5.0).astype(int)
        r2 = rng.random(200)[np.clip(g + 20, 0, 199)]
        edge = half * (1 - loose * (.30 * r1 + .55 * r2 * smoothstep(.15, 1, t)))
        a = smoothstep(.03, -.03, np.abs(q) - edge)
        gap = np.abs((barb + 3) / 5.0 - np.round((barb + 3) / 5.0))
        cut = (rng.random(200)[np.clip(np.round((barb + 3) / 5.0).astype(int) + 20, 0, 199)] < fd.get("splits", .35)) & (np.abs(q) > half * .42)
        a = a * np.where(cut, smoothstep(.02, .06, gap), 1.0)
        shaft = np.exp(-(q / .030) ** 2) * (1 - t * .6)
        a = np.maximum(a, (np.abs(q) < .035 * (1.1 - t)) * 1.0)
        col = np.array(fd["base"])[None, None] * (1 - t[..., None]) + np.array(fd["tip"])[None, None] * t[..., None]
        if fd.get("bars", 0):
            b = smoothstep(.15, .55, np.sin((t - np.abs(q) * .09 + .02 * fbm(np.stack([xx / w * 3, yy / H * 9, xx * 0 + i], -1).reshape(-1, 3), 3).reshape(H, w)) * np.pi * 2 * fd["bars"]))
            b = b * smoothstep(.08, .22, t)
            col = col + (np.array(fd["bar"])[None, None] - col) * (b * fd.get("bar_amount", .8))[..., None]
        col = col * (1 + .16 * np.sin(barb * 2 * np.pi)[..., None] * smoothstep(.0, .2, np.abs(q))[..., None]) * (.86 + .28 * r1[..., None])
        col = col * (1 - .35 * smoothstep(.55, 1.0, np.abs(q) / np.maximum(half, .02)))[..., None] * (.75 + .25 * smoothstep(0, .25, t))[..., None]
        col = col + (np.array(fd.get("shaft", (.62, .52, .38)))[None, None] - col) * (shaft * .65)[..., None]
        rgb[:, i * w:(i + 1) * w] = np.clip(col, 0, 1)
        al[:, i * w:(i + 1) * w] = a
        # Colour under the transparent part, so that mip levels do not darken the rim.
        row = (col * a[..., None]).sum(1) / np.maximum(a.sum(1), 1e-3)[:, None]
        rgb[:, i * w:(i + 1) * w] = np.where(a[..., None] > .02, rgb[:, i * w:(i + 1) * w], row[:, None])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = np.concatenate([np.clip(rgb, 0, 1) * 255, al[..., None] * 255], -1).round().astype(np.uint8)
    Image.fromarray(img[::-1], "RGBA").save(path, lossless=True, quality=90, method=6, exact=True)


MATERIAL = """[gd_resource type="ShaderMaterial" load_steps=3 format=3]

[ext_resource type="Shader" path="res://assets/shaders/dinosaurs/dino_feather.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/dinosaurs/{id}/{id}_feathers.webp" id="2"]

[resource]
shader = ExtResource("1")
shader_parameter/sheet = ExtResource("2")
"""
