"""The forest itself: beds that loop without a seam, single voices that the game scatters around the player, and weather.

Beds carry only what is everywhere at once (wind in the crowns, insects, far water). Birds, frogs and branches are single
sounds, so that they come from a direction and never repeat with the loop."""
import numpy as np

from lib.dsp import (SR, attack, butter, canyon_room, colored, curve, decay, drive, drop, fades, forest_room, in_room, loop, mix, modes, peak, pitch, place,
                     samples, scatter, shelf, stereo, svf, tick, unit, wander, white)
from lib.registry import add, sound

BED = dict(bus="Ambience", loop=True, priority=9, voices=1, quality=2.5)
ONE = dict(bus="Ambience", priority=1, voices=5, quality=2)


def sway(rng, n, rate, low=0.35):
    """Gusty level between low and 1."""
    x = wander(rng, n, rate)
    return low + (1 - low) / (1 + np.exp(-1.6 * x))


def crowns(rng, seconds, strength=0.5, pine=0.3):
    """Wind in old trees: a body of low noise, leaves that hiss when a gust passes. Called once per ear."""
    n = samples(seconds)
    gust = sway(rng, n, 0.16, 0.25) * (0.75 + 0.25 * sway(rng, n, 0.9, 0.3))
    body = svf(colored(rng, n, -4.5), 180 + 420 * gust * (0.5 + strength), 0.6) * gust
    leaves = svf(white(rng, n), 2300 + 1900 * gust, 0.55, "band") * gust ** 2.2
    needles = svf(white(rng, n), 900 + 500 * gust, 1.4, "band") * gust ** 1.6
    return 0.8 * body / np.std(body) + (0.35 + 0.5 * strength) * leaves / np.std(leaves) * 0.6 + pine * needles / np.std(needles) * 0.5


def litter(rng, n, rate):
    """Single leaves and twigs that fall or move."""
    return scatter(rng, n, rate, [tick(rng, 0.012, 1200, 7000, 0.009) for _ in range(5)], 4.0)


def cricket(rng, n, f, chirp_rate=2.6, pulses=3, pulse_rate=34.0, level=1.0):
    """Field cricket: groups of short pulses on one tone."""
    t = np.arange(n) / SR
    out = np.zeros(n)
    at = rng.uniform(0, 1 / chirp_rate)
    k = samples(0.016)
    shape = np.sin(np.pi * np.arange(k) / k) ** 1.5
    while at < n / SR - 0.2:
        for p in range(pulses):
            i = samples(at + p / pulse_rate)
            if i + k < n:
                out[i:i + k] += shape * (0.7 + 0.3 * p / pulses)
        at += 1 / chirp_rate * rng.uniform(0.93, 1.09) * (4.0 if rng.random() < 0.04 else 1.0)
    return out * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * level * (0.6 + 0.4 * sway(rng, n, 0.1))


def cicadas(rng, n, f=4600.0, rate=110.0):
    """A tree full of them: a band of noise with a fast flutter that swells and dies over many seconds."""
    t = np.arange(n) / SR
    x = svf(white(rng, n), f * (1 + 0.01 * wander(rng, n, 1)), 9, "band") + 0.6 * svf(white(rng, n), f * 1.46, 12, "band")
    x *= 0.55 + 0.45 * np.sin(2 * np.pi * rate * t * (1 + 0.002 * wander(rng, n, 2)))
    return x / np.std(x) * np.clip(wander(rng, n, 0.09) * 0.5 + 0.35, 0.02, 1.0) ** 1.4


def brook(rng, seconds, depth=0.5, bubbles=60.0, low=300.0):
    """Running water is a choir of bubbles over a soft rush."""
    n = samples(seconds)
    rush = svf(colored(rng, n, -2.5), low * (1 + 0.25 * wander(rng, n, 0.7)), 0.6) * (0.8 + 0.2 * sway(rng, n, 0.5))
    wash = svf(white(rng, n), 1500 * (1 + 0.2 * wander(rng, n, 1.1)), 0.7, "band")
    kernels = [drop(rng, f, rng.uniform(0.008, 0.03) * (900 / f) ** 0.4, rng.uniform(0.15, 0.6), 0.12) for f in np.geomspace(260, 2600, 22)]
    song = scatter(rng, n, bubbles * (0.6 + 0.4 * sway(rng, n, 0.8)), kernels, 2.4)
    return (0.5 + depth) * rush / np.std(rush) + 0.28 * wash / np.std(wash) + 0.75 * song / np.std(song)


def both(make, rng):
    return stereo(make(np.random.default_rng(rng.integers(1 << 31))), make(np.random.default_rng(rng.integers(1 << 31))))


def bed(seconds, seam=3.0):
    """Decorator for loops: two independent ears with a little of each other, and a seamless end."""
    def wrap(make):
        def run(rng, take):
            x = both(lambda r: make(r, seconds + seam), rng)
            m = 0.22
            x = np.stack([x[0] + m * x[1], x[1] + m * x[0]])
            # Rumble below the range of phones and most headphones only eats level.
            return loop(butter(x, 85, "high", 1), seam)
        return run
    return wrap


@bed(44)
def forest_day(rng, s):
    n = samples(s)
    return crowns(rng, s, 0.45, 0.25) + 0.5 * litter(rng, n, 5) + 0.16 * cicadas(rng, n) + 0.10 * cricket(rng, n, 5200, 1.7, 5, 42)


@bed(40)
def forest_night(rng, s):
    n = samples(s)
    x = 0.55 * crowns(rng, s, 0.25, 0.3) + 0.35 * litter(rng, n, 2)
    for f, c, p, g in [(3900, 2.4, 3, 0.34), (4350, 1.9, 4, 0.26), (4720, 2.9, 3, 0.18), (2750, 0.8, 9, 0.14)]:
        x = x + cricket(rng, n, f * rng.uniform(0.985, 1.015), c, p, rng.uniform(28, 38), g * rng.uniform(0.5, 1.2))
    return x


@bed(32)
def river(rng, s):
    return brook(rng, s, 1.1, 150, 260)


@bed(40)
def swamp(rng, s):
    n = samples(s)
    gurgle = scatter(rng, n, 2.2, [drop(rng, f, 0.06, rng.uniform(0.4, 1.4), 0.25) for f in np.geomspace(90, 420, 10)], 1.6)
    x = 0.4 * crowns(rng, s, 0.15, 0.1) + 0.9 * gurgle / (np.std(gurgle) + 1e-9) * 0.35 + 0.10 * cicadas(rng, n, 3600, 60)
    for f, c, g in [(3300, 3.2, 0.16), (5900, 1.3, 0.12)]:
        x = x + cricket(rng, n, f, c, 6, 46, g)
    return x


@bed(36)
def wind(rng, s):
    """Open height: no leaves, the air itself, with a tone that wanders along the edges of the rock."""
    n = samples(s)
    g = sway(rng, n, 0.13, 0.15) * (0.8 + 0.2 * sway(rng, n, 1.1))
    low = svf(colored(rng, n, -5), 110 + 380 * g, 0.7) * g
    edge = svf(white(rng, n), 420 + 380 * g + 40 * wander(rng, n, 0.8), 7, "band") * g ** 2.5
    return low / np.std(low) + 0.20 * edge / np.std(edge)


@bed(40)
def grassland(rng, s):
    n = samples(s)
    g = sway(rng, n, 0.15, 0.2)
    grass = svf(white(rng, n), 3400 + 1500 * g, 0.5, "band") * g ** 2
    low = svf(colored(rng, n, -4.5), 160 + 260 * g, 0.6) * g
    return 0.7 * low / np.std(low) + 0.35 * grass / np.std(grass) + 0.20 * cricket(rng, n, 4900, 2.2, 4, 40) + 0.10 * cicadas(rng, n, 5600, 130)


@bed(30)
def waterfall(rng, s):
    n = samples(s)
    roar = colored(rng, n, -3.2) * (0.9 + 0.1 * sway(rng, n, 1.5))
    mist = butter(white(rng, n), 2400, "high", 1) * (0.8 + 0.2 * sway(rng, n, 2.0))
    thump = svf(colored(rng, n, -6), 90, 1.2) * (0.6 + 0.4 * sway(rng, n, 3.5))
    return roar + 0.28 * mist / np.std(mist) + 0.45 * thump / np.std(thump) + 0.10 * brook(rng, s, 0.6, 320, 400)


@bed(36)
def camp(rng, s):
    """Camp fire, canvas that moves, and nothing else."""
    n = samples(s)
    snap = [tick(rng, 0.010, rng.uniform(900, 2600), 9000, rng.uniform(0.002, 0.008)) for _ in range(8)]
    fire = svf(colored(rng, n, -4), 320 + 120 * wander(rng, n, 2.5), 0.7) * (0.8 + 0.25 * wander(rng, n, 4))
    crackle = scatter(rng, n, 14 * sway(rng, n, 0.9, 0.1), snap, 3.0)
    canvas = svf(colored(rng, n, -3), 420, 1.2, "band") * np.clip(wander(rng, n, 0.35) - 0.7, 0, 2)
    return 0.45 * fire / np.std(fire) + 1.1 * crackle / (np.std(crackle) + 1e-9) * 0.5 + 0.25 * canvas / (np.std(canvas) + 1e-9) + 0.25 * crowns(rng, s, 0.3, 0.2)


@bed(36)
def cave(rng, s):
    n = samples(s)
    air = svf(colored(rng, n, -6), 120 + 30 * wander(rng, n, 0.3), 1.6) * (0.8 + 0.2 * sway(rng, n, 0.2))
    drips = scatter(rng, n, 0.9, [drop(rng, f, 0.03, 0.25, 0.14) for f in (620, 880, 1130, 1480, 1900)], 1.3)
    drips = in_room(drips, canyon_room(rng, 2.2), 0.9)[:n]
    return air / np.std(air) + 0.45 * drips / (np.std(drips) + 1e-9) * 0.5


@bed(34)
def lake(rng, s):
    n = samples(s)
    lap = svf(white(rng, n), 700 + 260 * wander(rng, n, 0.5), 0.9, "band") * np.clip(wander(rng, n, 0.42), 0, 3) ** 1.5
    return 0.5 * crowns(rng, s, 0.2, 0.15) + 0.55 * lap / (np.std(lap) + 1e-9) * 0.6 + 0.16 * brook(rng, s, 0.3, 26, 260)


for name, make, level, volume in [("forest_day", forest_day, -26, -5), ("forest_night", forest_night, -28, -5), ("river", river, -24, -5), ("swamp", swamp, -28, -4), ("wind", wind, -24, -6),
                                  ("grassland", grassland, -27, -5), ("waterfall", waterfall, -20, -3), ("camp", camp, -28, -4), ("cave", cave, -28, -2), ("lake", lake, -28, -4)]:
    add("amb." + name, make, level=level, volume=volume, **BED)


# --- Weather --------------------------------------------------------------------------------------

@bed(30)
def rain_light(rng, s):
    """Drops on leaves: every one can almost be heard."""
    n = samples(s)
    pat = [tick(rng, 0.008, rng.uniform(900, 3200), rng.uniform(5000, 11000), rng.uniform(0.0015, 0.005)) for _ in range(12)]
    near = scatter(rng, n, 170 * sway(rng, n, 0.4, 0.5), pat, 2.2)
    plip = scatter(rng, n, 9, [drop(rng, f, 0.012, 0.3, 0.06) for f in np.geomspace(900, 3800, 9)], 2.0)
    haze = shelf(colored(rng, n, -1.5), 5000, -6) * (0.85 + 0.15 * sway(rng, n, 0.3))
    return near / np.std(near) * 0.75 + 0.18 * plip / np.std(plip) + 0.45 * haze


@bed(30)
def rain_heavy(rng, s):
    n = samples(s)
    pat = [tick(rng, 0.010, rng.uniform(500, 2400), rng.uniform(4000, 9000), rng.uniform(0.002, 0.007)) for _ in range(12)]
    near = scatter(rng, n, 1500 * sway(rng, n, 0.5, 0.6), pat, 2.6)
    sheet = shelf(colored(rng, n, -2.2), 6000, -4) * (0.8 + 0.2 * sway(rng, n, 0.35))
    rumble = svf(colored(rng, n, -5), 220, 0.7)
    runnels = brook(rng, s, 0.5, 70, 300)
    return 0.55 * near / np.std(near) + sheet + 0.3 * rumble / np.std(rumble) + 0.16 * runnels


add("weather.rain_light", rain_light, level=-27, volume=-4, **BED)
add("weather.rain_heavy", rain_heavy, level=-21, volume=-3, **BED)


def thunder(rng, take, far=False):
    """The lightning channel is kilometres long: its parts arrive one after the other, the near ones sharp."""
    s = rng.uniform(6.5, 8.5) if far else rng.uniform(5.0, 6.5)
    n = samples(s)
    out = np.zeros(n)
    strokes = rng.integers(14, 22)
    start = 0.1 if not far else 0.5
    for i in range(strokes):
        at = start + rng.exponential(0.35 if not far else 0.7)
        if at > s - 1.5:
            continue
        m = samples(rng.uniform(0.7, 1.6))
        age = at / s
        cut = (2600 if not far else 260) * np.exp(-2.4 * age) + 70
        clap = svf(colored(rng, m, -4), cut * (0.4 + 0.6 * decay(m, 0.8)) + 40, 0.7) * decay(m, rng.uniform(0.5, 1.3)) * attack(m, 0.004 if not far else 0.12)
        place(out, clap / (np.std(clap) + 1e-9), at, rng.uniform(0.3, 1.0) * np.exp(-1.6 * age))
    if not far:
        m = samples(0.5)
        crack = butter(white(rng, m), 900, "high", 1) * decay(m, 0.28) + scatter(rng, m, curve([(0, 1800), (1, 0)], m), [tick(rng, 0.006, 700, 9000, 0.004) for _ in range(5)], 1.2)
        place(out, crack, 0.08, 1.5)
    roll = svf(colored(rng, n, -6), 90 + 60 * sway(rng, n, 1.2), 0.7) * curve([(0, 0), (0.15, 1), (0.6, 0.5), (1, 0)], n) * (0.6 + 0.4 * sway(rng, n, 2.2))
    return fades(drive(out + 1.1 * roll / np.std(roll), 1.5), 0.0, 1.2)


add("weather.thunder", lambda rng, take: thunder(rng, take), takes=3, level=-13, volume=0, pitch=0.06, bus="Ambience", size=900, range=6000, voices=2, priority=8, quality=3)
add("weather.thunder_far", lambda rng, take: thunder(rng, take, True), takes=3, level=-20, volume=-3, pitch=0.06, bus="Ambience", size=2500, range=9000, voices=2, priority=7, quality=2)


@sound("weather.gust", takes=4, level=-24, volume=-6, pitch=0.08, size=30, range=200, **ONE)
def gust(rng, take):
    s = rng.uniform(3.0, 4.6)
    n = samples(s)
    g = curve([(0, 0), (0.35, 0.8), (0.5, 1), (0.7, 0.6), (1, 0)], n) * (0.8 + 0.2 * wander(rng, n, 3))
    g = np.maximum(g, 0.0)
    return svf(colored(rng, n, -4), 200 + 700 * g, 0.7) * g + 0.5 * svf(white(rng, n), 2000 + 2600 * g, 0.6, "band") * g ** 2.2 + 0.6 * scatter(rng, n, 200 * g ** 2, [tick(rng, 0.010, 1500, 8000, 0.006) for _ in range(5)], 3)


# --- Single voices --------------------------------------------------------------------------------

def whistle(rng, points, seconds, amp=((0, 0), (0.12, 1), (0.8, 0.8), (1, 0)), second=0.12, air=0.03, warble=(0.0, 0.0)):
    """Bird tone: nearly a sine that slides, with a weak octave and some breath."""
    n = samples(seconds)
    t = np.arange(n) / SR
    f = pitch(points, n) * (1 + warble[1] * np.sin(2 * np.pi * warble[0] * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + second * np.sin(2 * ph) + air * svf(white(rng, n), f, 6, "band") * 4) * curve(amp, n)


def bird(rng, take):
    """Ten callers of a forest without songbirds as we know them: more whistles, creaks and knocks than melodies."""
    b = rng.uniform(0.9, 1.12)
    out = np.zeros(samples(3.2))
    if take == 0:                                   # two slow notes, the second lower
        place(out, whistle(rng, [(0, 2100 * b), (1, 2250 * b)], 0.42), 0, 1)
        place(out, whistle(rng, [(0, 1750 * b), (1, 1640 * b)], 0.6), 0.55, 0.9)
    elif take == 1:                                 # accelerating chirps
        at = 0.0
        gap = 0.26
        for i in range(9):
            place(out, whistle(rng, [(0, 3900 * b), (0.4, 3100 * b), (1, 2500 * b)], 0.08), at, 0.5 + 0.06 * i)
            at += gap
            gap *= 0.84
    elif take == 2:                                 # trill
        place(out, whistle(rng, [(0, 2900 * b), (1, 2600 * b)], 1.1, ((0, 0), (0.3, 1), (0.8, 0.8), (1, 0)), warble=(23, 0.07)), 0, 1)
    elif take == 3:                                 # rising question
        for i in range(3):
            place(out, whistle(rng, [(0, 1500 * b), (0.5, 1700 * b), (1, 2600 * b)], 0.28), 0.5 * i, 0.9)
    elif take == 4:                                 # creak like a dry hinge
        n = samples(0.5)
        ph = np.cumsum(pitch([(0, 70), (0.5, 120), (1, 84)], n)) / SR
        place(out, svf((ph % 1.0 < 0.1) * 1.0 - 0.1, pitch([(0, 1500), (1, 2300)], n), 5, "band") * curve([(0, 0), (0.3, 1), (1, 0)], n) * 4, 0, 1)
        place(out, whistle(rng, [(0, 2500 * b), (1, 1900 * b)], 0.22), 0.55, 0.5)
    elif take == 5:                                 # woodpecker
        rate = rng.uniform(15, 19)
        for i in range(13):
            k = modes(samples(0.05), [980 * b, 1750 * b, 2900 * b], [0.016, 0.011, 0.007], [1, 0.7, 0.4], rng, 0.01)
            place(out, k, i / rate, 1.0 - 0.055 * i)
    elif take == 6:                                 # glassy double tones
        for i in range(4):
            f = 3300 * b * (1.0 if i % 2 == 0 else 0.84)
            place(out, whistle(rng, [(0, f), (1, f * 0.99)], 0.16, second=0.3) + whistle(rng, [(0, f * 1.26), (1, f * 1.26)], 0.16) * 0.5, 0.24 * i, 0.8)
    elif take == 7:                                 # deep pigeon-like coo
        for i, d in enumerate([0.22, 0.5, 0.26]):
            place(out, whistle(rng, [(0, 430 * b), (0.4, 520 * b), (1, 440 * b)], d, second=0.25, air=0.10), [0, 0.3, 0.9][i], 1.0)
    elif take == 8:                                 # falling laughter
        for i in range(7):
            f = 2800 * b * 0.93 ** i
            place(out, whistle(rng, [(0, f), (0.5, f * 1.12), (1, f * 0.9)], 0.13, second=0.25), 0.155 * i, 1.0 - 0.07 * i)
    else:                                           # harsh alarm
        for i in range(4):
            n = samples(0.13)
            x = svf(white(rng, n), pitch([(0, 2600), (1, 1900)], n), 3, "band") * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 120 * np.arange(n) / SR))) * curve([(0, 0), (0.2, 1), (1, 0)], n)
            place(out, x * 3, 0.19 * i, 1.0)
    last = np.nonzero(np.abs(out) > 1e-3)[0][-1]
    return in_room(out[: last + 1], forest_room(rng, 1.5, 1.2, 20, 0.5), 0.5, 1.2)


add("amb.bird", bird, takes=10, level=-25, volume=-8, pitch=0.10, size=22, range=170, **ONE)
add("amb.insect", lambda rng, take: fades(cricket(rng, samples(1.6), 3800 + 420 * take, 2.4, 3 + take, 33) if take < 3 else cicadas(rng, samples(2.4), 4300, 95) * curve([(0, 0), (0.4, 1), (1, 0)], samples(2.4)), 0.05, 0.3),
    takes=4, level=-32, volume=-9, pitch=0.06, size=6, range=45, **ONE)


@sound("amb.frog", takes=4, level=-25, volume=-7, pitch=0.12, size=12, range=90, **ONE)
def frog(rng, take):
    out = np.zeros(samples(1.6))
    if take == 3:                                   # a ringing peeper
        for i in range(3):
            place(out, whistle(rng, [(0, 2300), (1, 2750)], 0.11), 0.28 * i, 1)
    else:
        f = [95, 140, 68][take]
        for i in range([2, 4, 1][take]):
            n = samples([0.34, 0.16, 0.7][take])
            ph = np.cumsum(pitch([(0, f * 0.8), (0.5, f), (1, f * 0.85)], n)) / SR
            pulse = (ph % 1.0 < 0.12) * 1.0
            x = svf(pulse - 0.12, 620 + 180 * take, 5, "band") + 0.6 * svf(pulse - 0.12, 1500, 6, "band")
            place(out, x * curve([(0, 0), (0.3, 1), (1, 0)], n) * 3, i * [0.5, 0.27, 0][take], 1)
    return in_room(out, forest_room(rng, 1.0, 0.8, 12, 0.3), 0.3, 0.5)


@sound("amb.owl", takes=3, level=-24, volume=-7, pitch=0.06, size=26, range=220, **ONE)
def owl(rng, take):
    """Something with large eyes calls at night."""
    notes = [[(0, 0.35), (0.62, 0.16), (0.86, 0.16), (1.12, 0.55)], [(0, 0.5), (0.75, 0.7)], [(0, 0.22), (0.3, 0.22), (0.6, 0.22), (0.95, 0.8)]][take]
    f = [365, 310, 420][take]
    parts = [(whistle(rng, [(0, f * 0.94), (0.3, f), (1, f * 0.9)], d, ((0, 0), (0.25, 1), (0.7, 0.8), (1, 0)), 0.2, 0.10, (5.5, 0.006)), at, 1.0) for at, d in notes]
    return in_room(mix(*parts), forest_room(rng, 2.0, 1.7, 24, 0.2), 0.55, 1.6)


@sound("amb.branch", takes=5, level=-22, volume=-7, pitch=0.10, size=14, range=110, **ONE)
def branch(rng, take):
    """Something stepped on dry wood, or an old tree gave up a branch."""
    out = np.zeros(samples(1.1))
    for i in range(rng.integers(1, 4)):
        f = rng.uniform(420, 900)
        k = modes(samples(0.12), [f, f * 1.7, f * 2.9, f * 4.3], [0.03, 0.022, 0.015, 0.010], [1, 0.9, 0.7, 0.5], rng, 0.05) + 1.2 * tick(rng, 0.12, 900, 8000, 0.012)
        place(out, k, rng.uniform(0, 0.22) * i, 1.0 * 0.6 ** i)
    place(out, scatter(rng, samples(0.8), curve([(0, 240), (1, 0)], samples(0.8)), [tick(rng, 0.008, 1000, 7000, 0.006) for _ in range(4)], 2.5), 0.05, 0.9)
    return in_room(out, forest_room(rng, 1.4, 1.1, 24, 0.5), 0.45, 0.8)
