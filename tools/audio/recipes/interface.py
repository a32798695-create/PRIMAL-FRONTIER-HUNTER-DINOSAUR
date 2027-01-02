"""Sounds of the interface: oiled wood, brass, paper and coins. Short, dry and never sharp."""
import numpy as np

from lib.dsp import (SR, attack, butter, colored, curve, decay, drive, fades, forest_room, in_room, mix, modes, pitch, place, samples, scatter,
                     shelf, svf, tick, unit, white)
from lib.registry import sound

UI = dict(bus="UI", priority=8)


def wood(rng, f=620.0, t60=0.055, seconds=0.16, hard=0.5):
    """A knock on a small wooden box."""
    n = samples(seconds)
    x = modes(n, [f, f * 1.72, f * 2.63, f * 3.9, f * 5.3], [t60, t60 * 0.7, t60 * 0.5, t60 * 0.3, t60 * 0.2], [1, 0.55, 0.35, 0.2 * hard, 0.16 * hard], rng, 0.012)
    return x + 0.5 * hard * butter(white(rng, n) * decay(n, 0.006), [900, 5200], "band", 1)


def brass(rng, f=2400.0, t60=0.4, seconds=0.7, gains=(1, 0.7, 0.5, 0.35, 0.25)):
    """A small brass plate or coin."""
    n = samples(seconds)
    ratios = [1.0, 1.58, 2.24, 2.92, 3.77]
    x = modes(n, [f * r for r in ratios], [t60, t60 * 0.8, t60 * 0.55, t60 * 0.4, t60 * 0.28], gains, rng, 0.008)
    return x * attack(n, 0.0006) + 0.15 * butter(white(rng, n) * decay(n, 0.004), 5000, "high")


def coin(rng, f=None):
    """Two quick contacts: the coin lands and settles."""
    f = f or rng.uniform(2900, 3700)
    a = brass(rng, f, 0.34, 0.6, (0.5, 1, 0.75, 0.6, 0.4))
    b = brass(rng, f * rng.uniform(1.05, 1.12), 0.22, 0.45, (0.4, 1, 0.8, 0.6, 0.4))
    return mix((a, 0, 1.0), (b, rng.uniform(0.045, 0.075), 0.6))


def paper(rng, seconds=0.35):
    n = samples(seconds)
    grains = scatter(rng, n, curve([(0, 900), (0.3, 2600), (1, 200)], n), [tick(rng, 0.004, 1500, 9000, 0.003) for _ in range(5)], 3.0)
    sweep = svf(white(rng, n), pitch([(0, 1400), (0.6, 4200), (1, 2600)], n), 0.8, "band") * curve([(0, 0), (0.25, 1), (1, 0)], n)
    return grains * 2.0 + 0.5 * sweep


def swish(rng, seconds, low, high):
    n = samples(seconds)
    return svf(colored(rng, n, -3), pitch([(0, low), (1, high)], n), 1.1, "band") * curve([(0, 0), (0.45, 1), (1, 0)], n)


def marimba(rng, f, t60=0.9, seconds=1.4):
    """Tuned wooden bar over a tube: the fourth and tenth harmonic, a soft mallet."""
    n = samples(seconds)
    x = modes(n, [f, f * 3.98, f * 9.6], [t60, t60 * 0.22, t60 * 0.08], [1.0, 0.24, 0.10])
    return x * attack(n, 0.002) + 0.10 * butter(white(rng, n) * decay(n, 0.012), [300, 1800], "band", 1)


def horn(f, seconds, rise=0.18, bright=6.0):
    """Soft natural horn: harmonics open up with the swell."""
    n = samples(seconds)
    t = np.arange(n) / SR
    swell = np.minimum(t / rise, 1) * curve([(0, 0.7), (0.3, 1), (0.75, 0.8), (1, 0)], n)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 4.8 * t) * np.minimum(t / 0.6, 1)
    phase = 2 * np.pi * np.cumsum(f * vib * (1 - 0.02 * np.exp(-t / 0.03))) / SR
    x = np.zeros(n)
    for h in range(1, 14):
        if f * h < 9000:
            x += np.sin(phase * h) / h ** 0.7 * swell ** (1 + h / bright)
    return x * 0.4


def drum(rng, f=62.0, t60=0.7, seconds=1.2, snap=0.4):
    """Large skin drum."""
    n = samples(seconds)
    t = np.arange(n) / SR
    glide = f * (1 + 0.55 * np.exp(-t / 0.035))
    x = np.sin(2 * np.pi * np.cumsum(glide) / SR) * decay(n, t60)
    x += 0.4 * modes(n, [f * 1.59, f * 2.14, f * 2.65, f * 3.5], t60 * 0.45, [1, 0.7, 0.5, 0.4], rng, 0.01)
    x += snap * butter(white(rng, n) * decay(n, 0.03), [180, 2600], "band", 1)
    return drive(x, 1.6)


@sound("ui.hover", takes=3, level=-34, volume=-6, pitch=0.04, voices=2, gap=0.05, **{**UI, "priority": 4})
def hover(rng, take):
    return wood(rng, 1150 + 90 * take, 0.018, 0.06, 0.25)


@sound("ui.click", takes=3, level=-23, volume=-3, pitch=0.03, voices=3, **UI)
def click(rng, take):
    return mix((wood(rng, 560 + 25 * take, 0.05), 0, 1.0), (brass(rng, 3900, 0.09, 0.15), 0.004, 0.10), (wood(rng, 830, 0.03, 0.1, 0.8), 0.045, 0.35))


@sound("ui.back", takes=2, level=-24, volume=-3, pitch=0.03, voices=2, **UI)
def back(rng, take):
    return mix((wood(rng, 640, 0.035, 0.1), 0, 0.5), (wood(rng, 410 + 15 * take, 0.06), 0.05, 1.0))


@sound("ui.tab", takes=3, level=-26, volume=-3, pitch=0.03, voices=2, **UI)
def tab(rng, take):
    return mix((wood(rng, 760 + 40 * take, 0.035, 0.1, 0.7), 0, 1.0), (brass(rng, 4700, 0.05, 0.1), 0.01, 0.07))


@sound("ui.slider", takes=3, level=-33, volume=-5, pitch=0.05, voices=2, gap=0.03, **UI)
def slider(rng, take):
    return wood(rng, 1700 + 120 * take, 0.010, 0.04, 1.0)


@sound("ui.open", takes=2, level=-26, volume=-3, pitch=0.03, voices=2, **UI)
def opening(rng, take):
    return mix((swish(rng, 0.26, 500, 2600), 0, 2.2), (wood(rng, 480, 0.06), 0.10, 0.45), (paper(rng, 0.25), 0.05, 0.35))


@sound("ui.close", takes=2, level=-27, volume=-3, pitch=0.03, voices=2, **UI)
def closing(rng, take):
    return mix((swish(rng, 0.20, 2200, 480), 0, 2.2), (wood(rng, 380, 0.06), 0.13, 0.6))


@sound("ui.error", takes=2, level=-22, volume=-3, pitch=0.02, voices=2, gap=0.12, **UI)
def error(rng, take):
    a = mix((modes(samples(0.25), [186, 402, 655], [0.10, 0.05, 0.03], [1, 0.5, 0.3], rng, 0.01), 0, 1), (wood(rng, 300, 0.03, 0.1, 0.3), 0, 0.4))
    return mix((a, 0, 1.0), (a, 0.11, 0.8))


@sound("ui.coin", takes=5, level=-24, volume=-4, pitch=0.05, voices=5, gap=0.03, **UI)
def coins(rng, take):
    return coin(rng)


@sound("ui.toast", takes=2, level=-26, volume=-3, pitch=0.01, voices=2, **UI)
def toast(rng, take):
    return mix((marimba(rng, 587.3, 0.5, 0.9), 0, 0.8), (marimba(rng, 880.0, 0.5, 0.9), 0.09, 0.6))


@sound("ui.equip", takes=3, level=-20, volume=-3, pitch=0.03, voices=2, **UI)
def equip(rng, take):
    n = samples(0.3)
    leather = svf(colored(rng, n, -4), 900, 0.9, "band") * curve([(0, 0), (0.2, 1), (0.5, 0.3), (0.7, 0.6), (1, 0)], n)
    lock = modes(samples(0.25), [310, 1240, 2130, 3320, 4750], [0.05, 0.07, 0.06, 0.05, 0.03], [1, 0.8, 0.6, 0.5, 0.3], rng, 0.02)
    return mix((leather, 0, 1.4), (lock, 0.13, 1.0), (lock[::1] * 0.5, 0.19, 0.8), (wood(rng, 420, 0.05), 0.13, 0.6))


@sound("ui.buy", takes=2, level=-19, volume=-2, pitch=0.01, voices=2, **UI)
def buy(rng, take):
    out = np.zeros(samples(1.7))
    at = 0.0
    for i in range(7):
        place(out, coin(rng), at, 0.42 * 0.93 ** i)
        at += rng.uniform(0.035, 0.085)
    place(out, equip(rng, 0), 0.30, 0.5)
    for f, when, g in [(293.7, 0.34, 0.7), (440.0, 0.40, 0.55), (587.3, 0.46, 0.55), (740.0, 0.54, 0.45)]:
        place(out, marimba(rng, f, 1.0, 1.2), when, g)
    return in_room(out, forest_room(rng, 0.8, 0.5, 8, 0.6), 0.25, 0.3)


@sound("ui.mission_accept", takes=1, level=-20, volume=-2, voices=1, **UI)
def mission_accept(rng, take):
    stamp = mix((modes(samples(0.3), [96, 174, 330], [0.16, 0.08, 0.05], [1, 0.6, 0.3], rng, 0.01), 0, 1.0), (wood(rng, 260, 0.05, 0.15, 0.6), 0, 0.7))
    return mix((paper(rng, 0.4), 0, 0.8), (stamp, 0.30, 1.2), (marimba(rng, 293.7, 0.8, 1.1), 0.36, 0.5), (marimba(rng, 440.0, 0.8, 1.1), 0.46, 0.45))


@sound("ui.mission_complete", takes=1, level=-18, volume=-1, voices=1, **UI)
def mission_complete(rng, take):
    parts = [(drum(rng, 64, 0.6), 0, 0.9), (horn(146.8, 2.6, 0.25), 0.02, 0.34), (horn(220.0, 2.4, 0.25), 0.16, 0.28), (horn(293.7, 2.2, 0.3), 0.34, 0.30)]
    for i, f in enumerate([293.7, 440.0, 587.3, 740.0, 880.0]):
        parts.append((marimba(rng, f, 1.1, 1.5), 0.10 * i + 0.05, 0.42))
    return in_room(fades(mix(*parts), 0, 0.5), forest_room(rng, 1.2, 0.9, 10, 0.5), 0.35, 0.6)


@sound("ui.level_up", takes=1, level=-17, volume=0, voices=1, **UI)
def level_up(rng, take):
    parts = [(drum(rng, 58, 0.8), 0, 1.0), (drum(rng, 76, 0.5), 0.30, 0.6), (drum(rng, 58, 0.9), 0.46, 1.0)]
    for f, when in [(146.8, 0.0), (220.0, 0.15), (293.7, 0.30), (370.0, 0.46), (440.0, 0.46)]:
        parts.append((horn(f, 3.0 - when, 0.22, 4.5), when, 0.30))
    for i, f in enumerate([587.3, 740.0, 880.0, 1174.7]):
        parts.append((marimba(rng, f, 1.3, 1.8), 0.46 + 0.09 * i, 0.32))
    parts.append((coin(rng), 0.5, 0.10))
    return in_room(fades(mix(*parts), 0, 0.6), forest_room(rng, 1.4, 1.0, 10, 0.5), 0.4, 0.8)


@sound("ui.achievement", takes=1, level=-18, volume=-1, voices=1, **UI)
def achievement(rng, take):
    parts = [(brass(rng, 1760, 1.6, 2.2), 0.0, 0.16), (brass(rng, 2349, 1.4, 2.0), 0.12, 0.13), (drum(rng, 70, 0.5), 0.0, 0.7)]
    for f, when in [(220.0, 0.0), (277.2, 0.05), (329.6, 0.10), (440.0, 0.16)]:
        parts.append((horn(f, 2.4, 0.3, 4.0), when, 0.26))
    return in_room(fades(mix(*parts), 0, 0.5), forest_room(rng, 1.2, 1.0, 8, 0.7), 0.35, 0.6)


@sound("ui.unlock_mode", takes=1, level=-14, volume=0, voices=1, quality=4, **UI)
def unlock_mode(rng, take):
    """Under the roar: a falling sub, three blows and low brass that bends."""
    n = samples(5.0)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(pitch([(0, 78), (0.35, 36), (1, 31)], n)) / SR) * curve([(0, 1), (0.4, 0.6), (1, 0)], n)
    growl = np.zeros(n)
    for f, g in [(36.7, 1.0), (55.0, 0.8), (73.4, 0.7), (77.8, 0.35), (110.0, 0.4)]:
        bend = f * (1 - 0.06 * np.exp(-t / 0.5) + 0.004 * np.sin(2 * np.pi * 5.1 * t))
        phase = np.cumsum(bend) / SR
        growl += g * (2 * (phase % 1.0) - 1)
    growl = svf(growl, pitch([(0, 300), (0.15, 1900), (0.5, 700), (1, 180)], n), 0.9) * curve([(0, 0), (0.05, 1), (0.5, 0.7), (1, 0)], n)
    parts = [(sub, 0, 0.9), (drive(growl, 1.8), 0, 0.42), (drum(rng, 44, 1.4, 2.0, 0.7), 0, 1.4), (drum(rng, 44, 1.4, 2.0, 0.7), 1.15, 1.2), (drum(rng, 40, 1.8, 2.4, 0.8), 1.5, 1.5)]
    return shelf(in_room(mix(*parts), forest_room(rng, 2.4, 2.0, 14, 0.4), 0.5, 1.0), 2500, -2)
