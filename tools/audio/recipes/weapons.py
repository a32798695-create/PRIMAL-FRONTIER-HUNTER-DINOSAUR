"""Weapons. A shot is the blast wave at the muzzle, the gas that follows, the thump of the big low frequencies, the crack of a
fast bullet, the action, and the forest that answers. Actions are built from single metal and wood contacts on a time line."""
from dataclasses import dataclass

import numpy as np

from lib.dsp import (SR, attack, butter, canyon_room, colored, curve, decay, drive, fades, forest_room, in_room, mix, modes, peak, pitch, place, samples,
                     scatter, shelf, svf, tick, unit, white)
from lib.registry import add


@dataclass
class Gun:
    blast: float = 0.9       # length of the pressure wave in ms: the bigger the charge, the longer and deeper
    thump: float = 62.0      # Hz
    body: float = 1.0        # amount of gas noise around 150-900 Hz
    crack: float = 0.6       # supersonic bullet
    bright: float = 0.6
    tail: float = 0.34       # how much forest
    size: float = 1.0        # weight of the moving parts
    wood: float = 0.6        # wooden stock instead of polymer
    action: str = "bolt"
    level: float = -11.5


GUNS = {
    "basic_hunting_rifle": Gun(0.80, 70, 0.9, 0.55, 0.60, 0.32, 1.0, 0.9, "bolt"),
    "classic_rifle": Gun(0.95, 64, 1.1, 0.35, 0.48, 0.34, 1.0, 1.0, "lever"),
    "heavy_hunting_rifle": Gun(1.50, 48, 1.5, 0.45, 0.45, 0.42, 1.35, 1.0, "bolt", -10.0),
    "semi_automatic_rifle": Gun(0.75, 72, 0.9, 0.65, 0.66, 0.30, 0.9, 0.4, "semi"),
    "precision_rifle": Gun(0.90, 60, 0.9, 0.90, 0.72, 0.38, 1.0, 0.7, "bolt"),
    "advanced_hunting_rifle": Gun(0.85, 62, 1.0, 0.80, 0.70, 0.34, 0.85, 0.1, "straight"),
    "powerful_rifle": Gun(2.00, 40, 1.9, 0.35, 0.40, 0.46, 1.5, 1.0, "break", -9.5),
    "compact_shotgun": Gun(1.60, 54, 1.7, 0.10, 0.42, 0.30, 1.1, 0.5, "pump"),
    "heavy_shotgun": Gun(2.10, 46, 2.0, 0.10, 0.38, 0.36, 1.3, 0.3, "semi", -10.0),
    "tactical_rifle": Gun(0.55, 84, 0.7, 0.75, 0.80, 0.24, 0.7, 0.0, "semi", -12.5),
    "long_range_rifle": Gun(2.20, 38, 1.7, 1.00, 0.62, 0.55, 1.4, 0.2, "bolt", -9.5),
    "tranquilizer_rifle": Gun(0.0, 120, 0.6, 0.0, 0.5, 0.10, 0.8, 0.8, "bolt", -18.0),
    "advanced_tranquilizer": Gun(0.0, 150, 0.5, 0.0, 0.7, 0.08, 0.7, 0.0, "semi", -19.0),
    "experimental_rifle": Gun(0.6, 52, 0.8, 1.0, 0.9, 0.40, 0.9, 0.0, "coil", -11.5),
    "legendary_hunter_rifle": Gun(1.15, 54, 1.2, 0.85, 0.66, 0.46, 1.05, 1.0, "bolt", -10.5),
}


# --- Mechanics ------------------------------------------------------------------------------------

def clack(rng, f=900.0, weight=1.0, stock=0.6, ring=1.0, seconds=0.22):
    """Two steel parts meet. Steel gives the inharmonic ring, the stock a dull knock below."""
    n = samples(seconds)
    ratios = np.array([1.0, 1.47, 2.09, 2.76, 3.9, 5.2, 6.8])
    steel = modes(n, f * ratios / weight ** 0.5, np.array([42, 50, 38, 32, 26, 18, 12]) * 0.001 * ring, [0.5, 0.8, 1, 0.8, 0.65, 0.5, 0.35], rng, 0.03)
    hit = butter(white(rng, n) * decay(n, 0.005), [1800, 11000], "band", 1)
    knock = modes(n, [190 / weight ** 0.4, 330, 520], [0.05, 0.035, 0.025], [1, 0.6, 0.4], rng, 0.05)
    return 0.8 * steel + 0.9 * hit + stock * 0.9 * knock


def slide(rng, seconds, f0, f1, grit=0.5):
    """Steel on oiled steel: a hiss whose pitch follows the speed, with small catches."""
    n = samples(seconds)
    speed = curve([(0, 0.1), (0.35, 1), (0.8, 0.8), (1, 0.1)], n)
    x = svf(white(rng, n), pitch([(0, f0), (1, f1)], n), 1.6, "band") * speed
    x += 0.4 * svf(white(rng, n), 5200, 1.2, "band") * speed
    return x * 0.8 + grit * scatter(rng, n, 260 * speed, [tick(rng, 0.004, 1800, 9000, 0.003) for _ in range(4)], 2.5)


def brass_case(rng, seconds=0.5):
    """The empty case leaves and rings once on something hard."""
    n = samples(seconds)
    f = rng.uniform(3600, 4700)
    x = modes(n, [f, f * 1.43, f * 2.1], [0.16, 0.11, 0.07], [1, 0.7, 0.4], rng, 0.02) * attack(n, 0.0005)
    return mix((x, 0, 0.8), (x, rng.uniform(0.07, 0.12), 0.45), (x, rng.uniform(0.15, 0.2), 0.2))


def round_in(rng, size=1.0, stock=0.5):
    """Thumb pushes a cartridge past the lips of the magazine."""
    return mix((slide(rng, 0.10, 1500, 2400, 0.3), 0, 0.45), (clack(rng, 1250 / size, size, stock, 0.7, 0.14), 0.085, 0.75), (clack(rng, 2300, 0.6, 0.1, 0.5, 0.08), 0.12, 0.25))


def magazine(rng, size, out):
    if out:
        return mix((clack(rng, 1700, 0.7, 0.2, 0.5), 0, 0.5), (slide(rng, 0.16, 900, 1500, 0.6), 0.03, 0.7), (clack(rng, 700, size, 0.3, 0.6), 0.16, 0.35))
    return mix((slide(rng, 0.13, 1300, 800, 0.6), 0, 0.7), (clack(rng, 760, size, 0.7, 0.9), 0.13, 1.2), (clack(rng, 2100, 0.7, 0.1, 0.6), 0.15, 0.4))


def cloth(rng, seconds=0.35):
    n = samples(seconds)
    x = svf(colored(rng, n, -3), pitch([(0, 700), (0.5, 1700), (1, 900)], n), 0.7, "band") * curve([(0, 0), (0.3, 1), (0.6, 0.4), (0.75, 0.7), (1, 0)], n)
    return x + 0.6 * scatter(rng, n, 380, [tick(rng, 0.005, 900, 6000, 0.004) for _ in range(4)], 3)


def bolt_open(rng, g):
    return mix((clack(rng, 1150 / g.size, g.size, g.wood, 0.7), 0, 0.8), (slide(rng, 0.15, 900, 2100), 0.09, 0.9), (clack(rng, 820 / g.size, g.size, g.wood, 1.0), 0.23, 1.0))


def bolt_close(rng, g):
    return mix((slide(rng, 0.13, 2000, 1000), 0, 0.9), (clack(rng, 900 / g.size, g.size, g.wood, 1.0), 0.13, 1.0), (clack(rng, 1350 / g.size, g.size, g.wood, 0.8), 0.24, 0.95))


def action(rng, g):
    """One complete cycle by hand."""
    if g.action == "lever":
        return mix((clack(rng, 980, 1.0, g.wood, 0.8), 0, 0.8), (slide(rng, 0.13, 800, 1800), 0.03, 0.8), (clack(rng, 700, 1.1, g.wood), 0.15, 1.0), (brass_case(rng), 0.17, 0.16),
                   (slide(rng, 0.12, 1700, 900), 0.27, 0.8), (clack(rng, 860, 1.1, g.wood, 1.1), 0.39, 1.2))
    if g.action == "pump":
        return mix((slide(rng, 0.13, 420, 900, 0.9), 0, 1.2), (clack(rng, 560, 1.3, 0.8, 0.9), 0.12, 1.2), (brass_case(rng), 0.16, 0.10), (slide(rng, 0.12, 900, 460, 0.9), 0.24, 1.2), (clack(rng, 640, 1.3, 0.9, 0.9), 0.36, 1.35))
    if g.action == "straight":
        return mix((slide(rng, 0.10, 1000, 2400, 0.2), 0, 0.9), (clack(rng, 1050, 0.9, 0.2), 0.10, 0.9), (brass_case(rng), 0.12, 0.14), (slide(rng, 0.10, 2400, 1100, 0.2), 0.20, 0.9), (clack(rng, 1180, 0.9, 0.3), 0.30, 1.1))
    if g.action == "break":
        return mix((clack(rng, 620, 1.4, 1.0), 0, 1.0), (brass_case(rng), 0.25, 0.25), (clack(rng, 520, 1.6, 1.2, 1.3), 0.62, 1.4))
    if g.action == "semi":
        return mix((slide(rng, 0.09, 1100, 2000), 0, 0.8), (clack(rng, 760 / g.size, g.size, 0.4), 0.10, 1.0), (slide(rng, 0.05, 2000, 1200), 0.22, 0.8), (clack(rng, 820 / g.size, g.size, 0.5, 1.0), 0.27, 1.3))
    if g.action == "coil":
        return mix((clack(rng, 1500, 0.7, 0.1, 0.6), 0, 0.8), (whine(rng, 0.55, 500, 2600), 0.05, 0.35), (clack(rng, 2100, 0.6, 0.1, 0.9), 0.52, 0.7))
    return mix((bolt_open(rng, g), 0, 1.0), (brass_case(rng), 0.24, 0.15), (bolt_close(rng, g), 0.40, 1.0))


def whine(rng, seconds, f0, f1):
    """Capacitors fill: a thin rising tone with its octave and a flutter."""
    n = samples(seconds)
    f = pitch([(0, f0), (0.7, f1 * 0.9), (1, f1)], n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2.01 * ph) + 0.3 * np.sin(3 * ph + 2 * np.sin(2 * np.pi * 57 * np.arange(n) / SR))
    return x * curve([(0, 0), (0.15, 0.6), (0.9, 1), (1, 0)], n)


# --- Shots ----------------------------------------------------------------------------------------

def gas(rng, seconds, g):
    """Turbulent gas: every octave dies at its own speed, the treble first."""
    n = samples(seconds)
    out = np.zeros(n)
    k = 0.75 + 0.35 * g.blast
    for f, t60, gain in [(85, 0.30, 0.9), (190, 0.25, 1.1 * g.body), (420, 0.19, 1.25 * g.body), (950, 0.135, 1.0 * g.body ** 0.5), (2100, 0.090, 0.55 + 0.6 * g.bright), (4600, 0.055, 0.25 + 0.7 * g.bright), (9500, 0.035, 0.1 + 0.6 * g.bright)]:
        out += gain * butter(white(rng, n), [f / 1.55, min(f * 1.55, 16000)], "band", 1) * np.exp(-6.9078 * np.arange(n) / SR / (t60 * k))
    return out


def firearm(rng, take, g):
    n = samples(0.75)
    t = np.arange(n) / SR
    tp = g.blast / 1000.0
    wave = (1 - t / tp) * np.exp(-0.85 * t / tp) * (t < 9 * tp)
    # Ground and body throw the wave back a few thousandths later; that is where the weight comes from.
    dry = np.zeros(n)
    for at, gain in [(0, 1.0), (rng.uniform(0.0016, 0.0024), 0.55), (rng.uniform(0.0040, 0.0060), -0.45), (rng.uniform(0.009, 0.013), 0.30), (rng.uniform(0.017, 0.022), 0.2)]:
        place(dry, wave, at, 3.2 * gain)
    dry += 1.15 * gas(rng, 0.75, g)
    glide = pitch([(0, g.thump * 2.6), (0.10, g.thump * 1.15), (1, g.thump * 0.8)], n)
    dry += 1.7 * np.sin(2 * np.pi * np.cumsum(glide) / SR) * decay(n, 0.16 + 0.07 * g.blast) * attack(n, 0.002)
    if g.crack > 0:
        m = samples(0.02)
        shock = butter(white(rng, m), [2500, 15000], "band", 1) * decay(m, 0.006)
        place(dry, shock, 0.0, 3.0 * g.crack)
    dry = drive(dry, 2.6)
    # The pressure falls fast: most of the blow is over after a twentieth of a second.
    dry *= 0.30 + 0.70 * decay(n, 0.14 + 0.05 * g.blast)
    parts = [(dry, 0, 1.0)]
    if g.action == "semi":
        parts.append((mix((clack(rng, 900, g.size, 0.2), 0, 1.0), (clack(rng, 1100, g.size, 0.3), 0.055, 0.9)), 0.045, 0.14 * np.max(np.abs(dry))))
    x = mix(*parts)
    room = forest_room(rng, 2.2, 1.35 + 0.3 * g.blast, 34, 0.35)
    wet = in_room(x, room, g.tail * 1.25, 1.9)
    # The far edge of the forest answers once more.
    far = butter(in_room(x, forest_room(rng, 0.8, 0.7, 6, 0.1), 1.0, 0.5), 1100, "low", 2)
    wet = mix((wet, 0, 1.0), (far, rng.uniform(0.30, 0.46), g.tail * 0.30), (butter(far, 600, "low"), rng.uniform(0.75, 1.0), g.tail * 0.20))
    return fades(peak(shelf(wet, 500, 5.0), 2600, 3.0 * g.bright, 0.6), 0.0, 0.5)


def dart(rng, take, g):
    """Compressed gas: a valve knocks, the gas coughs through the barrel."""
    n = samples(0.34)
    cough = svf(white(rng, n), pitch([(0, 2600), (0.08, 1300), (1, 420)], n), 1.1, "band") * decay(n, 0.11) * attack(n, 0.0015)
    hiss = butter(white(rng, n), 4200, "high") * decay(n, 0.16) * 0.22 * (0.6 + g.bright)
    knock = modes(n, [g.thump, g.thump * 2.3, g.thump * 3.9], [0.07, 0.05, 0.03], [1.1, 0.7, 0.4], rng, 0.03)
    x = mix((cough, 0.004, 1.5), (hiss, 0.006, 1.0), (knock, 0, 0.9), (clack(rng, 1500, 0.7, g.wood, 0.5), 0, 0.5))
    return in_room(x, forest_room(rng, 0.9, 0.7, 14, 0.4), g.tail, 0.7)


def coil(rng, take, g):
    """No powder: a hard electric crack, a falling tone in the coils and the crack of the bullet."""
    n = samples(0.9)
    f = pitch([(0, 5200), (0.03, 1400), (0.15, 260), (1, 70)], n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    zap = (np.sin(ph) + 0.6 * np.sign(np.sin(1.5 * ph + 1.5 * np.sin(2 * np.pi * 100 * np.arange(n) / SR)))) * decay(n, 0.34)
    sizzle = scatter(rng, n, curve([(0, 2600), (0.2, 500), (1, 0)], n), [tick(rng, 0.004, 3000, 14000, 0.003) for _ in range(6)], 2)
    return fades(mix((firearm(rng, take, g), 0, 1.0), (drive(zap, 2.0), 0, 0.10), (sizzle, 0.01, 0.16)), 0, 0.4)


def shot(rng, take, g):
    return (coil if g.action == "coil" else dart if g.blast == 0.0 else firearm)(rng, take, g)


# --- Handling -------------------------------------------------------------------------------------

def reload(rng, g, seconds):
    """Whole reload on the length given by the data table."""
    s = seconds
    if g.action == "break":
        parts = [(clack(rng, 600, 1.4, 1.0), 0.18 * s, 1.0), (brass_case(rng), 0.26 * s, 0.35), (brass_case(rng), 0.30 * s, 0.3), (cloth(rng, 0.4), 0.33 * s, 0.35),
                 (round_in(rng, 1.4, 0.8), 0.50 * s, 1.0), (round_in(rng, 1.4, 0.8), 0.64 * s, 1.0), (clack(rng, 500, 1.7, 1.3, 1.3), 0.88 * s, 1.5)]
    elif g.action == "semi":
        parts = [(magazine(rng, g.size, True), 0.14 * s, 1.0), (cloth(rng, 0.45), 0.26 * s, 0.45), (magazine(rng, g.size, False), 0.55 * s, 1.0), (action(rng, g), 0.80 * s, 0.9)]
    elif g.action == "coil":
        parts = [(magazine(rng, 0.8, True), 0.12 * s, 0.9), (cloth(rng, 0.4), 0.25 * s, 0.4), (magazine(rng, 0.8, False), 0.50 * s, 1.0), (whine(rng, 0.8, 300, 2900), 0.62 * s, 0.28), (clack(rng, 2100, 0.6, 0.1), 0.90 * s, 0.7)]
    else:
        # Bolt actions: open, push the cartridges down, close.
        parts = [(bolt_open(rng, g), 0.06 * s, 1.0), (brass_case(rng), 0.06 * s + 0.24, 0.16), (cloth(rng, 0.35), 0.20 * s, 0.4)]
        for i in range(4):
            parts.append((round_in(rng, g.size, g.wood), (0.34 + 0.115 * i) * s, 0.75))
        parts.append((bolt_close(rng, g), 0.84 * s, 1.0))
    x = mix(*parts)
    return fades(x[: samples(s + 0.3)], 0.002, 0.05)


def raising(rng, g):
    return mix((cloth(rng, 0.32), 0, 0.8), (clack(rng, 1300 / g.size, 0.8, g.wood, 0.5), 0.16, 0.35), (clack(rng, 420, 1.2, 1.0 * g.wood + 0.3, 0.3), 0.24, 0.6))


def dry_fire(rng, g):
    return mix((clack(rng, 2300 / g.size, 0.7, 0.3, 0.45, 0.12), 0, 1.0), (clack(rng, 1300, 0.7, 0.2, 0.3, 0.1), 0.018, 0.4))


TIMES = {"basic_hunting_rifle": 2.8, "heavy_hunting_rifle": 3.2, "semi_automatic_rifle": 2.4, "precision_rifle": 3.0, "advanced_hunting_rifle": 2.5, "powerful_rifle": 3.4,
         "tactical_rifle": 2.2, "long_range_rifle": 4.0, "tranquilizer_rifle": 2.6, "advanced_tranquilizer": 2.4, "experimental_rifle": 2.8, "legendary_hunter_rifle": 2.6}

HAND = dict(volume=-9, pitch=0.03, size=4, range=30, voices=2, priority=5, quality=2)

for id, gun in GUNS.items():
    p = "weapon." + id
    quiet = gun.level < -15
    add(p + ".shot", lambda rng, take, g=gun: shot(rng, take, g), takes=4, level=gun.level, volume=-6 if quiet else 0, pitch=0.02, size=14 if quiet else 60,
        range=90 if quiet else 900, voices=4, priority=9, quality=4, bus="World")
    add(p + ".action", lambda rng, take, g=gun: action(rng, g), takes=2, level=-18, **HAND)
    add(p + ".insert", lambda rng, take, g=gun: round_in(rng, g.size, g.wood), takes=3, level=-20, **HAND)
    add(p + ".raise", lambda rng, take, g=gun: raising(rng, g), takes=2, level=-23, **HAND)
    add(p + ".empty", lambda rng, take, g=gun: dry_fire(rng, g), takes=1, level=-22, **HAND)
    if id in TIMES:
        add(p + ".reload", lambda rng, take, g=gun, s=TIMES[id]: reload(rng, g, s), takes=1, level=-18, **HAND)

# Rifles of other hunters, heard from a distance and from the wrong side.
add("npc.shot", lambda rng, take: shelf(butter(firearm(rng, take, Gun(1.0, 58, 1.2, 0.4, 0.35, 0.7)), 3800, "low", 1), 1200, -3), takes=3, level=-13, volume=0, pitch=0.05, size=45, range=900, voices=4, priority=7, bus="World")


# --- What the bullet does -------------------------------------------------------------------------

def impact(rng, take, kind):
    n = samples(0.5)
    knock = decay(n, 0.05)
    if kind == "dirt":
        return mix((modes(n, [86, 150], [0.09, 0.06], [1, 0.5], rng, 0.05), 0, 1.0), (butter(white(rng, n), [200, 2400], "band", 1) * knock, 0, 0.9), (scatter(rng, n, curve([(0, 1800), (0.5, 250), (1, 0)], n), [tick(rng, 0.006, 700, 5000, 0.006) for _ in range(5)], 2.5), 0.02, 1.0))
    if kind == "rock":
        f = rng.uniform(1900, 2900)
        m = samples(0.55)
        whistle = svf(white(rng, m), pitch([(0, 3900), (1, 1500)], m), 22, "band") * curve([(0, 0), (0.1, 1), (1, 0)], m)
        return mix((modes(n, [f, f * 1.37, f * 2.2], [0.03, 0.025, 0.02], [1, 0.8, 0.6], rng, 0.03), 0, 1.1), (butter(white(rng, n) * decay(n, 0.012), 1500, "high"), 0, 1.4), (scatter(rng, n, curve([(0, 700), (1, 0)], n), [tick(rng, 0.005, 2000, 9000, 0.005) for _ in range(5)], 2), 0.02, 0.7), (whistle, 0.03, 0.5 if take % 2 else 0.15))
    if kind == "wood":
        f = rng.uniform(210, 290)
        return mix((modes(n, [f, f * 2.1, f * 3.4, f * 5.6], [0.06, 0.045, 0.03, 0.02], [1, 0.8, 0.5, 0.4], rng, 0.04), 0, 1.2), (butter(white(rng, n) * decay(n, 0.02), [800, 7000], "band", 1), 0, 1.0), (scatter(rng, n, curve([(0, 500), (0.4, 60), (1, 0)], n), [tick(rng, 0.008, 1000, 6000, 0.008) for _ in range(5)], 2), 0.02, 0.9))
    if kind == "water":
        from lib.dsp import drop
        burst = svf(white(rng, n), pitch([(0, 500), (0.1, 2200), (1, 900)], n), 0.7, "band") * curve([(0, 0), (0.04, 1), (0.3, 0.3), (1, 0)], n)
        return mix((burst, 0, 1.0), *[(drop(rng, rng.uniform(300, 1400), rng.uniform(0.02, 0.06), 0.6, 0.1), rng.uniform(0.02, 0.35), rng.uniform(0.2, 0.6)) for _ in range(14)])
    if kind == "leaves":
        return mix((scatter(rng, n, curve([(0, 2400), (0.3, 700), (1, 0)], n), [tick(rng, 0.005, 1500, 9000, 0.004) for _ in range(6)], 2.5), 0, 1.5), (svf(white(rng, n), 2600, 0.8, "band") * decay(n, 0.12), 0, 0.5))
    # Hide: a dull slap with no wetness, this game shows no gore.
    return mix((modes(n, [112, 205, 340], [0.07, 0.05, 0.03], [1, 0.7, 0.3], rng, 0.05), 0, 1.3), (butter(white(rng, n) * decay(n, 0.03), [300, 2200], "band", 1), 0, 1.0), (svf(white(rng, n), 900, 0.8, "band") * decay(n, 0.06), 0.004, 0.4))


for kind in ["dirt", "rock", "wood", "water", "hide", "leaves"]:
    add("weapon.impact." + kind, lambda rng, take, k=kind: impact(rng, take, k), takes=4, level=-19, volume=-4, pitch=0.07, size=12, range=130, voices=4, priority=4, quality=2, bus="World")
add("weapon.dart_hit", lambda rng, take: mix((impact(rng, take, "hide")[: samples(0.2)], 0, 0.7), (clack(rng, 2600, 0.5, 0.1, 0.4, 0.1), 0, 0.3)), takes=3, level=-22, volume=-3, pitch=0.05, size=12, range=90, voices=2, priority=5, quality=2)
