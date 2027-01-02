#!/usr/bin/env python3
"""Real atmosphere, solved once offline: Rayleigh, Mie and ozone with multiple scattering (after Hillaire 2020).
Output for pack_sky.gd: .scratch/sky/air.bin and haze.bin (sun height x view height x azimuth, rgb half floats) and sky.json with the
colour of the sunlight for every sun height. The air here is a little hazier than over a city: a damp forest in late summer."""
import json
import math
import os

import wnoise  # noqa: F401  sets the thread count
import numpy as np
from numba import njit, prange

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/sky")
RG, RT = 6360e3, 6460e3
RAY = np.array([5.802e-6, 13.558e-6, 33.1e-6])
MIE_S, MIE_A = 3.996e-6 * 1.7, 4.40e-6 * 0.9
OZO = np.array([0.650e-6, 1.881e-6, 0.085e-6])
NS, NV, NA = 48, 64, 24
SUN_LOW, SUN_HIGH = -14.0, 70.0


@njit(inline="always")
def density(h):
    return math.exp(-h / 8000.0), math.exp(-h / 1200.0), max(0.0, 1.0 - abs(h - 25000.0) / 15000.0)


@njit(inline="always")
def top_distance(r, mu):
    d = r * r * (mu * mu - 1.0) + RT * RT
    return -r * mu + math.sqrt(max(d, 0.0))


@njit(inline="always")
def hits_ground(r, mu):
    return mu < 0.0 and r * r * (mu * mu - 1.0) + RG * RG >= 0.0


@njit(parallel=True, cache=True)
def transmittance(nr, nm):
    out = np.zeros((nr, nm, 3))
    for i in prange(nr):
        r = RG + (RT - RG) * (i / (nr - 1)) ** 2 + 1.0
        for j in range(nm):
            mu = -0.35 + 1.35 * j / (nm - 1)
            if hits_ground(r, mu):
                # fade instead of a hard step: refraction and a wide horizon soften the terminator
                edge = -math.sqrt(1.0 - (RG / r) ** 2)
                fade = math.exp((mu - edge) * 90.0)
                mu2 = edge
            else:
                fade = 1.0
                mu2 = mu
            L = top_distance(r, mu2)
            n = 80
            od = np.zeros(3)
            for k in range(n):
                t = L * ((k + 0.5) / n) ** 2
                dt = L * (((k + 1) / n) ** 2 - (k / n) ** 2)
                rr = math.sqrt(r * r + t * t + 2 * r * t * mu2)
                a, b, c = density(rr - RG)
                for q in range(3):
                    od[q] += (RAY[q] * a + (MIE_S + MIE_A) * b + OZO[q] * c) * dt
            for q in range(3):
                out[i, j, q] = math.exp(-od[q]) * fade
    return out


@njit(inline="always")
def look(lut, r, mu, q):
    nr, nm = lut.shape[0], lut.shape[1]
    u = math.sqrt(max(min((r - RG) / (RT - RG), 1.0), 0.0)) * (nr - 1)
    v = max(min((mu + 0.35) / 1.35, 1.0), 0.0) * (nm - 1)
    i, j = min(int(u), nr - 2), min(int(v), nm - 2)
    a, b = u - i, v - j
    return (lut[i, j, q] * (1 - a) + lut[i + 1, j, q] * a) * (1 - b) + (lut[i, j + 1, q] * (1 - a) + lut[i + 1, j + 1, q] * a) * b


@njit(parallel=True, cache=True)
def multiple(T, nr, nm, albedo):
    out = np.zeros((nr, nm, 3))
    for i in prange(nr):
        r = RG + (RT - RG) * (i / (nr - 1)) ** 2 + 10.0
        for j in range(nm):
            mus = -0.35 + 1.35 * j / (nm - 1)
            L2 = np.zeros(3)
            fm = np.zeros(3)
            n = 8
            for a in range(n):
                th = math.acos(1 - 2 * (a + 0.5) / n)
                for b in range(n):
                    ph = 2 * math.pi * (b + 0.5) / n
                    mu = math.cos(th)
                    nu = math.sin(th) * math.cos(ph) * math.sqrt(max(1 - mus * mus, 0)) + mu * mus
                    ground = hits_ground(r, mu)
                    L = -r * mu - math.sqrt(max(r * r * (mu * mu - 1) + RG * RG, 0)) if ground else top_distance(r, mu)
                    steps = 24
                    thr = np.ones(3)
                    for k in range(steps):
                        t = L * (k + 0.4) / steps
                        dt = L / steps
                        rr = math.sqrt(r * r + t * t + 2 * r * t * mu)
                        ms = (r * mus + t * nu) / rr
                        da, db, dc = density(rr - RG)
                        for q in range(3):
                            sca = RAY[q] * da + MIE_S * db
                            ext = sca + MIE_A * db + OZO[q] * dc
                            s = sca * look(T, rr, ms, q)
                            e = math.exp(-ext * dt)
                            g = (1 - e) / max(ext, 1e-12)
                            L2[q] += thr[q] * s * g / (4 * math.pi)
                            fm[q] += thr[q] * sca * g
                            thr[q] *= e
                    if ground:
                        rr = RG
                        ms = (r * mus + L * nu) / rr
                        for q in range(3):
                            L2[q] += thr[q] * albedo[q] * max(ms, 0.0) * look(T, RG + 1, ms, q) / math.pi
            for q in range(3):
                l, f = L2[q] / (n * n), fm[q] / (n * n)
                out[i, j, q] = l / (1 - f)
    return out


@njit(parallel=True, cache=True)
def sky(T, M, suns, views, azis):
    air = np.zeros((len(suns), len(views), len(azis), 3))
    haze = np.zeros((len(suns), len(views), len(azis), 3))
    r = RG + 120.0
    for s in prange(len(suns)):
        mus = math.sin(suns[s])
        cs = math.cos(suns[s])
        for v in range(len(views)):
            mu = math.sin(views[v])
            cv = math.cos(views[v])
            for a in range(len(azis)):
                nu = cs * cv * math.cos(azis[a]) + mu * mus
                ground = hits_ground(r, mu)
                L = -r * mu - math.sqrt(max(r * r * (mu * mu - 1) + RG * RG, 0)) if ground else top_distance(r, mu)
                pr = 3.0 / (16.0 * math.pi) * (1 + nu * nu)
                steps = 64
                thr = np.ones(3)
                for k in range(steps):
                    t0, t1 = L * (k / steps) ** 2, L * ((k + 1) / steps) ** 2
                    t, dt = 0.5 * (t0 + t1), t1 - t0
                    rr = math.sqrt(r * r + t * t + 2 * r * t * mu)
                    ms = (r * mus + t * nu) / rr
                    da, db, dc = density(rr - RG)
                    for q in range(3):
                        sr, sm = RAY[q] * da, MIE_S * db
                        ext = sr + sm + MIE_A * db + OZO[q] * dc
                        e = math.exp(-ext * dt)
                        g = (1 - e) / max(ext, 1e-12) * thr[q]
                        light = look(T, rr, ms, q)
                        air[s, v, a, q] += g * (sr * light * pr + (sr + sm) * look(M, rr, ms, q))
                        haze[s, v, a, q] += g * sm * light
                        thr[q] *= e
    return air, haze


def main():
    os.makedirs(OUT, exist_ok=True)
    T = transmittance(64, 256)
    M = multiple(T, 32, 48, np.array([0.10, 0.12, 0.06]))
    # dense around the horizon in both directions
    u = np.linspace(0, 1, NS)
    suns = np.radians(SUN_LOW + (SUN_HIGH - SUN_LOW) * u ** 1.6)
    w = np.linspace(-1, 1, NV)
    views = np.radians(90.0 * np.sign(w) * w * w)
    azis = np.linspace(0, np.pi, NA)
    air, haze = sky(T, M, suns, views, azis)
    exposure = 11.0
    # The eye adapts: dusk is shown much brighter than it is. Each sun height gets the brightness of this curve, its own colours stay.
    lum = np.array([0.25, 0.6, 0.15])
    up = views > 0
    cw = np.sin(views[up]) * np.cos(views[up]) + 0.08
    mean = np.array([np.average(((air[s, up] + haze[s, up] / (4 * np.pi)) @ lum).mean(1), weights=cw) for s in range(NS)]) * exposure
    deg = np.degrees(suns)
    want = np.interp(deg, [-14, -11, -8, -5, -2, 0, 3, 7, 14, 30, 70], [0.0025, 0.007, 0.018, 0.042, 0.078, 0.105, 0.14, 0.175, 0.215, 0.25, 0.27])
    gain = want / np.maximum(mean, 1e-12)
    air *= gain[:, None, None, None]
    haze *= gain[:, None, None, None]
    for name, a in (("air", air), ("haze", haze)):
        b = np.concatenate([a * exposure, np.ones(a.shape[:-1] + (1,))], -1).astype("<f2")
        b.tofile(os.path.join(OUT, name + ".bin"))
    sun = [[float(look.py_func(T, RG + 120.0, math.sin(e), q)) for q in range(3)] for e in suns]
    dome = []
    for s in range(NS):          # sky light on level ground, cosine weighted
        up = views > 0
        cw = np.sin(views[up]) * np.cos(views[up])
        g = np.trapezoid((air[s, up] + haze[s, up] / (4 * np.pi)).mean(1) * cw[:, None], views[up], axis=0) / np.trapezoid(cw, views[up])
        dome.append((g * exposure).tolist())
    json.dump(dict(sun=sun, dome=dome, low=SUN_LOW, high=SUN_HIGH, power=1.6), open(os.path.join(OUT, "sky.json"), "w"))
    for s in range(0, NS, 4):
        print("sun %6.1f  light %s  dome %s  zenith %s horizon %s" % (math.degrees(suns[s]), np.round(sun[s], 2), np.round(dome[s], 2), np.round(air[s, -1, 0] * exposure, 2), np.round(air[s, NV // 2 + 4, NA // 2] * exposure, 2)))
    # contact sheet to look at: rows = sun heights, columns = azimuth strip
    from PIL import Image
    rows = []
    for s in (2, 6, 9, 12, 14, 16, 18, 20, 24, 30, 40):
        img = np.zeros((90, 180, 3))
        el = np.linspace(0.5 * np.pi, 0, 90)
        az = np.linspace(0, np.pi, 180)
        for c in range(3):
            from scipy.ndimage import map_coordinates
            vv = (np.sqrt(el / (0.5 * np.pi)) + 1) / 2 * (NV - 1)
            A, V = np.meshgrid(az / np.pi * (NA - 1), vv)
            nu = np.cos(suns[s]) * np.cos(el)[:, None] * np.cos(az)[None] + np.sin(el)[:, None] * np.sin(suns[s])
            gg = 0.76
            ph = (1 - gg * gg) / (4 * np.pi * (1 + gg * gg - 2 * gg * nu) ** 1.5)
            img[..., c] = exposure * (map_coordinates(air[s, :, :, c], [V, A], order=1) + ph * map_coordinates(haze[s, :, :, c], [V, A], order=1))
        rows.append(img)
    sheet = np.concatenate(rows, 1)
    sheet = 1 - np.exp(-sheet * 1.4)
    Image.fromarray((np.clip(sheet, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(os.path.join(OUT, "sheet.png"))


if __name__ == "__main__":
    main()
