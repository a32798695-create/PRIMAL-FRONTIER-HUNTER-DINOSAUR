"""Animal voices: a vibrating source (glottis), a throat whose resonances move with the mouth, turbulence that pulses with
the source, period doubling and rasp. Size comes from the throat length and from how low the source runs."""
import numpy as np

from .dsp import (SR, attack, butter, colored, curve, decay, drive, formants, glottis, modes, peak, pitch, rough, samples, scatter, shelf, svf, tick,
                  tract, wander, white)


def voice(rng, seconds, f0, throat, mouth=0.5, amp=((0, 0), (0.1, 1), (0.8, 0.8), (1, 0)), double=0.0, jitter=0.012, rasp=0.0, rasp_rate=55.0,
          breath=0.15, soft=False, tilt=0.0, count=12, damping=0.09, grit=1.6, drift=0.015, vibrato=(5.0, 0.0), dry=0.10, chest=None, low=None):
    """One layer of a call.
    throat: length in metres; mouth, double, rasp: numbers or curves; soft: round flow without hard closure (hoots);
    tilt: treble in dB; drift: slow unsteadiness of the pitch; chest: (Hz, dB) body resonance; low: treble limit of a closed mouth."""
    n = samples(seconds)
    t = np.arange(n) / SR
    f = pitch(f0, n) * (1 + drift * wander(rng, n, 7.0)) * (1 + vibrato[1] * np.sin(2 * np.pi * vibrato[0] * t + rng.uniform(0, 6)))
    f = f * rng.uniform(0.96, 1.04)
    src, flow = glottis(rng, f, curve(double, n), curve(jitter, n), 0.09, 0.5 if soft else 0.38, 0.97 if soft else rng.uniform(0.54, 0.62))
    if tilt:
        src = shelf(src, 1100, tilt)
    air = white(rng, n) * (0.15 + flow)
    src = src + np.asarray(curve(breath, n)) * air * 2.0
    m = curve(mouth, n)
    y = formants(src, tract(throat, count, m, damping))
    y = y / (np.std(y) + 1e-9) + dry * src
    if not np.isscalar(rasp) or rasp > 0:
        y = y * rough(rng, n, rasp_rate, curve(rasp, n))
    if chest:
        y = peak(y, chest[0], chest[1], 1.1)
    if low:
        y = butter(y, low, "low", 2)
    y = drive(y * curve(amp, n), grit) if grit else y * curve(amp, n)
    return butter(y, 24, "high", 1)


def fry(rng, seconds, rate, bands, amp=((0, 0), (0.15, 1), (0.8, 0.8), (1, 0)), irregular=0.16, breath=0.1):
    """Single pulses that can be counted: chatter, purr, the rattle in a big chest. bands: [(Hz, bandwidth, gain)]."""
    n = samples(seconds)
    src, flow = glottis(rng, pitch(rate, n), 0.25, irregular, 0.35, 0.10, 0.16)
    src += breath * white(rng, n) * flow
    y = formants(src, bands)
    return y / (np.std(y) + 1e-9) * curve(amp, n) * 0.6


def hiss(rng, seconds, bands, amp=((0, 0), (0.2, 1), (1, 0)), flutter=(0.0, 0.0), slope=-1.0):
    """Air through a narrow throat. flutter: (rate, depth) of trembling tissue."""
    n = samples(seconds)
    y = formants(colored(rng, n, slope), bands)
    y /= np.std(y) + 1e-9
    if flutter[1]:
        t = np.arange(n) / SR
        rate = flutter[0] * (1 + 0.08 * wander(rng, n, 5))
        y *= np.maximum(1 - flutter[1] * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)) ** 2, 0) * (1 + 0.2 * wander(rng, n, 30))
    return y * curve(amp, n) * 0.5


def snort(rng, size=1.0, seconds=0.38):
    """Air bursts through wide nostrils that flap."""
    f = 420.0 / size
    return hiss(rng, seconds, [(f, f * 0.5, 1.0), (f * 2.3, f * 0.9, 0.7), (f * 4.7, f * 2.2, 0.4)], ((0, 0), (0.06, 1), (0.35, 0.5), (1, 0)), (34.0 / size ** 0.5, 0.75), -3.0)


def sigh(rng, seconds, size=1.0, amp=((0, 0), (0.3, 1), (1, 0))):
    """Breath out of a big body."""
    f = 360.0 / size
    return hiss(rng, seconds, [(f, f * 0.7, 1.0), (f * 2.6, f * 1.4, 0.5), (f * 6, f * 3, 0.18)], amp, (0, 0), -4.0)


def jaws(rng, size=1.0):
    """Teeth and bone meet."""
    n = samples(0.18)
    f = 880.0 / size ** 0.55
    x = modes(n, [f * 0.28, f, f * 1.62, f * 2.5, f * 3.7], [0.07, 0.035, 0.028, 0.02, 0.012], [0.9, 1, 0.8, 0.5, 0.35], rng, 0.05)
    return x + 0.7 * butter(white(rng, n) * decay(n, 0.008), [700, 6500], "band", 1)


def footfall(rng, mass, claws=0.3):
    """Step of an animal of this mass: the ground gives, things on it jump, claws or hoofs touch first."""
    w = np.log10(mass / 85.0)                      # 0 raptor .. 2.7 brachiosaurus
    f = 92.0 * 0.66 ** w
    seconds = 0.22 + 0.30 * w
    n = samples(seconds)
    t = np.arange(n) / SR
    glide = pitch([(0, f * 1.9), (0.08, f * 1.1), (1, f * 0.75)], n)
    x = 1.3 * np.sin(2 * np.pi * np.cumsum(glide) / SR) * decay(n, 0.09 + 0.16 * w) * attack(n, 0.003 + 0.004 * w)
    x += 0.5 * modes(n, [f * 2.3, f * 3.4, f * 5.1], [0.07 + 0.05 * w, 0.05 + 0.03 * w, 0.03 + 0.02 * w], [1, 0.7, 0.5], rng, 0.05)
    x += 0.35 * butter(white(rng, n), [f * 3, f * 16], "band", 1) * decay(n, 0.06 + 0.06 * w)
    litter = [tick(rng, 0.008, 620 / (1 + 0.5 * w), 5200 / (1 + 0.9 * w), 0.005 + 0.003 * w) for _ in range(6)]
    x += (0.55 + 0.25 * w) * scatter(rng, n, curve([(0, 1500 + 500 * w), (0.25, 500 + 250 * w), (1, 20)], n), litter, 2.6) * curve([(0, 0.4), (0.06, 1), (1, 0.1)], n)
    if claws:
        m = samples(0.03)
        x[:m] += claws * modes(m, [1900, 3100, 4600], [0.010, 0.008, 0.006], [1, 0.7, 0.5], rng, 0.08)
    return drive(x, 1.3)
