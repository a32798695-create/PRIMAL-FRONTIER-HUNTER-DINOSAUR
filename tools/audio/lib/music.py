"""Instruments and a small mixing desk for the music. Everything is rendered note by note into stems; every stem gets a loudness, so
that the balance of a piece is written down in numbers."""
import numpy as np
from scipy import signal

from .dsp import SR, attack, butter, colored, curve, decay, drive, formants, modes, peak, pitch, samples, scatter, shelf, svf, tick, wander, white
from . import measure

NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(note):
    """'D4', 'Bb3', 'C#5' or a midi number."""
    if isinstance(note, str):
        step = NAMES[note[0]] + note.count("#") - note[1:].count("b")
        note = 12 * (int(note[-1]) + 1) + step
    return 440.0 * 2 ** ((note - 69) / 12)


class Desk:
    """Stereo stems on one time line. Times in beats."""

    def __init__(self, bpm, beats, tail=7.0):
        self.beat = 60.0 / bpm
        self.length = samples(beats * self.beat)
        self.total = self.length + samples(tail)
        self.stems = {}

    def stem(self, name, level, send=0.3, pan=0.0):
        self.stems[name] = [np.zeros((2, self.total)), level, send, pan]
        return name

    def play(self, name, x, at, gain=1.0, pan=None):
        out = self.stems[name][0]
        i = samples(at * self.beat) if at > 0 else 0
        p = self.stems[name][3] if pan is None else pan
        x = np.asarray(x)
        if x.ndim == 1:
            x = np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)]) * 1.2
        m = min(x.shape[1], self.total - i)
        if m > 0:
            out[:, i:i + m] += x[:, :m] * gain

    def mix(self, rng, hall_seconds=3.2, bright=0.5, wrap=True):
        dry = np.zeros((2, self.total))
        send = np.zeros((2, self.total))
        for x, level, wet, _pan in self.stems.values():
            if np.max(np.abs(x)) < 1e-9:
                continue
            x = x * 10 ** ((level - measure.loudness(x)) / 20)
            dry += x
            send += x * wet
        room = hall(rng, hall_seconds, bright)
        wet = np.stack([signal.fftconvolve(send[c], room[c])[: self.total] for c in (0, 1)])
        # The other ear hears some of it: the hall is wide but not split.
        out = dry + 0.85 * wet + 0.25 * wet[::-1]
        out = shelf(butter(out, 30, "high", 2), 1700, 4.5)
        if wrap:
            # What still sounds after the last bar belongs to the first one.
            over = out[:, self.length:]
            out = out[:, : self.length].copy()
            out[:, : over.shape[1]] += over
        return glue(out)


def hall(rng, seconds, bright=0.5):
    n = samples(seconds)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    for c in (0, 1):
        for f, k, g in [(150, 1.0, 0.7), (400, 1.0, 1.0), (1000, 0.9, 0.9), (2500, 0.65, 0.4 + 0.5 * bright), (6000, 0.4, 0.1 + 0.4 * bright)]:
            out[c] += g * butter(white(rng, n), [f / 1.7, f * 1.7], "band", 1) * np.exp(-6.9 * t / (seconds * 0.9 * k)) * (1 - np.exp(-np.maximum(t - 0.018, 0) / 0.03))
        for _ in range(9):
            i = samples(rng.uniform(0.018, 0.09))
            out[c, i] += rng.choice([-1, 1]) * rng.uniform(1.5, 3.5)
        out[c] /= np.sqrt(np.sum(out[c] ** 2))
    return out


def glue(x, ratio=1.8):
    """Slow bus compression on both ears together."""
    level = np.sqrt(signal.sosfiltfilt(signal.butter(1, 2.0, "low", fs=SR, output="sos"), np.mean(x ** 2, axis=0)).clip(1e-9))
    mid = np.median(level)
    return x * np.clip(level / mid, 0.25, 4.0) ** (1 / ratio - 1)


# --- Oscillators ----------------------------------------------------------------------------------

def table(partials, size=4096):
    """One period from a list of harmonic amplitudes."""
    ph = 2 * np.pi * np.arange(size) / size
    x = sum(a * np.sin((i + 1) * ph + 0.7 * i * i) for i, a in enumerate(partials))
    return x / np.sqrt(np.mean(x ** 2))


def osc(tab, f, phase=0.0):
    p = (phase + np.cumsum(f) / SR) % 1.0 * tab.size
    i = p.astype(int)
    w = p - i
    return tab[i % tab.size] * (1 - w) + tab[(i + 1) % tab.size] * w


DARK = table([1 / h ** 2.1 for h in range(1, 9)])
WARM = table([1 / h ** 1.25 for h in range(1, 25)])
SAW = table([1 / h ** 0.95 for h in range(1, 41)])
REED = table([1.0, 0.12, 0.55, 0.10, 0.30, 0.08, 0.16, 0.05, 0.08])
FLUTE = table([1.0, 0.30, 0.10, 0.035, 0.012])


def swell(n, rise, fall, hold=1.0):
    """Soft start, soft end; times in seconds."""
    a, r = min(samples(rise), n // 2), min(samples(fall), n // 2)
    e = np.full(n, hold, dtype=float)
    e[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e


# --- Instruments ----------------------------------------------------------------------------------

def strings(rng, notes, seconds, bright=0.35, rise=1.4, fall=2.0, players=4):
    """Section of bowed strings holding a chord; each ear hears other players."""
    n = samples(seconds + fall)
    out = np.zeros((2, n))
    arc = swell(n, rise, fall) * (0.82 + 0.18 * np.sin(np.pi * np.linspace(0, 1, n)))
    for note in notes:
        f0 = hz(note)
        for c in (0, 1):
            for _ in range(players):
                f = f0 * (1 + rng.normal(0, 0.0022) + 0.0016 * wander(rng, n, 4.0) + 0.0022 * np.sin(2 * np.pi * rng.uniform(4.6, 5.6) * np.arange(n) / SR + rng.uniform(0, 6)))
                ph = rng.random()
                open_ = np.clip(bright * arc + 0.08 * wander(rng, n, 0.8), 0, 1)
                out[c] += ((1 - open_) * osc(DARK, f, ph) + open_ * osc(WARM, f, ph)) * (220 / max(f0, 110)) ** 0.25
    return out * arc / (players * len(notes)) ** 0.5


def choir(rng, notes, seconds, vowel="a", rise=1.6, fall=2.2):
    """Voices without words."""
    bands = {"a": [(700, 130, 1.0), (1150, 150, 0.6), (2600, 260, 0.25), (3300, 320, 0.12)], "o": [(450, 110, 1.0), (820, 130, 0.5), (2500, 260, 0.12)], "u": [(330, 90, 1.0), (700, 120, 0.25), (2300, 260, 0.05)]}[vowel]
    n = samples(seconds + fall)
    out = np.zeros((2, n))
    for note in notes:
        f0 = hz(note)
        for c in (0, 1):
            x = np.zeros(n)
            for _ in range(4):
                f = f0 * (1 + rng.normal(0, 0.004) + 0.003 * wander(rng, n, 3.0) + 0.005 * np.sin(2 * np.pi * rng.uniform(4.8, 5.9) * np.arange(n) / SR + rng.uniform(0, 6)))
                x += osc(SAW, f, rng.random())
            out[c] += x
        out += 0.10 * np.stack([white(rng, n), white(rng, n)])
    out = np.stack([formants(x, bands) for x in out])
    return out / np.std(out) * 0.3 * swell(n, rise, fall)


def pluck(rng, f, hard=0.5, kind="marimba"):
    """Wooden bar or kalimba tongue."""
    if kind == "marimba":
        t = 1.25 * (220 / f) ** 0.55
        n = samples(min(t * 1.2, 2.6))
        x = modes(n, [f, f * 3.95, f * 9.3, f * 1.002], [t, t * 0.24, t * 0.08, t * 0.9], [1.0, 0.22 + 0.25 * hard, 0.10 * hard, 0.25], rng, 0.0008)
        knock = butter(white(rng, n) * decay(n, 0.014), [f * 1.2, min(f * 7, 9000)], "band", 1) * (0.25 + 0.5 * hard)
    else:
        t = 2.2 * (260 / f) ** 0.4
        n = samples(min(t * 1.1, 3.0))
        x = modes(n, [f, f * 2.0, f * 5.42, f * 11.3], [t, t * 0.5, t * 0.16, t * 0.05], [1.0, 0.16, 0.14 + 0.2 * hard, 0.06], rng, 0.0008)
        knock = butter(white(rng, n) * decay(n, 0.008), [900, 6500], "band", 1) * (0.2 + 0.4 * hard)
    return (x + 0.35 * knock) * attack(n, 0.0012)


def line(rng, notes, beat, kind="flute", glide=0.05, breath=0.16, vib=0.0055):
    """A phrase in one breath: notes [(start, length, pitch, loudness)] in beats on one continuous pitch line."""
    first = notes[0][0]
    last = max(a + d for a, d, *_ in notes)
    n = samples((last - first) * beat + 0.5)
    t = np.arange(n) / SR
    f = np.zeros(n)
    level = np.zeros(n)
    shake = np.zeros(n)
    for a, d, p, *more in notes:
        loud = more[0] if more else 0.8
        i, j = samples((a - first) * beat), samples((a - first + d) * beat)
        f[i:] = np.log2(hz(p))
        m = j - i
        arc = np.interp(np.linspace(0, 1, m), [0, 0.12, 0.55, 0.9, 1], [0.35, 0.95, 1.0, 0.75, 0.25]) * loud
        level[i:j] = arc
        level[j:j + samples(0.12)] = np.linspace(0.25 * loud, 0, samples(0.12))[: max(min(samples(0.12), n - j), 0)]
        held = np.clip((np.arange(m) / SR - 0.28) / 0.5, 0, 1)
        shake[i:j] = held
    f[: samples(0.07)] -= np.linspace(0.10, 0, samples(0.07))             # the breath finds the note from below
    w = samples(glide)
    smooth = lambda x, k: signal.sosfiltfilt(signal.butter(1, 1.0 / k, "low", fs=SR, output="sos"), x)
    f = smooth(f, glide * 3) if w else f
    level = np.maximum(smooth(level, 0.10), 0)
    f = 2 ** f * (1 + vib * smooth(shake, 0.3) * np.sin(2 * np.pi * 5.1 * t) + 0.002 * wander(rng, n, 5))
    if kind == "flute":
        x = osc(FLUTE, f) * level + breath * svf(white(rng, n), f, 7, "band") * level ** 0.7 * 3.2 + 0.05 * breath * butter(white(rng, n), 2500, "high") * level
    elif kind == "horn":
        b = np.clip(level, 0, 1) ** 1.6
        x = ((1 - b) * osc(DARK, f) + b * osc(WARM, f)) * level
        x = peak(butter(x, 1900, "low", 1), 480, 4, 1.0)
    else:                                                                   # bone reed
        x = svf(osc(REED, f) * level + 0.10 * white(rng, n) * level, 2400, 0.8) * 0.8
    return x


def deep(rng, note, seconds, rise=0.5, fall=1.2):
    """Low floor: bowed bass with an octave so that small loudspeakers notice it."""
    n = samples(seconds + fall)
    f = hz(note) * (1 + 0.0015 * wander(rng, n, 2))
    return (osc(DARK, f) + 0.55 * osc(WARM, 2 * f, 0.3) * (0.7 + 0.3 * wander(rng, n, 0.5)) + 0.25 * osc(WARM, 3 * f, 0.1)) * swell(n, rise, fall)


def taiko(rng, f=62.0, hard=0.8, t60=1.0):
    n = samples(t60 * 1.3)
    glide = pitch([(0, f * (1.3 + 0.5 * hard)), (0.06, f * 1.05), (1, f * 0.94)], n)
    x = np.sin(2 * np.pi * np.cumsum(glide) / SR) * decay(n, t60)
    x += 0.45 * modes(n, [f * 1.6, f * 2.25, f * 2.9, f * 4.1], [t60 * 0.45, t60 * 0.32, t60 * 0.22, t60 * 0.15], [1, 0.7, 0.5, 0.35], rng, 0.02)
    skin = butter(white(rng, n) * decay(n, 0.035), [300, 4200], "band", 1)
    return drive(x + (0.3 + 0.9 * hard) * skin, 1.6) * attack(n, 0.0015)


def frame(rng, hard=0.5, f=150.0):
    """Hand on a frame drum."""
    n = samples(0.4)
    return modes(n, [f, f * 1.59, f * 2.14, f * 3.6], [0.28, 0.18, 0.12, 0.07], [1, 0.6, 0.5, 0.35], rng, 0.02) + 0.6 * hard * butter(white(rng, n) * decay(n, 0.02), [700, 6000], "band", 1)


def rattle(rng, seconds=0.16, hard=0.6):
    """Seeds in a gourd, little bones on a string."""
    n = samples(seconds)
    shape = curve([(0, 0.1), (0.35, 1), (1, 0)], n)
    return scatter(rng, n, 900 * shape, [tick(rng, 0.006, 2500, 11000, 0.004) for _ in range(5)], 2.5) * shape * (0.5 + hard) + 0.15 * butter(white(rng, n), 5200, "high") * shape


def block(rng, f=900.0):
    n = samples(0.16)
    return modes(n, [f, f * 1.51, f * 2.8], [0.07, 0.045, 0.02], [1, 0.5, 0.3], rng, 0.01) + 0.3 * butter(white(rng, n) * decay(n, 0.006), 1500, "high")


def glass(rng, note, seconds):
    """Bowed metal far away."""
    n = samples(seconds)
    f = hz(note) * (1 + 0.0012 * wander(rng, n, 1.5))
    x = osc(table([1, 0.10, 0.22, 0.03, 0.06]), f) + 0.5 * osc(FLUTE, f * 1.0035, 0.4)
    return x * swell(n, seconds * 0.45, seconds * 0.45) * (1 + 0.15 * wander(rng, n, 6))


def breath_of_wood(rng, seconds, low=500.0, high=2600.0):
    """Air that rises towards a bar line."""
    n = samples(seconds)
    return svf(white(rng, n), pitch([(0, low), (0.85, high), (1, low)], n), 0.9, "band") * curve([(0, 0), (0.85, 1), (1, 0)], n) ** 2
