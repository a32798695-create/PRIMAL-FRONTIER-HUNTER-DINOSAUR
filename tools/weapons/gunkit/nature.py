"""Painters for things an animal leaves behind: droppings, bark, splintered wood."""
import numpy as np

from .materials import Out, lin
from .noise import fbm, smooth


def dung(s, color="#4a3a22", fibre=1.0, seed=300):
    """Rough crumbly mass with undigested fibres; the crust is lighter than the cracks."""
    p = s.p
    lump = fbm(p, (28, 28, 28), 4, seed=seed)
    grain = fbm(p, (190, 190, 190), 3, seed=seed + 1)
    straw = smooth(0.80, 0.97, fbm(p, (420, 60, 420), 3, seed=seed + 2, ridged=True)) + smooth(0.83, 0.97, fbm(p, (60, 420, 300), 3, seed=seed + 3, ridged=True))
    o = Out(len(p), lin(color) * (1 + 0.28 * lump + 0.16 * grain)[:, None], 0.94, 0.0, lump * 9e-4 + grain * 5e-4)
    o.blend(np.clip(straw, 0, 1) * 0.85 * fibre, lin("#a08a52"), 0.9, height=4e-4)
    o.blend(np.clip(smooth(0.75, 0.25, s.ao) + s.cav, 0, 1) * 0.85, lin("#1a130a"), 0.8)
    return o.blend(smooth(0.25, 0.8, lump + s.n[:, 2] * 0.35) * 0.35, lin("#7b6a44"), 0.97)


def bark(s, color="#4b3a2a", seed=310):
    p = s.p
    ridge = fbm(p, (110, 110, 9), 4, seed=seed, ridged=True)
    crack = smooth(0.45, 0.05, ridge)
    tone = fbm(p, (12, 12, 5), 3, seed=seed + 1)
    o = Out(len(p), lin(color) * (1 + 0.30 * tone + 0.25 * (ridge - 0.5))[:, None], 0.92, 0.0, ridge * 1.6e-3)
    o.blend(crack * 0.8, lin("#1c1510"), 0.95)
    moss = smooth(0.30, 0.75, fbm(p, (16, 16, 10), 4, seed=seed + 2) + s.n[:, 2] * 0.3)
    return o.blend(moss * 0.45, lin("#59602c"), 0.97)


def splinter(s, seed=320):
    """Fresh torn wood: pale, stringy along the grain."""
    p = s.p
    string = fbm(p, (420, 420, 14), 4, seed=seed, ridged=True)
    o = Out(len(p), lin("#c9a46c") * (0.72 + 0.45 * string)[:, None], 0.86, 0.0, string * 8e-4)
    return o.blend(np.clip(smooth(0.8, 0.3, s.ao) + smooth(0.35, 0.08, string) * 0.7, 0, 1) * 0.75, lin("#6e4d2b"), 0.9)
