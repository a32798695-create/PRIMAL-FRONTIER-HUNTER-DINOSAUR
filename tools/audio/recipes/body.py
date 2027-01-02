"""The hunter's own body and equipment, other people, and the sounds that all dinosaurs share."""
import numpy as np

from lib.dsp import (SR, attack, butter, colored, curve, decay, drive, drop, fades, forest_room, formants, glottis, in_room, mix, modes, pitch, place, samples, scatter, svf, tick, wander, white)
from lib.registry import add, sound
from lib.throat import footfall, hiss, jaws, sigh, voice
from .interface import brass, marimba, paper, wood
from .steps import crush, rub, thud
from .weapons import clack, cloth

ME = dict(size=5, range=30, voices=2, priority=5, quality=2)


def breath(rng, seconds, inward, strength=0.5):
    """Human breath: open vowel resonances over noise; in is higher and thinner than out."""
    n = samples(seconds)
    bands = [(620, 200, 0.7), (1500, 420, 1.0), (2900, 700, 0.7)] if inward else [(480, 180, 1.0), (1150, 350, 0.9), (2500, 700, 0.4)]
    x = formants(colored(rng, n, -1.5), bands)
    return x / np.std(x) * curve([(0, 0), (0.35, 1), (0.7, 0.7), (1, 0)], n) * strength


def man(rng, seconds, f0, vowel=(620, 1150, 2500), amp=((0, 0), (0.08, 1), (0.6, 0.6), (1, 0)), push=0.5):
    """Short voiced sound of a person: grunt, call."""
    n = samples(seconds)
    f = pitch(f0, n) * (1 + 0.02 * wander(rng, n, 9))
    src, flow = glottis(rng, f, 0.1 * push, 0.02, 0.06, 0.42, 0.68)
    src = src + 0.5 * push * white(rng, n) * (0.2 + flow)
    bands = [(vowel[0], 110, 1.0), (vowel[1], 140, 0.7), (vowel[2], 220, 0.35), (3500, 320, 0.2)]
    return drive(formants(src, bands) * curve(amp, n), 1.3 + push)


@sound("player.land", takes=3, level=-20, volume=-3, pitch=0.05, **ME)
def land(rng, take):
    return mix((thud(rng, 66, 0.16, 0.35), 0, 1.3), (crush(rng, 0.25, 1400, 700, 5200, 0.006, 2.4), 0.005, 1.2), (cloth(rng, 0.28), 0.02, 0.5), (man(rng, 0.13, [(0, 120), (1, 92)]), 0.03, 0.10))


@sound("player.jump", takes=3, level=-25, volume=-5, pitch=0.05, **ME)
def jump(rng, take):
    return mix((cloth(rng, 0.25), 0, 0.9), (rub(rng, 0.12, 1700, 0.7), 0, 0.5), (breath(rng, 0.2, False, 0.35), 0.03, 0.7))


@sound("player.crouch", takes=3, level=-28, volume=-5, pitch=0.06, **ME)
def crouch(rng, take):
    return mix((cloth(rng, 0.38), 0, 1.0), (clack(rng, 1900, 0.6, 0.2, 0.3, 0.08), 0.18, 0.08), (crush(rng, 0.2, 500, 900, 5000, 0.005, 3), 0.16, 0.4))


@sound("player.hurt", takes=4, level=-19, volume=-2, pitch=0.05, **ME)
def hurt(rng, take):
    f = 128 + 12 * take
    return mix((man(rng, 0.30, [(0, f), (0.2, f * 1.45), (1, f * 0.8)], push=0.9), 0, 1.0), (breath(rng, 0.35, True, 0.4), 0.30, 0.35), (thud(rng, 90, 0.07), 0, 0.8))


@sound("player.breath_run", takes=3, level=-30, volume=-6, pitch=0.05, **ME)
def breath_run(rng, take):
    return mix((breath(rng, 0.42, True, 0.6), 0, 1.0), (breath(rng, 0.55, False, 0.8), 0.46, 1.0))


@sound("player.breath_hold", takes=2, level=-30, volume=-5, pitch=0.03, **ME)
def breath_hold(rng, take):
    return breath(rng, 0.8, take == 0, 0.7)


@sound("player.heartbeat", takes=2, level=-20, volume=-3, pitch=0.02, **ME)
def heartbeat(rng, take):
    def beat(f, t):
        n = samples(0.26)
        x = np.sin(2 * np.pi * np.cumsum(pitch([(0, f * 1.7), (0.2, f), (1, f * 0.8)], n)) / SR) * decay(n, t) * attack(n, 0.008)
        # The second partial makes it audible on a phone.
        return drive(x, 2.4) + 0.22 * np.sin(2 * np.pi * f * 3.1 * np.arange(n) / SR) * decay(n, t * 0.5) * attack(n, 0.008)
    return mix((beat(52, 0.16), 0, 1.0), (beat(64, 0.12), 0.27 + 0.02 * take, 0.7))


@sound("player.swim", takes=4, level=-24, volume=-4, pitch=0.08, **ME)
def swim(rng, take):
    n = samples(0.9)
    sweep = svf(white(rng, n), pitch([(0, 420), (0.4, 1500), (1, 520)], n), 0.8, "band") * curve([(0, 0), (0.35, 1), (1, 0)], n)
    return mix((sweep, 0, 1.0), *[(drop(rng, rng.uniform(260, 1300), rng.uniform(0.02, 0.06), rng.uniform(0.3, 0.9), 0.1), rng.uniform(0.1, 0.8), rng.uniform(0.1, 0.5)) for _ in range(18)])


@sound("player.binoculars", takes=2, level=-28, volume=-5, pitch=0.04, **ME)
def binoculars(rng, take):
    return mix((cloth(rng, 0.25), 0, 0.9), (wood(rng, 900, 0.03, 0.08, 0.6), 0.17, 0.5), (brass(rng, 3100, 0.05, 0.1), 0.18, 0.08))


@sound("player.trophy", takes=1, level=-18, volume=-2, **ME)
def trophy(rng, take):
    """Notebook, pencil, stamp: the find is recorded."""
    scratch = np.zeros(samples(0.6))
    for i in range(4):
        place(scratch, rub(rng, 0.11, 3600 + 300 * i, 1.0), 0.13 * i, 1.0)
    return mix((paper(rng, 0.45), 0, 0.8), (scratch, 0.35, 0.6), (modes(samples(0.3), [110, 196, 340], [0.15, 0.08, 0.05], [1, 0.6, 0.3], rng, 0.01), 0.95, 1.2), (wood(rng, 300, 0.05, 0.14, 0.5), 0.95, 0.6),
               (marimba(rng, 440, 0.9, 1.2), 1.0, 0.4), (marimba(rng, 659.3, 0.9, 1.2), 1.1, 0.35))


@sound("player.flashlight", takes=2, level=-27, volume=-5, pitch=0.03, **ME)
def flashlight(rng, take):
    return mix((clack(rng, 2500, 0.5, 0.3, 0.4, 0.08), 0, 0.7), (clack(rng, 1700, 0.5, 0.4, 0.4, 0.08), 0.03, 1.0))


# --- People ---------------------------------------------------------------------------------------

def call_out(rng, notes, push):
    """Wordless shout: pitch and vowels of speech, no language."""
    vowels = {"a": (760, 1250, 2550), "e": (480, 1900, 2600), "o": (480, 860, 2450), "i": (310, 2150, 2950), "u": (350, 760, 2350)}
    out, at = [], 0.0
    for v, seconds, f in notes:
        out.append((man(rng, seconds, [(0, f * 0.9), (0.3, f), (1, f * 0.84)], vowels[v], ((0, 0), (0.12, 1), (0.75, 0.8), (1, 0)), push), at, 1.0))
        at += seconds * 0.92
    return in_room(mix(*out), forest_room(rng, 1.2, 1.0, 20, 0.4), 0.3, 0.8)


FOLK = dict(pitch=0.10, voices=3, quality=2, bus="World")
add("npc.greet", lambda rng, take: call_out(rng, [[("e", 0.16, 132), ("o", 0.30, 118)], [("o", 0.18, 190), ("a", 0.28, 212)], [("a", 0.14, 122), ("o", 0.2, 140), ("i", 0.24, 120)]][take], 0.25), takes=3, level=-22, volume=-5, size=5, range=40, priority=4, **FOLK)
add("npc.alert", lambda rng, take: call_out(rng, [[("e", 0.22, 210), ("i", 0.34, 262)], [("a", 0.34, 245)], [("o", 0.16, 200), ("e", 0.18, 240), ("a", 0.4, 268)]][take], 0.7), takes=3, level=-18, volume=-2, size=14, range=140, priority=6, **FOLK)
add("npc.shout", lambda rng, take: call_out(rng, [[("a", 0.5, 285)], [("e", 0.2, 250), ("a", 0.5, 300)], [("o", 0.26, 240), ("o", 0.46, 276)]][take], 1.0), takes=3, level=-16, volume=0, size=20, range=200, priority=6, **FOLK)
add("npc.hurt", lambda rng, take: call_out(rng, [[("a", 0.32, 230)], [("o", 0.38, 200)], [("e", 0.28, 250)]][take], 1.0), takes=3, level=-18, volume=-2, size=10, range=90, priority=5, **FOLK)


# --- Shared by all dinosaurs ----------------------------------------------------------------------

BEAST = dict(pitch=0.07, voices=4, quality=3, bus="World")


def add_beast(name, make, takes, level, volume, size, reach, priority=5):
    add("dino.common." + name, make, takes=takes, level=level, volume=volume, size=size, range=reach, priority=priority, **BEAST)


def whoosh(rng, seconds, low, high, peak_at=0.6):
    n = samples(seconds)
    shape = curve([(0, 0), (peak_at, 1), (min(peak_at + 0.18, 0.98), 0.25), (1, 0)], n)
    return svf(colored(rng, n, -3), pitch([(0, low), (peak_at, high), (1, low)], n), 0.9, "band") * np.maximum(shape, 0) ** 1.5


def chew(rng, take):
    """Plants and bark between large teeth."""
    parts = []
    at = 0.0
    for i in range(3):
        parts += [(jaws(rng, 2.0), at, 0.5), (crush(rng, 0.28, 1100, 600, 4800, 0.009, 2.2), at + 0.01, 1.8), (rub(rng, 0.3, 700, 0.9), at, 0.6)]
        at += rng.uniform(0.42, 0.55)
    return mix(*parts)


def gulp(rng, take):
    parts = []
    at = 0.0
    for i in range(3):
        n = samples(0.3)
        suck = svf(white(rng, n), pitch([(0, 500), (0.6, 1300), (1, 600)], n), 1.6, "band") * curve([(0, 0), (0.5, 1), (1, 0)], n)
        parts += [(suck, at, 0.8)] + [(drop(rng, rng.uniform(180, 700), rng.uniform(0.03, 0.07), rng.uniform(0.4, 1.2), 0.14), at + rng.uniform(0.1, 0.4), rng.uniform(0.3, 0.9)) for _ in range(8)]
        at += rng.uniform(0.5, 0.62)
    return mix(*parts)


def splash(rng, take):
    n = samples(1.3)
    burst = svf(white(rng, n), pitch([(0, 300), (0.08, 1900), (1, 700)], n), 0.6, "band") * curve([(0, 0), (0.04, 1), (0.25, 0.4), (1, 0)], n)
    spray = crush(rng, 1.2, 1600, 1800, 9000, 0.004, 2.5, ((0, 0), (0.15, 1), (1, 0)))
    return mix((burst, 0, 1.2), (spray, 0.05, 1.0), (thud(rng, 58, 0.25, 0.6), 0, 1.2), *[(drop(rng, rng.uniform(200, 1100), rng.uniform(0.03, 0.08), 0.6, 0.16), rng.uniform(0.1, 1.0), rng.uniform(0.2, 0.6)) for _ in range(26)])


add_beast("bite", lambda rng, take: mix((whoosh(rng, 0.12, 500, 1600), 0, 0.6), (jaws(rng, 1.6 + 0.5 * take), 0.09, 1.2), (crush(rng, 0.14, 500, 500, 3200, 0.010, 1.6), 0.10, 1.0), (thud(rng, 110, 0.06), 0.09, 0.8)), 3, -18, -3, 14, 120, 6)
add_beast("stomp", lambda rng, take: in_room(mix((footfall(rng, 30000, 0), 0, 1.0), (thud(rng, 34, 0.7, 1.4), 0, 1.6), (crush(rng, 1.0, 900, 300, 3400, 0.014, 2.2, ((0, 0.3), (0.08, 1), (0.4, 0.3), (1, 0))), 0.02, 1.4)), forest_room(rng, 1.6, 1.2), 0.3, 0.8), 3, -12, 0, 30, 260, 7)
add_beast("eat", chew, 3, -23, -5, 8, 55, 2)
add_beast("drink", gulp, 3, -24, -5, 8, 55, 2)
add_beast("splash", splash, 3, -18, -2, 18, 160, 4)
add_beast("leap", lambda rng, take: mix((whoosh(rng, 0.45, 260, 1100, 0.35), 0, 1.2), (crush(rng, 0.25, 1300, 700, 5600, 0.006, 2.5), 0, 0.9), (thud(rng, 80, 0.10), 0, 0.7)), 3, -20, -3, 12, 90, 4)
add_beast("tail_hit", lambda rng, take: mix((whoosh(rng, 0.34, 160, 900, 0.8), 0, 1.4), (thud(rng, 62, 0.22, 0.45), 0.27, 1.6), (crush(rng, 0.3, 900, 600, 5000, 0.008, 2), 0.27, 1.1), (jaws(rng, 3.0), 0.27, 0.6)), 3, -16, -1, 20, 170, 6)
add_beast("venom", lambda rng, take: mix((hiss(rng, 0.45, [(1900, 1000, 1.0), (4600, 2200, 1.0)], ((0, 0), (0.05, 1), (0.4, 0.4), (1, 0)), slope=0.0), 0, 1.0), *[(drop(rng, rng.uniform(500, 1800), 0.03, 0.6, 0.08), rng.uniform(0.15, 0.6), rng.uniform(0.1, 0.4)) for _ in range(12)]), 3, -20, -3, 14, 110, 5)
add_beast("charge_hit", lambda rng, take: in_room(mix((thud(rng, 48, 0.4, 0.8), 0, 1.8), (jaws(rng, 4.0), 0, 1.1), (crush(rng, 0.5, 900, 400, 4200, 0.012, 1.8), 0.01, 1.2), (clack(rng, 240, 2.5, 1.2, 1.5, 0.3), 0, 0.4)), forest_room(rng, 1.4, 1.1), 0.3, 0.6), 3, -13, 0, 26, 220, 7)
