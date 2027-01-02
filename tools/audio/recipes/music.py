"""Six pieces. All of them live in D, so that they can follow each other; the menu theme returns in the unlocking piece.
Written out by hand: chords, tunes and drum figures are notes, chance only decides small variations."""
import numpy as np

from lib.dsp import SR, curve, samples, svf, white
from lib.music import Desk, block, breath_of_wood, choir, deep, frame, glass, hz, line, pluck, rattle, strings, taiko
from lib.registry import sound

MUSIC = dict(bus="Music", priority=9, voices=1, quality=3.0)

# The tune of the game: eight bars over Dm Bb F C Dm Gm Bb A.
TUNE = [(0, 2, "A4", .75), (2, 1, "D5", .8), (3, 1, "E5", .85), (4, 1.5, "F5", .95), (5.5, .5, "E5", .8), (6, 2, "D5", .8), (8, 1.5, "C5", .8), (9.5, .5, "D5", .75), (10, 2, "A4", .7), (12, 1, "G4", .7), (13, 1, "A4", .75), (14, 1.7, "C5", .8),
        (16, 2, "A4", .8), (18, 1, "D5", .85), (19, 1, "E5", .9), (20, 1.5, "G5", 1.0), (21.5, .5, "F5", .85), (22, 2, "D5", .85), (24, 1, "F5", .9), (25, 1, "E5", .85), (26, 1, "D5", .8), (27, 1, "C5", .8), (28, 1, "D5", .8), (29, 2.8, "C#5", .75)]
CHORDS_A = [["D3", "A3", "D4", "F4"], ["Bb2", "F3", "D4", "F4"], ["F2", "C4", "F4", "A4"], ["C3", "G3", "C4", "E4"], ["D3", "A3", "D4", "F4"], ["G2", "Bb3", "D4", "G4"], ["Bb2", "F3", "Bb3", "D4"], ["A2", "E3", "A3", "D4"]]
ROOTS_A = ["D2", "Bb1", "F1", "C2", "D2", "G1", "Bb1", "A1"]
TUNE_B = [(0, 3, "C4", .8), (3, 1, "A3", .7), (4, 2, "G3", .75), (6, 2, "C4", .8), (8, 1.5, "Bb3", .85), (9.5, .5, "A3", .7), (10, 2, "G3", .75), (12, 3, "A3", .8), (15, 1, "D4", .85),
          (16, 3, "F4", 1.0), (19, 1, "D4", .8), (20, 2, "C4", .85), (22, 2, "A3", .75), (24, 1, "Bb3", .8), (25, 1, "C4", .85), (26, 2, "D4", .95), (28, 2, "E4", .95), (30, 1.8, "C#4", .8)]
CHORDS_B = [["F2", "C3", "A3", "C4"], ["C3", "G3", "C4", "E4"], ["G2", "D3", "Bb3", "D4"], ["D3", "A3", "D4", "F4"], ["Bb2", "F3", "Bb3", "D4"], ["F2", "C3", "A3", "C4"], ["G2", "D3", "Bb3", "D4"], ["A2", "E3", "A3", "C#4"]]
ROOTS_B = ["F1", "C2", "G1", "D2", "Bb1", "F1", "G1", "A1"]


def split(notes):
    """Phrases of four bars: the player breathes in between."""
    return [[x for x in notes if x[0] < 16], [x for x in notes if x[0] >= 16]]


def shift(notes, beats, octave=0, loud=1.0):
    names = []
    for a, d, p, v in notes:
        names.append((a + beats, d, p[:-1] + str(int(p[-1]) + octave), v * loud))
    return names


def arpeggio(rng, desk, stem, chord, at, figure, gain=0.7, kind="marimba", up=1):
    """One bar of eighths over a chord. figure: index of the chord tone or None."""
    for i, k in enumerate(figure):
        if k is None:
            continue
        f = hz(chord[k % len(chord)]) * 2 ** (up + k // len(chord))
        accent = 1.0 if i % 4 == 0 else 0.72
        desk.play(stem, pluck(rng, f, 0.3 + 0.3 * accent, kind), at + i * 0.5 + rng.normal(0, 0.008), gain * accent * rng.uniform(0.85, 1.1), rng.uniform(-0.35, 0.35))


@sound("music.menu", takes=1, level=-19, volume=-5, loop=True, **MUSIC)
def menu(rng, take):
    d = Desk(74, 128)
    d.stem("strings", -25, 0.45)
    d.stem("floor", -26, 0.12)
    d.stem("marimba", -27, 0.40)
    d.stem("flute", -22, 0.55, -0.12)
    d.stem("horn", -22.5, 0.60, 0.18)
    d.stem("choir", -27, 0.60)
    d.stem("drum", -25, 0.35)
    d.stem("hand", -32, 0.30, 0.25)
    d.stem("seed", -38, 0.25, -0.35)
    d.stem("air", -40, 0.6)
    figures = [[0, 2, 3, 2, 1, 2, 3, 2], [0, None, 3, 2, 1, None, 3, 4], [0, 2, 3, 5, 3, 2, 1, 2]]
    for part in range(4):
        chords, roots = (CHORDS_B, ROOTS_B) if part == 2 else (CHORDS_A, ROOTS_A)
        for bar in range(8):
            at = part * 32 + bar * 4
            d.play("strings", strings(rng, chords[bar], 4 * d.beat, [0.15, 0.25, 0.45, 0.55][part], 0.9, 1.6), at, [0.75, 0.85, 1.0, 1.1][part])
            d.play("floor", deep(rng, roots[bar], 4 * d.beat - 0.2, 0.25, 0.7), at, 1.0)
            arpeggio(rng, d, "marimba", chords[bar], at, figures[(bar + part) % 3] if part else figures[1], [0.75, 0.8, 0.65, 0.85][part])
            if part == 0:
                if bar % 4 == 0:
                    d.play("drum", taiko(rng, 55, 0.35, 1.6), at, 0.5)
                continue
            for b, g in [(0, 1.0), (1.5, 0.35), (2, 0.55), (3.5, 0.45)] if part > 1 else [(0, 0.8), (2.5, 0.35)]:
                d.play("drum", taiko(rng, 58 if b == 0 else 74, 0.4 + 0.5 * g, 1.1), at + b, g)
            for i in range(8):
                d.play("hand", frame(rng, 0.5, 165 if i % 2 else 140), at + i * 0.5 + rng.normal(0, 0.006), [0.9, 0.35, 0.5, 0.7, 0.35, 0.6, 0.5, 0.4][i] * rng.uniform(0.8, 1.1))
                if part > 1:
                    d.play("seed", rattle(rng, 0.14, 0.5), at + i * 0.5, 0.9 if i % 2 else 0.5)
        d.play("air", np.stack([breath_of_wood(rng, 3.0), breath_of_wood(rng, 3.0)]), (part + 1) * 32 - 3.2 / d.beat, 1.0)
    for phrase in split(TUNE):
        d.play("flute", line(rng, shift(phrase, 32), d.beat), 32 + phrase[0][0], 1.0)
        d.play("flute", line(rng, shift(phrase, 96), d.beat), 96 + phrase[0][0], 1.0)
        d.play("horn", line(rng, shift(phrase, 96, -1, 0.8), d.beat, "horn"), 96 + phrase[0][0], 0.7)
    for phrase in split(TUNE_B):
        d.play("horn", line(rng, shift(phrase, 64), d.beat, "horn"), 64 + phrase[0][0], 1.0)
    for bar in range(8):
        d.play("choir", choir(rng, CHORDS_A[bar][1:], 4 * d.beat, "o", 1.0, 1.8), 96 + bar * 4, 1.0)
        if bar >= 4:
            d.play("choir", choir(rng, CHORDS_B[bar][2:], 4 * d.beat, "u", 1.2, 1.8), 64 + bar * 4, 0.6)
    return d.mix(rng, 3.4, 0.5)


@sound("music.explore_day", takes=1, level=-22, volume=-7, loop=True, **MUSIC)
def explore_day(rng, take):
    """Light through leaves: much room, short calls of the flute, tongues of the kalimba."""
    d = Desk(62, 112)
    d.stem("strings", -25, 0.55)
    d.stem("floor", -30, 0.15)
    d.stem("kalimba", -25, 0.55)
    d.stem("flute", -24, 0.75, -0.25)
    d.stem("reed", -28, 0.75, 0.35)
    d.stem("wood", -37, 0.5, 0.3)
    d.stem("drum", -32, 0.5)
    chords = [(["F3", "C4", "E4", "G4"], "F1"), (["F3", "C4", "E4", "A4"], "F1"), (["G3", "B3", "D4", "A4"], "G1"), (["G3", "D4", "E4", "B4"], "G1"), (["D3", "A3", "E4", "F4"], "D2"), (["D3", "A3", "C4", "F4"], "D2"), (["A2", "E3", "C4", "G4"], "A1"),
              (["C3", "G3", "D4", "E4"], "C2"), (["Bb2", "F3", "C4", "D4"], "Bb1"), (["Bb2", "F3", "A3", "D4"], "Bb1"), (["F3", "A3", "C4", "G4"], "F1"), (["C3", "G3", "C4", "E4"], "C2"), (["D3", "A3", "D4", "G4"], "D2"), (["D3", "A3", "D4", "F#4"], "D2")]
    for i, (chord, root) in enumerate(chords):
        at = i * 8
        d.play("strings", strings(rng, chord, 8 * d.beat, 0.22 + 0.10 * np.sin(i), 2.6, 3.4, 3), at, 1.0)
        d.play("floor", deep(rng, root, 7 * d.beat, 1.5, 2.2), at, 0.8)
        for start, figure in [(rng.choice([0, 0.5]), [[0, 2, 3, None, 5], [3, 2, None, 1, 4], [0, 1, 3, 4, None, 3]][i % 3]), (4 + rng.choice([0, 0.5, 1.0]), [[4, 3, None, 2], [5, None, 3, 2], [2, 4, 3]][(i + 1) % 3])]:
            if rng.random() < 0.85:
                arpeggio(rng, d, "kalimba", chord, at + start, figure, 0.8, "kalimba")
        if i % 2 == 0:
            d.play("drum", taiko(rng, 62, 0.15, 1.5), at, 0.6)
        for _ in range(rng.integers(1, 4)):
            d.play("wood", block(rng, rng.choice([620, 780, 930])), at + rng.integers(0, 16) * 0.5, rng.uniform(0.4, 1.0), rng.uniform(-0.6, 0.6))
    calls = [(16, [(0, .5, "D5", .7), (.5, .5, "E5", .75), (1, 2.6, "B4", .8), (4, .5, "A4", .6), (4.5, 2.6, "D5", .7)]), (40, [(0, 1, "A4", .7), (1, .5, "C5", .75), (1.5, .5, "D5", .8), (2, 3, "F5", .9), (5, .5, "E5", .7), (5.5, 2.5, "C5", .7)]),
             (72, [(0, 1.5, "D5", .75), (1.5, .5, "C5", .7), (2, 2, "A4", .7), (4, 1, "G4", .65), (5, 3, "A4", .7)]), (96, [(0, 1, "A4", .7), (1, 1, "D5", .8), (2, 1, "E5", .8), (3, 4.5, "F#5", .8)])]
    for at, notes in calls:
        d.play("flute", line(rng, [(a, n, p, v) for a, n, p, v in notes], d.beat, breath=0.26), at, 1.0)
    for at, notes in [(28, [(0, 1, "E4", .6), (1, 3, "D4", .7)]), (57, [(0, .5, "C4", .6), (.5, .5, "E4", .65), (1, 3.5, "G4", .7)]), (86, [(0, 1, "A3", .6), (1, 1, "C4", .65), (2, 3, "E4", .7)])]:
        d.play("reed", line(rng, notes, d.beat, "reed"), at, 1.0)
    return d.mix(rng, 4.2, 0.55)


@sound("music.explore_night", takes=1, level=-24, volume=-7, loop=True, **MUSIC)
def explore_night(rng, take):
    """A floor of D with a cold second above it, bowed metal, a pulse that could be your own."""
    d = Desk(52, 88)
    d.stem("floor", -25, 0.25)
    d.stem("strings", -28, 0.55)
    d.stem("glass", -29, 0.8)
    d.stem("kalimba", -29, 0.75, 0.2)
    d.stem("flute", -26, 0.8, -0.3)
    d.stem("choir", -32, 0.7)
    d.stem("drum", -28, 0.35)
    d.stem("wood", -40, 0.7)
    chords = [["D3", "A3", "D4"], ["D3", "A3", "Eb4"], ["D3", "Bb3", "D4"], ["C3", "G3", "Eb4"], ["D3", "A3", "D4"], ["Bb2", "F3", "D4"], ["G2", "D3", "Bb3"], ["A2", "E3", "Bb3"], ["D3", "A3", "D4"], ["Eb3", "Bb3", "D4"], ["D3", "A3", "D4"]]
    roots = ["D1", "D1", "D1", "C1", "D1", "Bb1", "G1", "A1", "D1", "Eb1", "D1"]
    highs = ["A5", "Bb5", "D6", "G5", "Eb6", "F5", "D6", "C#6", "A5", "Bb5", "D5"]
    for i in range(11):
        at = i * 8
        d.play("floor", deep(rng, roots[i], 8 * d.beat, 2.0, 3.0), at, 1.0)
        d.play("strings", strings(rng, chords[i], 8 * d.beat, 0.10, 3.0, 4.0, 3), at, 1.0)
        d.play("glass", glass(rng, highs[i], rng.uniform(5, 8)), at + rng.uniform(0.5, 3), rng.uniform(0.6, 1.0), rng.uniform(-0.8, 0.8))
        if i % 2:
            d.play("glass", glass(rng, highs[(i + 4) % 11], 6.0), at + 5, 0.5, rng.uniform(-0.8, 0.8))
            d.play("choir", choir(rng, chords[i][1:], 6 * d.beat, "u", 3.0, 3.5), at + 1, 0.8)
        d.play("drum", taiko(rng, 48, 0.1, 1.2), at, 0.9)
        d.play("drum", taiko(rng, 48, 0.05, 1.0), at + 0.55, 0.55)
        if i % 3 != 2:
            arpeggio(rng, d, "kalimba", chords[i], at + rng.choice([2, 3, 4.5]), [[2, None, 1, None, None, 0], [0, None, None, 2, 1], [1, 2, None, None, 3]][i % 3], 0.8, "kalimba", 1)
        for _ in range(rng.integers(0, 3)):
            d.play("wood", block(rng, rng.choice([410, 530])), at + rng.uniform(0, 8), rng.uniform(0.4, 1.0), rng.uniform(-0.9, 0.9))
    for at, notes in [(13, [(0, 1.5, "D4", .7), (1.5, .5, "Eb4", .75), (2, 3, "D4", .8), (5, 2.5, "A3", .65)]), (36, [(0, 1, "F4", .7), (1, 1, "D4", .7), (2, 1, "Eb4", .7), (3, 4, "D4", .75)]), (61, [(0, 1, "A4", .6), (1, 2, "Bb4", .7), (3, 1, "A4", .65), (4, 3.5, "E4", .6)])]:
        d.play("flute", line(rng, notes, d.beat, breath=0.34, glide=0.09), at, 1.0)
    return d.mix(rng, 5.0, 0.25)


@sound("music.danger", takes=1, level=-17, volume=-4, loop=True, **MUSIC)
def danger(rng, take):
    """Running drums in groups of three and two, short low strings with the biting second, a horn that warns."""
    d = Desk(138, 128, 4.0)
    d.stem("big", -21, 0.28)
    d.stem("mid", -23, 0.25, -0.25)
    d.stem("hand", -27, 0.2, 0.3)
    d.stem("seed", -33, 0.2, -0.4)
    d.stem("bite", -22, 0.25)
    d.stem("strings", -25, 0.45)
    d.stem("horn", -22, 0.55)
    d.stem("choir", -27, 0.5)
    d.stem("air", -34, 0.5)
    groups = [0, 1.5, 3, 4, 5.5, 7]                      # 3+3+2 twice in eighths
    roots = ["D2", "D2", "D2", "Eb2", "D2", "D2", "F2", "E2"]
    for bar in range(32):                                 # two bars of four beats are one figure
        at = bar * 4
        part = bar // 8
        root = hz(roots[(bar // 2) % 8])
        for i in range(8):
            accent = i in (0, 3, 6)
            # Short strokes near the bridge; every second figure climbs to the minor second.
            f = root * (1.0 if accent else 2.0) * (2 ** (1 / 12) if (i == 7 and bar % 2) else 1.0)
            n = samples(0.26)
            t = np.arange(n) / SR
            from lib.music import SAW, osc
            x = sum(osc(SAW, np.full(n, f * k), rng.random()) for k in (0.996, 1.0, 1.005)) + 0.5 * osc(SAW, np.full(n, 2 * f), 0.2)
            x = svf(x + 0.5 * white(rng, n), 300 + (2600 if accent else 1300) * np.exp(-t / 0.05), 0.9) * np.exp(-t / (0.085 if accent else 0.05))
            if part > 0 or i in (0, 3, 6):
                d.play("bite", x, at + i * 0.5, 1.0 if accent else 0.55, rng.uniform(-0.2, 0.2))
            d.play("hand", frame(rng, 0.8, 175 if i % 2 else 150), at + i * 0.5, [1, .35, .5, .9, .4, .5, .95, .6][i] * rng.uniform(0.85, 1.1))
            if part > 0:
                d.play("seed", rattle(rng, 0.10, 0.7), at + i * 0.5, 1.0 if accent else 0.55)
        for i in (0, 3, 6):
            d.play("mid", taiko(rng, 92, 0.8, 0.5), at + i * 0.5, 0.9 if i else 0.6)
        d.play("big", taiko(rng, 54, 1.0, 1.0), at, 1.0)
        if part in (1, 3):
            d.play("big", taiko(rng, 60, 0.9, 0.8), at + 2.5, 0.7)
        if bar % 8 == 7:
            for i in range(8):
                d.play("mid", taiko(rng, 80 + 5 * i, 0.9, 0.4), at + 2 + i * 0.25, 0.4 + 0.09 * i, -0.5 + 0.14 * i)
            d.play("air", np.stack([breath_of_wood(rng, 1.7, 400, 5200), breath_of_wood(rng, 1.7, 400, 5200)]), at + 0.1, 1.0)
        if part >= 1 and bar % 2 == 0:
            d.play("strings", strings(rng, [["D4", "A4", "D5"], ["Eb4", "A4", "D5"], ["D4", "Bb4", "D5"], ["E4", "Bb4", "C#5"]][(bar // 2) % 4], 8 * d.beat, 0.65, 0.5, 0.6), at, 0.8 + 0.1 * part)
    warn = [(0, 1.5, "D3", .9), (1.5, 1.5, "D3", .85), (3, 5, "Ab3", 1.0), (8, 1.5, "D3", .9), (9.5, 1.5, "D3", .85), (11, 2, "G3", .95), (13, 3, "F3", .9)]
    for at in (32, 96):
        d.play("horn", line(rng, [(a, n, p, v) for a, n, p, v in warn], d.beat, "horn", 0.03), at, 1.0)
        d.play("horn", line(rng, [(a, n, p[:-1] + str(int(p[-1]) - 1), v) for a, n, p, v in warn], d.beat, "horn", 0.03), at, 0.9)
    climb = [(0, 4, "D3", .8), (4, 4, "Eb3", .85), (8, 4, "F3", .9), (12, 4, "G#3", 1.0), (16, 3.5, "A3", 1.0)]
    d.play("horn", line(rng, climb, d.beat, "horn"), 112, 0.9)
    for at, notes in [(64, ["D3", "A3", "D4"]), (72, ["Eb3", "A3", "D4"]), (80, ["D3", "Bb3", "D4"]), (88, ["E3", "Bb3", "C#4"]), (96, ["D3", "A3", "F4"]), (112, ["D3", "G#3", "F4"])]:
        d.play("choir", choir(rng, notes, 7.5 * d.beat, "a", 0.5, 0.9), at, 1.0)
    return d.mix(rng, 2.2, 0.6)


@sound("music.dinosaur", takes=1, level=-20, volume=-6, loop=True, **MUSIC)
def dinosaur(rng, take):
    """Heavy steps, throats that sing overtones, bones."""
    d = Desk(80, 96)
    d.stem("throat", -24, 0.35)
    d.stem("floor", -25, 0.15)
    d.stem("big", -21, 0.35)
    d.stem("mid", -27, 0.3, 0.3)
    d.stem("bones", -32, 0.35, -0.35)
    d.stem("seed", -37, 0.3, 0.45)
    d.stem("horn", -22.5, 0.6)
    d.stem("reed", -25, 0.65, -0.2)
    d.stem("strings", -28, 0.5)
    roots = ["D2", "D2", "C2", "D2", "F2", "D2", "Bb1", "C2"]
    for bar in range(24):
        at = bar * 4
        part = bar // 8
        root = roots[bar % 8]
        d.play("floor", deep(rng, root, 4 * d.beat, 0.3, 0.8), at, 1.0)
        n = samples(4 * d.beat + 0.8)
        f = hz(root) * 2
        from lib.music import SAW, osc, swell
        over = curve([(0, [6, 8, 9, 10][bar % 4]), (0.45, [8, 9, 10, 12][bar % 4]), (1, [6, 8, 7, 9][bar % 4])], n) * f
        x = osc(SAW, np.full(n, f)) + osc(SAW, np.full(n, f * 1.004), 0.3)
        x = svf(x, over, 16, "band") * 1.2 + 0.35 * svf(x, 420, 2, "band")
        d.play("throat", x * swell(n, 0.6, 0.9), at, 1.0, -0.15 if bar % 2 else 0.15)
        for b, g, f0 in [(0, 1.0, 46), (1.5, 0.45, 60), (2, 0.9, 50)] + ([(3.5, 0.5, 64)] if bar % 2 else []):
            d.play("big", taiko(rng, f0, 0.6 + 0.4 * g, 1.4), at + b, g)
        if part > 0:
            for b in (0.75, 1.75, 2.5, 2.75, 3.25):
                d.play("mid", taiko(rng, 105, 0.6, 0.35), at + b, rng.uniform(0.5, 1.0))
        for i in range(8):
            if rng.random() < (0.35 if part == 0 else 0.65) or i % 4 == 2:
                d.play("bones", block(rng, rng.choice([700, 880, 1240, 1560])), at + i * 0.5 + rng.normal(0, 0.01), rng.uniform(0.5, 1.0), rng.uniform(-0.7, 0.3))
            d.play("seed", rattle(rng, 0.2, 0.4), at + i * 0.5, 0.9 if i % 2 else 0.4)
        if part == 2:
            d.play("strings", strings(rng, [["D3", "A3", "D4", "F4"], ["D3", "A3", "D4", "E4"], ["C3", "G3", "C4", "E4"], ["D3", "A3", "D4", "F4"]][bar % 4], 4 * d.beat, 0.35, 0.8, 1.2), at, 1.0)
    motif = [(0, 2, "D3", .9), (2, 1, "F3", .9), (3, 1, "E3", .85), (4, 3, "D3", .95), (8, 2, "D3", .9), (10, 1, "G3", .95), (11, 1, "F3", .9), (12, 3, "E3", .9)]
    for at in (32, 64):
        d.play("horn", line(rng, motif, d.beat, "horn", 0.06), at, 1.0)
        d.play("horn", line(rng, [(a, n, p[:-1] + str(int(p[-1]) - 1), v) for a, n, p, v in motif], d.beat, "horn", 0.06), at, 0.8)
    for at, notes in [(48, [(0, 1, "A4", .8), (1, 1, "C5", .85), (2, 2, "D5", .9), (4, 1, "C5", .8), (5, 3, "A4", .8), (8, 1, "G4", .75), (9, 1, "A4", .8), (10, 4, "F4", .8)]), (80, [(0, 1, "D5", .9), (1, 1, "F5", .95), (2, 2, "E5", .9), (4, 1, "D5", .85), (5, 3, "C5", .85), (8, 1, "A4", .8), (9, 1, "C5", .85), (10, 5, "D5", .85)])]:
        d.play("reed", line(rng, notes, d.beat, "reed", 0.07), at, 1.0)
    return d.mix(rng, 3.0, 0.4)


@sound("music.unlock", takes=1, level=-16, volume=-3, **MUSIC)
def unlock(rng, take):
    """The tune as a fanfare: the wild is open. Starts on the beat of the roar."""
    d = Desk(80, 32, 5.0)
    d.stem("big", -19, 0.45)
    d.stem("strings", -22, 0.5)
    d.stem("choir", -23, 0.6)
    d.stem("horn", -19, 0.6)
    d.stem("flute", -24, 0.7)
    d.stem("floor", -23, 0.15)
    d.stem("marimba", -28, 0.5)
    d.stem("seed", -36, 0.4)
    d.stem("air", -30, 0.5)
    chords = [["D3", "A3", "D4", "F4"], ["Bb2", "F3", "D4", "F4"], ["F2", "C4", "F4", "A4"], ["C3", "G3", "C4", "E4"], ["G2", "D4", "G4", "Bb4"], ["Bb2", "F3", "D4", "F4"], ["C3", "G3", "E4", "G4"], ["D3", "A3", "D4", "F#4"]]
    roots = ["D2", "Bb1", "F1", "C2", "G1", "Bb1", "C2", "D2"]
    for bar in range(8):
        at = bar * 4
        hold = 4 * d.beat + (2.6 if bar == 7 else 0.0)
        grow = 0.7 + 0.05 * bar
        d.play("strings", strings(rng, chords[bar], hold, 0.35 + 0.05 * bar, 0.35, 1.5), at, grow)
        d.play("choir", choir(rng, chords[bar][1:], hold, "a", 0.5, 1.5), at, grow)
        d.play("floor", deep(rng, roots[bar], hold, 0.1, 0.9), at, 1.0)
        for b, g in [(0, 1.0), (2, 0.6), (3, 0.4), (3.5, 0.5)] if bar < 7 else [(0, 1.2)]:
            d.play("big", taiko(rng, 50 if b == 0 else 66, 1.0 if b == 0 else 0.7, 1.5), at + b, g)
        if bar < 7:
            arpeggio(rng, d, "marimba", chords[bar], at, [0, 2, 3, 5, 3, 2, 4, 3], 0.8)
            for i in range(8):
                d.play("seed", rattle(rng, 0.14, 0.6), at + i * 0.5, 0.9 if i % 2 else 0.5)
    d.play("air", np.stack([breath_of_wood(rng, 2.6, 300, 6000), breath_of_wood(rng, 2.6, 300, 6000)]), 28 - 2.8 / d.beat, 1.0)
    theme = [(0, 2, "A3", .9), (2, 1, "D4", .9), (3, 1, "E4", .95), (4, 1.5, "F4", 1.0), (5.5, .5, "E4", .9), (6, 2, "D4", .9), (8, 1.5, "C4", .9), (9.5, .5, "D4", .85), (10, 2, "A3", .85), (12, 1, "G3", .85), (13, 1, "A3", .9), (14, 1.8, "C4", .95),
             (16, 2, "Bb3", .95), (18, 1, "D4", .95), (19, 1, "G4", 1.0), (20, 2, "F4", 1.0), (22, 2, "D4", .95), (24, 2, "E4", 1.0), (26, 2, "G4", 1.0), (28, 6.5, "F#4", 1.0)]
    for phrase in split(theme):
        d.play("horn", line(rng, phrase, d.beat, "horn", 0.03), phrase[0][0], 1.0)
        d.play("flute", line(rng, shift(phrase, 0, 1, 0.9), d.beat), phrase[0][0], 1.0)
    return d.mix(rng, 3.8, 0.55, wrap=False)
