#!/usr/bin/env python3
"""Paints the layered forest used by the loading screen, the unlocking sequence and the stand-in menu background.

Every layer is a silhouette (one channel) that wraps around horizontally; a shader stacks the layers with mist between
them. Layer 0 is the most distant one. Output: assets/ui/art/forest_<n>.png
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "ui", "art")
W, H = 2048, 1024
SS = 2


class Layer:
    """Canvas that repeats every drawing operation at both borders so that the picture tiles."""

    def __init__(self, seed: int):
        self.rng = np.random.default_rng(seed)
        self.image = Image.new("L", (W * SS, H * SS), 0)
        self.draw = ImageDraw.Draw(self.image)

    def polygon(self, points: np.ndarray, value: int = 255) -> None:
        pts = np.asarray(points, dtype=float) * SS
        low, high = pts[:, 0].min(), pts[:, 0].max()
        for shift in (0, W * SS, -W * SS):
            if high + shift >= 0 and low + shift <= W * SS:
                self.draw.polygon([(x + shift, y) for x, y in pts], fill=value)

    def stroke(self, points: np.ndarray, widths: np.ndarray, value: int = 255) -> None:
        """Tapered stroke along a polyline."""
        p = np.asarray(points, dtype=float)
        d = np.gradient(p, axis=0)
        n = np.stack([-d[:, 1], d[:, 0]], axis=1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        w = np.asarray(widths, dtype=float)[:, None] * 0.5
        self.polygon(np.concatenate([p + n * w, (p - n * w)[::-1]]), value)

    def wobble(self, count: int, size: float, smooth: int = 3) -> np.ndarray:
        v = self.rng.standard_normal(count + smooth * 2)
        k = np.ones(smooth) / smooth
        return np.convolve(v, k, mode="same")[smooth:-smooth] * size


def trunk(layer: Layer, x: float, base: float, top: float, width: float, lean: float) -> np.ndarray:
    """Old conifer trunk with root flare, returns its centre line."""
    r = layer.rng
    n = 46
    t = np.linspace(0, 1, n)
    y = base + (top - base) * t
    cx = x + lean * t * (base - top) + np.cumsum(layer.wobble(n, width * 0.022, 5))
    w = width * (1.0 - 0.52 * t) * (1.0 + 1.25 * np.exp(-t * 17.0) + 0.16 * np.exp(-t * 5.0))
    left = cx - w * 0.5 + layer.wobble(n, width * 0.03, 2)
    right = cx + w * 0.5 + layer.wobble(n, width * 0.03, 2)
    layer.polygon(np.concatenate([np.stack([left, y], 1), np.stack([right, y], 1)[::-1]]))
    for side in (-1, 1):
        for _ in range(3):
            length = width * r.uniform(0.7, 1.6)
            px = np.linspace(0, 1, 7)
            root = np.stack([x + side * (width * 0.45 + px * length), base - (1 - px) ** 2.2 * width * r.uniform(0.3, 0.7) + r.uniform(0, 3)], 1)
            layer.stroke(root, width * 0.30 * (1 - px) + 1.5)
    return np.stack([cx, y, w], 1)


def bough(layer: Layer, x: float, y: float, length: float, side: int, thick: float, droop: float, needle: float) -> None:
    """Drooping conifer branch hung with needle sprays."""
    r = layer.rng
    n = 14
    t = np.linspace(0, 1, n)
    px = x + side * length * t
    py = y + droop * length * (t ** 1.7) - length * 0.07 * np.sin(t * math.pi) + layer.wobble(n, length * 0.012, 3)
    layer.stroke(np.stack([px, py], 1), thick * (1 - t * 0.85) + 0.8)
    count = int(length / max(needle * 0.16, 1.0))
    for _ in range(count):
        u = r.uniform(0.08, 1.0) ** 0.8
        bx = np.interp(u, t, px)
        by = np.interp(u, t, py)
        size = needle * r.uniform(0.5, 1.15) * (1.15 - u * 0.55)
        angle = math.pi * 0.5 + side * r.uniform(-0.15, 0.95) + r.normal(0, 0.18)
        tip = (bx + math.cos(angle) * size * 0.75, by + math.sin(angle) * size)
        nx, ny = -math.sin(angle) * size * 0.17, math.cos(angle) * size * 0.17
        mid = (bx + (tip[0] - bx) * 0.45, by + (tip[1] - by) * 0.45)
        layer.polygon(np.array([(bx, by), (mid[0] + nx, mid[1] + ny), tip, (mid[0] - nx, mid[1] - ny)]))


def conifer(layer: Layer, x: float, base: float, top: float, width: float, crown_from: float, reach: float, needle: float) -> None:
    r = layer.rng
    line = trunk(layer, x, base, top, width, r.normal(0, 0.012))
    levels = int((base - top) * crown_from / max(needle * 0.42, 2.0))
    for i in range(levels):
        t = 1.0 - crown_from * (i + r.uniform(0, 0.8)) / levels
        k = min(int(t * (len(line) - 1)), len(line) - 1)
        cx, cy, w = line[k]
        spread = reach * (0.16 + 0.84 * (1.0 - (t - (1 - crown_from)) / crown_from) ** 0.8) * r.uniform(0.55, 1.1)
        side = 1 if i % 2 == 0 else -1
        bough(layer, cx + side * w * 0.3, cy, spread, side, max(width * 0.10, 1.6), r.uniform(0.18, 0.5), needle)


def snag(layer: Layer, x: float, base: float, top: float, width: float) -> None:
    """Giant bare trunk whose crown is above the picture, with broken stubs and hanging moss."""
    r = layer.rng
    line = trunk(layer, x, base, top, width, r.normal(0, 0.02))
    for _ in range(r.integers(4, 9)):
        k = r.integers(8, len(line) - 4)
        cx, cy, w = line[k]
        side = r.choice([-1, 1])
        length = width * r.uniform(0.5, 2.2)
        t = np.linspace(0, 1, 9)
        px = cx + side * (w * 0.4 + length * t)
        py = cy - length * 0.35 * t ** 1.4 * r.uniform(0.2, 1.5) + layer.wobble(9, length * 0.03, 2)
        layer.stroke(np.stack([px, py], 1), width * 0.13 * (1 - t * 0.8) + 1)
        for _ in range(int(length / 7)):
            u = r.uniform(0.1, 0.95)
            mx, my = np.interp(u, t, px), np.interp(u, t, py)
            drop = r.uniform(6, 34) * width / 60
            layer.polygon(np.array([(mx - 1.6, my), (mx + 1.6, my), (mx + r.normal(0, 1.5), my + drop)]))


def fern(layer: Layer, x: float, base: float, size: float) -> None:
    r = layer.rng
    fronds = int(r.integers(7, 12))
    for i in range(fronds):
        a = math.radians(-90 + (i / (fronds - 1) - 0.5) * 150 + r.normal(0, 7))
        length = size * r.uniform(0.75, 1.1)
        n = 20
        t = np.linspace(0, 1, n)
        bend = math.copysign(1, math.cos(a)) * 0.75 * (0.35 + abs(math.cos(a)))
        ang = a + bend * t ** 1.5
        step = length / n
        px = x + np.cumsum(np.cos(ang)) * step
        py = base + np.cumsum(np.sin(ang)) * step
        layer.stroke(np.stack([px, py], 1), 3.2 * size / 120 * (1 - t) + 0.9)
        for k in range(2, n):
            leaf = size * 0.24 * math.sin(min(t[k] * 1.12, 1.0) * math.pi) ** 0.8 + 1.5
            for side in (-1, 1):
                la = ang[k] + side * 1.12
                tip = (px[k] + math.cos(la) * leaf, py[k] + math.sin(la) * leaf + leaf * 0.12)
                wx, wy = math.cos(ang[k]) * step * 0.55, math.sin(ang[k]) * step * 0.55
                layer.polygon(np.array([(px[k] - wx, py[k] - wy), tip, (px[k] + wx, py[k] + wy)]))


def ground(layer: Layer, level: float, bumps: float, blades: int, blade_size: float) -> None:
    r = layer.rng
    x = np.arange(0, W + 1, 8.0)
    y = np.full_like(x, level)
    for k in range(1, 9):
        y += bumps / k * np.sin(x / W * 2 * math.pi * k + r.uniform(0, 6.28))
    layer.polygon(np.concatenate([np.stack([x, y], 1), [[W, H + 10], [0, H + 10]]]))
    for _ in range(blades):
        bx = r.uniform(0, W)
        by = np.interp(bx, x, y) + 3
        h = blade_size * r.uniform(0.3, 1.0)
        lean = r.normal(0, 0.35)
        layer.polygon(np.array([(bx - 1.6, by), (bx + 1.6, by), (bx + lean * h, by - h)]))


def paint(index: int) -> Image.Image:
    layer = Layer(100 + index)
    r = layer.rng
    if index == 0:
        ground(layer, 690, 26, 0, 0)
        for x in np.sort(r.uniform(0, W, 46)):
            conifer(layer, x, 730, r.uniform(330, 560), r.uniform(5, 9), 0.86, r.uniform(20, 40), 11)
    elif index == 1:
        ground(layer, 730, 22, 300, 8)
        for x in np.arange(0, W, W / 17) + r.uniform(-45, 45, 17):
            conifer(layer, x, 765, r.uniform(150, 420), r.uniform(12, 19), 0.72, r.uniform(44, 78), 19)
    elif index == 2:
        ground(layer, 780, 20, 700, 13)
        for x in np.arange(0, W, W / 9) + r.uniform(-70, 70, 9):
            conifer(layer, x, 812, r.uniform(-120, 150), r.uniform(26, 42), 0.62, r.uniform(80, 150), 32)
        for x in r.uniform(0, W, 16):
            fern(layer, x, 800, r.uniform(30, 50))
    elif index == 3:
        ground(layer, 846, 18, 1100, 20)
        for x in np.arange(0, W, W / 5) + r.uniform(-120, 120, 5):
            snag(layer, x, 872, -60, r.uniform(70, 112))
        for x in r.uniform(0, W, 20):
            fern(layer, x, 866, r.uniform(54, 92))
    else:
        ground(layer, 948, 16, 1500, 34)
        for x in (110, 1500):
            snag(layer, x, 985, -80, r.uniform(190, 240))
        for x in np.concatenate([r.uniform(0, W, 17), [300, 1290, 1760]]):
            fern(layer, x, r.uniform(960, 1000), r.uniform(120, 215))
    image = layer.image.resize((W, H), Image.LANCZOS)
    return image.filter(ImageFilter.GaussianBlur(1.1 if index == 4 else 0.35))


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for index in range(5):
        path = os.path.join(OUT, f"forest_{index}.png")
        paint(index).save(path, optimize=True)
        print(path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
