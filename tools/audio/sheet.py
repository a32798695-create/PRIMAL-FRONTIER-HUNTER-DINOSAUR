#!/usr/bin/env python3
"""Spectrograms with waveforms of rendered sounds on one sheet, to judge them without ears.
  python3 tools/audio/sheet.py out.png pattern ...      (patterns match file names in assets/audio)"""
import fnmatch
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
from scipy import signal

ROOT = Path(__file__).resolve().parents[2] / "assets" / "audio"
W, H, WAVE = 300, 150, 34


def cell(path):
    x, sr = sf.read(path, always_2d=True)
    m = x.mean(axis=1)
    seconds = len(m) / sr
    f, t, s = signal.spectrogram(m, sr, nperseg=2048, noverlap=max(2048 - max(len(m) // W, 64), 0), mode="psd")
    rows = np.geomspace(40, 16000, H)[::-1]
    db = 10 * np.log10(s + 1e-12)
    img = np.array([db[np.argmin(np.abs(f - r))] for r in rows])
    img = np.clip((img - (img.max() - 75)) / 75, 0, 1)
    img = np.array(Image.fromarray((img * 255).astype(np.uint8)).resize((W, H)))
    heat = np.stack([np.clip(img * 2.0, 0, 255), np.clip(img * 1.2 - 40, 0, 255), np.clip(90 - np.abs(img.astype(int) - 70), 0, 255) + np.clip(img.astype(int) * 2 - 400, 0, 255)], -1)
    out = Image.new("RGB", (W, H + WAVE + 12), (12, 14, 13))
    out.paste(Image.fromarray(np.clip(heat, 0, 255).astype(np.uint8)), (0, 12))
    d = ImageDraw.Draw(out)
    edges = np.linspace(0, len(m), W + 1).astype(int)
    for i in range(W):
        part = m[edges[i]:max(edges[i + 1], edges[i] + 1)]
        d.line([(i, H + 12 + WAVE / 2 * (1 - part.max())), (i, H + 12 + WAVE / 2 * (1 - part.min()))], fill=(224, 162, 74))
    for hz in (100, 1000, 10000):
        y = 12 + int(H * (1 - np.log(hz / 40) / np.log(400)))
        d.line([(0, y), (6, y)], fill=(255, 255, 255))
    d.text((2, 0), f"{path.stem}  {seconds:.2f}s", fill=(230, 225, 205))
    return out


def main():
    files = [p for p in sorted(ROOT.rglob("*.ogg")) if any(fnmatch.fnmatch(p.stem, q) for q in sys.argv[2:])]
    cols = min(6, len(files))
    rows = -(-len(files) // cols)
    sheet = Image.new("RGB", (cols * (W + 4), rows * (H + WAVE + 16)), (30, 34, 32))
    for i, p in enumerate(files):
        sheet.paste(cell(p), ((i % cols) * (W + 4), (i // cols) * (H + WAVE + 16)))
    sheet.save(sys.argv[1])
    print(len(files), sheet.size)


main()
