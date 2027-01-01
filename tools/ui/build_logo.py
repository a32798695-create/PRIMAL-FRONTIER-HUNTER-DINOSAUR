#!/usr/bin/env python3
"""Carves the title "PRIMAL FRONTIER - HUNTER & DINOSAUR" out of weathered stone and writes assets/ui/logo.png.

The letters are a height field (distance to the outline -> bevel, noise -> chips and grain, three claw strokes cut right
through them) that is lit with one warm key light, a cold rim, cast shadows and ambient occlusion. Everything is numpy, so
the title can be changed and rebuilt in a few seconds.

Needs: pip install fonttools brotli; npm on PATH (the face is Big Shoulders Display, OFL, only its rendering is shipped).
Usage: tools/ui/build_logo.py [preview.png]
"""
import math
import os
import sys
import tempfile

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_fonts import ROOT, fetch  # noqa: E402

W, H = 2880, 1400
SCALE = 2  # final picture is W / SCALE wide
WIDE = 2560  # width of the two main lines
SUB = 1560  # width of the third line
RNG = np.random.default_rng(7)


def face(folder: str) -> str:
    source = fetch("big-shoulders-display", folder)
    font = TTFont(os.path.join(source, "package", "files", "big-shoulders-display-latin-900-normal.woff2"))
    font.flavor = None
    path = os.path.join(folder, "logo.ttf")
    font.save(path)
    return path


def noise(size: float, octaves: int = 4, seed: int = 0) -> np.ndarray:
    """Smooth noise in -1..1 with features of `size` pixels."""
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W))
    amplitude, total = 1.0, 0.0
    for _ in range(octaves):
        gh, gw = int(H / size) + 3, int(W / size) + 3
        grid = rng.uniform(-1, 1, (gh, gw))
        out += amplitude * ndi.zoom(grid, (H / (gh - 3), W / (gw - 3)), order=3)[:H, :W]
        total += amplitude
        amplitude *= 0.5
        size = max(size * 0.5, 2.0)
    return out / total


def line_mask(text: str, font_path: str, size: int, top: int, width: int, height: int, spacing: float = 0.0) -> np.ndarray:
    """One line of text stretched to an exact box."""
    font = ImageFont.truetype(font_path, size)
    boxes, x = [], 0.0
    for ch in text:
        boxes.append(x)
        x += font.getlength(ch) + spacing
    image = Image.new("L", (int(x) + 400, size * 2), 0)
    draw = ImageDraw.Draw(image)
    for ch, at in zip(text, boxes):
        draw.text((200 + at, size * 0.3), ch, font=font, fill=255)
    image = image.crop(image.getbbox())
    image = image.resize((width, height), Image.LANCZOS)
    out = np.zeros((H, W))
    a = np.asarray(image, dtype=float) / 255.0
    left = (W - width) // 2
    out[top : top + a.shape[0], left : left + width] = a
    return out


def warp(mask: np.ndarray, amount: float, size: float, seed: int) -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    return ndi.map_coordinates(mask, [yy + noise(size, 4, seed) * amount, xx + noise(size, 4, seed + 1) * amount], order=1, mode="constant")


def claw_strokes() -> np.ndarray:
    """Width field of three curved strokes: > 0 inside the cut."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    best = np.full((H, W), -1e9)
    strokes = [((2085, 10), (1445, 1010), 46, 66), ((2330, 0), (1660, 1210), 64, 84), ((2590, 70), (2010, 1130), 46, 62)]
    for (x0, y0), (x1, y1), width, bow in strokes:
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        t = ((xx - x0) * ux + (yy - y0) * uy) / length
        side = -(xx - x0) * uy + (yy - y0) * ux
        side = side - bow * np.sin(np.clip(t, 0, 1) * math.pi)
        profile = np.clip(np.sin(np.clip(t, 0, 1) ** 0.62 * math.pi), 0, 1) ** 0.70
        inside = np.where((t > 0) & (t < 1), width * 0.5 * profile - np.abs(side), -1e9)
        best = np.maximum(best, inside)
    return best + noise(30, 4, 40) * 8.0


def cast_shadow(height: np.ndarray, direction: tuple, steps: int, slope: float, softness: float) -> np.ndarray:
    """March through the height field towards the light; returns 1 = lit."""
    lit = np.ones_like(height)
    dx, dy = direction
    for i in range(1, steps):
        d = i * 2.0
        other = ndi.shift(height, (dy * d, dx * d), order=1, mode="nearest", prefilter=False)
        over = other - (height + slope * d)
        lit = np.minimum(lit, 1.0 - np.clip(over / (softness * (0.4 + i * 0.12)), 0, 1))
    return lit


def unit(v: tuple) -> np.ndarray:
    a = np.array(v, dtype=float)
    return a / np.linalg.norm(a)


def shade(height: np.ndarray, albedo: np.ndarray, rough: np.ndarray, metal: np.ndarray) -> np.ndarray:
    gy, gx = np.gradient(height)
    n = np.dstack([-gx, -gy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    occlusion = np.ones_like(height)
    for s, k in ((4, 0.045), (12, 0.030), (34, 0.016), (80, 0.008)):
        occlusion *= 1.0 - np.clip((ndi.gaussian_filter(height, s) - height) * k, 0, 0.75)
    key = unit((-0.46, -0.72, 0.52))
    rim = unit((0.72, 0.50, 0.30))
    shadow = cast_shadow(height, (-0.46 / 0.854 * -1, -0.72 / 0.854 * -1), 40, 0.52 / 0.854, 9.0)
    view = np.array([0.0, 0.0, 1.0])
    f0 = 0.045 * (1 - metal[..., None]) + albedo * metal[..., None]
    diffuse_color = albedo * (1 - metal[..., None])
    sky = np.clip(0.5 - 0.5 * n[..., 1], 0, 1)[..., None]
    light = (np.array([0.30, 0.37, 0.38]) * sky + np.array([0.13, 0.10, 0.07]) * (1 - sky)) * occlusion[..., None]
    out = diffuse_color * light
    for direction, color, lit in ((key, np.array([2.9, 2.45, 1.85]), shadow), (rim, np.array([0.42, 0.72, 0.80]), occlusion)):
        ndl = np.clip(n @ direction, 0, 1) * lit
        half = unit(tuple(direction + view))
        ndh = np.clip(n @ half, 0, 1)
        a2 = np.clip(rough, 0.05, 1) ** 4
        d = a2 / (math.pi * (ndh**2 * (a2 - 1) + 1) ** 2)
        fresnel = f0 + (1 - f0) * (1 - float(half @ direction)) ** 5
        k = (rough + 1) ** 2 / 8
        g = 1.0 / (4 * (np.clip(n[..., 2], 0.05, 1) * (1 - k) + k) * (ndl * (1 - k) + k))
        out += (diffuse_color / math.pi + (d * g)[..., None] * fresnel) * ndl[..., None] * color
    # Soft box reflections give the metal its long highlights.
    reflect_y = 2 * n[..., 2] * n[..., 1]
    reflect_x = 2 * n[..., 2] * n[..., 0]
    box = np.exp(-(((reflect_y + 0.62) / 0.30) ** 2)) + 0.45 * np.exp(-(((reflect_y - 0.75) / 0.25) ** 2)) + 0.25 * np.exp(-(((reflect_x - 0.5) / 0.3) ** 2))
    out += f0 * (box * occlusion)[..., None] * np.array([1.25, 1.05, 0.82]) * (1.15 - rough)[..., None]
    return out


def tonemap(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0, None)
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    return np.clip(y, 0, 1) ** (1 / 2.2)


def build() -> Image.Image:
    with tempfile.TemporaryDirectory() as folder:
        path = face(folder)
        primal = line_mask("PRIMAL", path, 900, 96, WIDE, 590, 10)
        frontier = line_mask("FRONTIER", path, 800, 96 + 590 + 42, WIDE, 420, 8)
        sub = line_mask("HUNTER & DINOSAUR", path, 260, 96 + 590 + 42 + 420 + 62, SUB, 108, 44)
    sub_rows = np.where(sub.max(1) > 0.5)[0]
    letters = np.maximum(primal, frontier)
    letters = warp(letters, 2.4, 60, 11)
    signed = ndi.distance_transform_edt(letters > 0.5) - ndi.distance_transform_edt(letters <= 0.5)
    signed += noise(15, 3, 60) * 1.7
    # Chips: bites out of the outline where a low frequency noise peaks.
    chips = np.clip(noise(70, 4, 77) - 0.34, 0, 1) * 95.0
    signed -= chips * np.exp(-np.clip(signed, 0, None) / 13.0)
    cuts = claw_strokes()
    signed = np.minimum(signed, -cuts)
    alpha = np.clip(signed * 0.5 + 0.5, 0, 1)

    bevel = 19.0
    t = np.clip(signed / bevel, 0, 1)
    height = 34.0 * (1 - (1 - t) ** 1.35)
    facets = noise(170, 3, 5) * 6.0 + noise(52, 3, 6) * 2.6
    grain = noise(8, 2, 8) * 0.55 + noise(3, 1, 9) * 0.28
    worn = np.clip(noise(190, 3, 22) + 0.10, 0, 1)
    pits = np.clip(noise(14, 2, 21) - 0.40, 0, 1) * 22.0 * worn
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    across = (xx * 0.874 + yy * 0.486) / 5.0
    scratch_noise = np.interp(across.ravel(), np.arange(0, 900), np.random.default_rng(3).standard_normal(900)).reshape(H, W)
    scratches = np.clip(scratch_noise - 1.55, 0, 1) * np.clip(noise(150, 2, 27) + 0.05, 0, 1) * 6.0
    pits += scratches
    cracks = np.abs(noise(210, 5, 31))
    cracks = np.clip(1 - cracks / 0.014, 0, 1) * 5.0 * (noise(260, 2, 33) > -0.05)
    height = height + (facets + grain - pits - ndi.gaussian_filter(cracks, 0.9)) * np.clip(signed / 9, 0, 1)
    # The lips of the claw strokes are torn up a little.
    lip = np.exp(-(((-cuts) - 7.0) / 8.0) ** 2) * 5.0
    height += lip * alpha

    bar = np.zeros((H, W))
    mid = int((sub_rows[0] + sub_rows[-1]) * 0.5)
    left, right = (W - WIDE) // 2, (W + WIDE) // 2
    for a, b in ((left, W // 2 - SUB // 2 - 56), (W // 2 + SUB // 2 + 56, right)):
        bar[mid - 4 : mid + 5, a:b] = 1.0
    small = np.maximum(sub, bar)
    small_signed = ndi.distance_transform_edt(small > 0.5) - ndi.distance_transform_edt(small <= 0.5)
    small_alpha = np.clip(small, 0, 1)
    small_height = 7.0 * np.clip(small_signed / 6.0, 0, 1) + noise(5, 2, 50) * 0.35

    # Sun-bleached at the top, ember coloured at the foot, burnt along every edge.
    down = np.clip((yy / H - 0.06) / 0.76, 0, 1)
    down = (down**1.25)[..., None]
    base = np.array([0.86, 0.775, 0.615]) * (1 - down) + np.array([0.70, 0.375, 0.120]) * down
    stain = np.clip(noise(240, 4, 90) * 0.7 + 0.45, 0, 1)[..., None]
    albedo = base * (1 - 0.34 * stain)
    burnt = np.exp(-(np.clip(signed, 0, None) + noise(40, 3, 92) * 9.0) / 15.0)[..., None]
    albedo = albedo * (1 - 0.80 * np.clip(burnt, 0, 1)) + np.array([0.085, 0.045, 0.018]) * 0.80 * np.clip(burnt, 0, 1)
    low = np.clip((ndi.gaussian_filter(height, 7) - height) * 0.20, 0, 1)[..., None]
    albedo = albedo * (1 - 0.80 * low) + np.array([0.050, 0.030, 0.015]) * 0.80 * low
    rough = np.clip(0.50 + noise(60, 3, 91) * 0.18 - 0.14 * (1 - t), 0.26, 1)
    stone = shade(height, albedo, rough, np.zeros((H, W)))
    brass = shade(small_height, np.ones((H, W, 3)) * np.array([0.80, 0.50, 0.17]), np.full((H, W), 0.36) + noise(30, 3, 95) * 0.08, np.ones((H, W)))
    brass += np.array([0.30, 0.165, 0.045]) * 0.55

    rgb = tonemap(stone * 1.06) * (alpha * (1 - small_alpha))[..., None] + tonemap(brass) * small_alpha[..., None]
    solid = np.clip(alpha + small_alpha, 0, 1)
    # Dark halo and drop shadow keep the title readable over a bright sky.
    halo = np.clip(ndi.gaussian_filter(solid, 34) * 1.05, 0, 1) * 0.50
    drop = np.clip(ndi.gaussian_filter(ndi.shift(solid, (15, 9), order=1), 9), 0, 1) * 0.72
    dark = 1 - (1 - halo) * (1 - drop)
    out_alpha = solid + dark * (1 - solid)
    shadow_rgb = np.array([0.012, 0.018, 0.015])
    color = (rgb + shadow_rgb * (dark * (1 - solid))[..., None]) / np.maximum(out_alpha, 1e-4)[..., None]
    rgba = np.dstack([np.clip(color, 0, 1), np.clip(out_alpha, 0, 1)])
    image = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")
    return image.resize((W // SCALE, H // SCALE), Image.LANCZOS)


def main() -> None:
    image = build()
    out = os.path.join(ROOT, "assets", "ui", "logo.png")
    image.save(out, optimize=True)
    print(out, image.size, os.path.getsize(out) // 1024, "KB")
    if len(sys.argv) > 1:
        sheet = Image.new("RGBA", (image.width, image.height * 2), (34, 44, 38, 255))
        sheet.paste((196, 176, 132, 255), (0, image.height, image.width, image.height * 2))
        sheet.alpha_composite(image, (0, 0))
        sheet.alpha_composite(image, (0, image.height))
        sheet.convert("RGB").save(sys.argv[1])


if __name__ == "__main__":
    main()
