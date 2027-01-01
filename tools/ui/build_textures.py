#!/usr/bin/env python3
"""Generates the small ornament textures of the interface (assets/ui/textures). All of them are white with alpha.

  topo.png     tileable contour lines, every fifth line is heavier
  grain.png    tileable film grain that breaks up flat glass
  claws.png    three torn claw cuts, used by the dinosaur mode
  edge_wear.png  tileable horizontal strip of worn metal edge
  mist.png     tileable fog: soft banks in alpha
  mote.png     soft dot for dust and fireflies
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "ui", "textures")


def periodic_noise(size: int, falloff: float, low: float, high: float, seed: int) -> np.ndarray:
    """Band-limited gaussian noise that wraps around, normalised to 0..1."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.fftfreq(size)[None, :] * size
    radius = np.hypot(fx, fy)
    amplitude = np.where(radius > 0, 1.0 / np.maximum(radius, 1e-6) ** falloff, 0.0)
    amplitude *= (radius >= low) * np.exp(-((radius / high) ** 4))
    spectrum = np.fft.fft2(rng.standard_normal((size, size))) * amplitude
    field = np.real(np.fft.ifft2(spectrum))
    field -= field.min()
    return field / field.max()


def save_alpha(alpha: np.ndarray, name: str) -> None:
    a = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
    image = np.dstack([np.full_like(a, 255)] * 3 + [a])
    Image.fromarray(image, "RGBA").save(os.path.join(OUT, name), optimize=True)


def topo(size: int = 1024, levels: int = 26) -> np.ndarray:
    scale = 2
    field = periodic_noise(size * scale, 1.75, 1.0, 9.0, 11) * levels
    gy = (np.roll(field, -1, 0) - np.roll(field, 1, 0)) / 2.0
    gx = (np.roll(field, -1, 1) - np.roll(field, 1, 1)) / 2.0
    slope = np.hypot(gx, gy) + 1e-5
    nearest = np.round(field)
    distance = np.abs(field - nearest) / slope
    heavy = (nearest.astype(int) % 5) == 0
    width = np.where(heavy, 2.3, 1.15) * scale / 2.0
    line = np.clip(width + 0.7 - distance, 0.0, 1.4) / 1.4
    # Contours crowd together on steep ground and vanish on plateaus; keep both calm.
    line *= np.clip(slope * 90.0, 0.25, 1.0)
    line *= np.where(heavy, 1.0, 0.62)
    return ndimage.zoom(line, 1.0 / scale, order=1)


def grain(size: int = 256) -> np.ndarray:
    fine = periodic_noise(size, 0.0, 8.0, 120.0, 3)
    soft = periodic_noise(size, 0.6, 3.0, 60.0, 4)
    mix = fine * 0.7 + soft * 0.3
    mix = (mix - mix.mean()) / mix.std()
    return np.clip(0.5 + mix * 0.18, 0.0, 1.0)


def claws(size: int = 512) -> np.ndarray:
    """Three long cuts with ragged borders and torn fibres."""
    scale = 2
    s = size * scale
    y, x = np.mgrid[0:s, 0:s] / s
    rag = periodic_noise(s, 1.1, 4.0, 90.0, 21) - 0.5
    fine = periodic_noise(s, 0.7, 30.0, 300.0, 22) - 0.5
    out = np.zeros((s, s))
    cuts = [((0.30, 0.03), (0.07, 0.90), 0.030, 0.055), ((0.56, 0.01), (0.33, 0.99), 0.040, 0.060), ((0.83, 0.05), (0.62, 0.92), 0.029, 0.050)]
    for (x0, y0), (x1, y1), width, bend in cuts:
        dx, dy = x1 - x0, y1 - y0
        length = np.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        t = ((x - x0) * ux + (y - y0) * uy) / length
        across = (x - x0) * (-uy) + (y - y0) * ux
        tc = np.clip(t, 0.0, 1.0)
        across = across - bend * np.sin(tc * np.pi) + rag * 0.018
        half = width * (np.sin(np.clip(tc, 0, 1) ** 0.62 * np.pi) ** 0.75) * (1.0 + fine * 0.9)
        inside = np.clip((half - np.abs(across)) * s / 2.2, 0.0, 1.0) * ((t > 0) & (t < 1))
        out = np.maximum(out, inside)
    return ndimage.zoom(out, 1.0 / scale, order=1)


def edge_wear(width: int = 512, height: int = 16) -> np.ndarray:
    a = periodic_noise(width, 0.9, 2.0, 120.0, 31)[:height]
    b = periodic_noise(width, 0.2, 20.0, 250.0, 32)[:height]
    ramp = np.linspace(1.0, 0.0, height)[:, None] ** 1.6
    value = a * 0.7 + b * 0.5
    value = (value - value.mean()) / value.std()
    return np.clip(ramp * (0.55 + value * 0.35), 0.0, 1.0)


def mist(size: int = 512) -> np.ndarray:
    banks = periodic_noise(size, 1.9, 1.0, 40.0, 21)
    wisps = periodic_noise(size, 1.3, 3.0, 90.0, 22)
    mix = banks * 0.72 + wisps * 0.28
    low, high = np.percentile(mix, (4, 97))
    return np.clip((mix - low) / (high - low), 0, 1) ** 1.25


def mote(size: int = 64) -> np.ndarray:
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - (size - 1) / 2, yy - (size - 1) / 2) / (size / 2)
    return np.clip(np.exp(-(r**2) * 5.0) - 0.008, 0, 1) * 0.85 + np.clip(1 - r * 4.5, 0, 1) * 0.15


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    save_alpha(mist(), "mist.png")
    save_alpha(mote(), "mote.png")
    save_alpha(topo(), "topo.png")
    save_alpha(grain(), "grain.png")
    save_alpha(claws(), "claws.png")
    save_alpha(edge_wear(), "edge_wear.png")
    for name in sorted(os.listdir(OUT)):
        print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, "KB")


if __name__ == "__main__":
    main()
