"""Signal tools for the sound recipes: noise, curves, filters that move, glottal pulses, modes, grains and rooms.

Everything is mono float64 at SR. Random numbers come from the generator of the sound, so a rebuild gives the same files.
"""
import numpy as np
from numba import njit
from scipy import signal
from scipy.interpolate import PchipInterpolator

SR = 44100


def samples(seconds):
    return max(int(round(seconds * SR)), 1)


def clock(seconds):
    return np.arange(samples(seconds)) / SR


# --- Curves ---------------------------------------------------------------------------------------

def curve(points, count, smooth=True):
    """Breakpoints [(position 0..1, value)] to `count` values. Smooth curves never overshoot."""
    if np.isscalar(points):
        return np.full(count, float(points))
    x, y = np.array(points, dtype=float).T
    at = np.linspace(0.0, 1.0, count)
    if smooth and len(x) > 2:
        return PchipInterpolator(x, y, extrapolate=False)(np.clip(at, x[0], x[-1]))
    return np.interp(at, x, y)


def pitch(points, count):
    """Like curve, but moves in equal musical steps."""
    if np.isscalar(points):
        return np.full(count, float(points))
    return np.exp(curve([(p, np.log(v)) for p, v in points], count))


def decay(count, t60):
    return np.exp(-6.9078 * np.arange(count) / (SR * max(t60, 1e-4)))


def attack(count, seconds):
    """Smooth rise from 0 to 1, then 1."""
    a = np.ones(count)
    k = min(samples(seconds), count)
    a[:k] = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    return a


def fades(x, fade_in=0.002, fade_out=0.01):
    x = np.array(x, dtype=float)
    n = x.shape[-1]
    a = min(samples(fade_in), n)
    b = min(samples(fade_out), n)
    x[..., :a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    x[..., n - b:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b)
    return x


def wander(rng, count, rate, depth=1.0):
    """Slow random movement around zero with about `rate` turns per second and unit deviation times depth."""
    knots = max(int(count / SR * rate) + 4, 5)
    y = rng.standard_normal(knots)
    x = np.linspace(0, count - 1, knots)
    return PchipInterpolator(x, y)(np.arange(count)) * depth


# --- Noise ----------------------------------------------------------------------------------------

def white(rng, count):
    return rng.standard_normal(count)


def colored(rng, count, slope_db=-3.0, low=25.0):
    """Noise with a straight spectrum: -3 dB per octave is pink, -6 brown."""
    size = int(2 ** np.ceil(np.log2(max(count, 1024))))
    spec = np.fft.rfft(rng.standard_normal(size))
    f = np.fft.rfftfreq(size, 1.0 / SR)
    f[0] = f[1]
    spec *= np.power(np.maximum(f, low) / 1000.0, slope_db / 6.0206)
    x = np.fft.irfft(spec, size)[:count]
    return x / (np.std(x) + 1e-12)


# --- Filters --------------------------------------------------------------------------------------

@njit(cache=True, fastmath=True)
def _svf(x, g, k, mode):
    a = 0.0
    b = 0.0
    out = np.empty(x.size)
    for i in range(x.size):
        a1 = 1.0 / (1.0 + g[i] * (g[i] + k[i]))
        a2 = g[i] * a1
        v3 = x[i] - b
        v1 = a1 * a + a2 * v3
        v2 = b + a2 * a + g[i] * a2 * v3
        a = 2.0 * v1 - a
        b = 2.0 * v2 - b
        if mode == 0:
            out[i] = v2
        elif mode == 1:
            out[i] = k[i] * v1
        else:
            out[i] = x[i] - k[i] * v1 - v2
    return out


def svf(x, freq, q=0.707, kind="low"):
    """State variable filter whose frequency and quality may change with every sample. Band pass has 0 dB at its peak."""
    n = x.size
    f = np.clip(np.broadcast_to(np.asarray(freq, dtype=float), (n,)), 8.0, SR * 0.46)
    k = 1.0 / np.broadcast_to(np.asarray(q, dtype=float), (n,))
    return _svf(np.ascontiguousarray(x, dtype=float), np.tan(np.pi * f / SR), np.ascontiguousarray(k), {"low": 0, "band": 1, "high": 2}[kind])


def butter(x, freq, kind="low", order=2):
    f = np.clip(np.asarray(freq, dtype=float), 5.0, SR * 0.49)
    return signal.sosfilt(signal.butter(order, f, {"low": "low", "high": "high", "band": "band"}[kind], fs=SR, output="sos"), x)


def peak(x, freq, gain_db, q=1.0):
    """Bell equaliser."""
    a = 10 ** (gain_db / 40)
    w = 2 * np.pi * freq / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * a, -2 * np.cos(w), 1 - al * a])
    d = np.array([1 + al / a, -2 * np.cos(w), 1 - al / a])
    return signal.lfilter(b / d[0], d / d[0], x)


def shelf(x, freq, gain_db, high=True):
    """First order shelf."""
    g = 10 ** (gain_db / 20)
    low = butter(x, freq, "low", 1)
    return low + (x - low) * g if high else low * g + (x - low)


# --- Voices ---------------------------------------------------------------------------------------

@njit(cache=True)
def _pulses(f0, double, jitter, shimmer, peak_at, close_at, seed):
    np.random.seed(seed)
    n = f0.size
    out = np.zeros(n)
    flow = np.zeros(n)
    phase = 0.0
    scale = 1.0
    amp = 1.0
    odd = False
    for i in range(n):
        phase += f0[i] * scale / SR
        if phase >= 1.0:
            phase -= 1.0
            odd = not odd
            d = double[i] if odd else 0.0
            scale = 1.0 + jitter[i] * np.random.standard_normal() - 0.10 * d
            scale = min(max(scale, 0.5), 2.0)
            amp = (1.0 - 0.85 * d) * (1.0 + shimmer * np.random.standard_normal())
        # Opening: half a cosine. Closing: a quarter, that ends abruptly and makes the overtones.
        if phase < peak_at:
            flow[i] = 0.5 - 0.5 * np.cos(np.pi * phase / peak_at)
            out[i] = amp * 0.5 * np.pi / peak_at * np.sin(np.pi * phase / peak_at)
        elif phase < close_at:
            u = (phase - peak_at) / (close_at - peak_at)
            flow[i] = np.cos(0.5 * np.pi * u)
            out[i] = -amp * 0.5 * np.pi / (close_at - peak_at) * np.sin(0.5 * np.pi * u)
        flow[i] *= amp
    return out, flow


def glottis(rng, f0, double=0.0, jitter=0.01, shimmer=0.06, peak_at=0.40, close_at=0.62):
    """Pulse train of vibrating tissue. double 0..1 weakens every second pulse (period doubling, the growl in a roar).
    Returns the derivative of the flow (what radiates) and the flow itself (to modulate breath)."""
    n = f0.size
    d = np.ascontiguousarray(np.broadcast_to(np.asarray(double, float), (n,)))
    j = np.ascontiguousarray(np.broadcast_to(np.asarray(jitter, float), (n,)))
    x, flow = _pulses(np.ascontiguousarray(f0), d, j, shimmer, peak_at, close_at, int(rng.integers(1 << 30)))
    return x / (np.std(x) + 1e-9), flow


def formants(x, bands):
    """Parallel resonances: [(frequency or curve, bandwidth, gain)]."""
    out = np.zeros_like(x)
    for f, bw, g in bands:
        f = np.broadcast_to(np.asarray(f, float), x.shape)
        out += g * svf(x, f, np.maximum(f / np.asarray(bw, float), 0.5), "band")
    return out


def tract(length_m, count=8, open_mouth=0.5, damping=0.09, tilt_db=-2.0):
    """Resonances of a throat of this length. An open mouth lifts the lower ones."""
    spacing = 350.0 / (2.0 * length_m)
    bands = []
    for i in range(count):
        f = spacing * (i + 0.5 + 0.42 * open_mouth / (1.0 + 0.5 * i))
        if np.min(f) > 9000:
            break
        bands.append((f, np.maximum(f * damping, 28.0), 10 ** (tilt_db * i / 20)))
    return bands


def rough(rng, count, rate, depth):
    """Multiplier that makes a voice rasp: random amplitude movement at `rate` Hz."""
    d = np.asarray(depth, float)
    return np.maximum(1.0 + d * wander(rng, count, rate), 0.0)


def drive(x, amount):
    """Soft saturation with constant level."""
    p = np.std(x) * 4 + 1e-9
    return np.tanh(x / p * amount) / np.tanh(amount) * p


# --- Bodies, grains -------------------------------------------------------------------------------

def modes(count, freqs, t60, gains, rng=None, spread=0.0):
    """Struck body: a sum of dying sines."""
    t = np.arange(count) / SR
    out = np.zeros(count)
    for f, d, g in zip(freqs, np.broadcast_to(t60, (len(freqs),)), np.broadcast_to(gains, (len(freqs),))):
        if rng is not None:
            f = f * (1.0 + spread * rng.standard_normal())
            g = g * (1.0 + 0.3 * rng.standard_normal())
        if f < SR * 0.45:
            out += g * np.exp(-6.9078 * t / d) * np.sin(2 * np.pi * f * t + (rng.uniform(0, 6.28) if rng is not None else 0.0))
    return out


def scatter(rng, count, density, kernels, loud=2.0):
    """Random little events. density: events per second (number or curve); kernels: list of short shapes;
    loud: the higher, the rarer the loud ones."""
    p = np.broadcast_to(np.asarray(density, float), (count,)) / SR
    hits = np.nonzero(rng.random(count) < p)[0]
    out = np.zeros(count + max(k.size for k in kernels))
    which = rng.integers(len(kernels), size=hits.size)
    gain = rng.random(hits.size) ** loud * np.where(rng.random(hits.size) < 0.5, -1.0, 1.0)
    for k in range(len(kernels)):
        train = np.zeros(count)
        mine = which == k
        train[hits[mine]] = gain[mine]
        if mine.any():
            y = signal.fftconvolve(train, kernels[k])
            out[:y.size] += y
    return out[:count]


def tick(rng, seconds, low, high, t60):
    """Kernel for scatter: a short filtered noise click."""
    n = samples(seconds)
    x = white(rng, n) * decay(n, t60)
    return butter(x, [low, high], "band", 1)


def drop(rng, f, t60, rise=0.25, seconds=0.06):
    """A bubble: a sine that climbs while it dies."""
    n = samples(seconds)
    t = np.arange(n) / SR
    phase = 2 * np.pi * f * (t + rise * t * t / (2 * t60))
    return np.sin(phase) * decay(n, t60) * attack(n, 0.001)


def resample(x, ratio):
    """Played faster (ratio > 1, higher) or slower."""
    at = np.arange(0, x.size - 1, ratio)
    return np.interp(at, np.arange(x.size), x)


# --- Space ----------------------------------------------------------------------------------------

def forest_room(rng, seconds=1.5, t60=1.1, trunks=26, bright=0.5):
    """Impulse response of old forest: echoes from single trunks, then a soft tail that loses its treble first.
    Its energy is 1, so the wet share of in_room() is the level of the echo against a steady sound."""
    n = samples(seconds)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f, k, g in [(110, 1.15, 0.45), (260, 1.1, 0.8), (600, 1.0, 1.0), (1300, 0.8, 0.9 + 0.3 * bright), (2800, 0.52, 0.55 + 0.6 * bright), (6000, 0.28, 0.2 + 0.7 * bright)]:
        band = butter(white(rng, n), [f / 1.5, f * 1.5], "band", 1)
        out += g * band * np.exp(-6.9078 * t / (t60 * k)) * (1 - np.exp(-t / 0.035))
    out /= np.std(out[: samples(0.25)]) + 1e-9
    for _ in range(trunks):
        at = rng.uniform(0.012, 0.22)
        i = samples(at)
        k = tick(rng, 0.006, 500, 5000, 0.004)
        if i + k.size < n:
            out[i: i + k.size] += k * rng.uniform(1.0, 5.0) * (0.03 / (0.03 + at))
    return fades(out / np.sqrt(np.sum(out ** 2)), 0.0001, 0.2)


def canyon_room(rng, seconds=2.6):
    n = samples(seconds)
    out = np.zeros(n)
    for at, g, cut in [(0.19, 0.5, 2600), (0.42, 0.42, 1900), (0.71, 0.30, 1400), (1.08, 0.20, 1000), (1.55, 0.12, 750)]:
        m = samples(0.16)
        burst = butter(white(rng, m), cut, "low", 2) * attack(m, 0.02) * decay(m, 0.15)
        i = samples(at * rng.uniform(0.95, 1.05))
        m = min(m, n - i)
        out[i:i + m] += g * burst[:m]
    return 0.8 * out / np.sqrt(np.sum(out ** 2)) + 0.6 * forest_room(rng, seconds, 1.9, 8, 0.3)


def in_room(x, room, wet=0.3, tail=None):
    """Dry sound plus its echo. The result is as long as sound and room together unless tail says otherwise."""
    y = signal.fftconvolve(x, room)
    if tail is not None:
        y = y[: x.size + samples(tail)]
    y *= wet
    y[: x.size] += x
    return fades(y, 0.0, 0.05)


# --- Putting together -----------------------------------------------------------------------------

def place(out, x, at, gain=1.0):
    """Adds x to out at a time in seconds; whatever sticks out is cut."""
    i = samples(at) if at > 0 else 0
    m = min(x.size, out.size - i)
    if m > 0:
        out[i:i + m] += x[:m] * gain
    return out


def mix(*parts):
    """[(signal, start, gain)] to one signal that is long enough for all."""
    n = max(samples(at) + x.size if at > 0 else x.size for x, at, g in parts)
    out = np.zeros(n)
    for x, at, g in parts:
        place(out, x, at, g)
    return out


def level(x, rms=0.1):
    return x * (rms / (np.std(x) + 1e-12))


def unit(x):
    return x / (np.max(np.abs(x)) + 1e-12)


def loop(x, seconds=2.0):
    """Cuts the end off and blends it into the beginning with constant power. Works for one or two channels."""
    k = samples(seconds)
    n = x.shape[-1] - k
    a = np.sin(0.5 * np.pi * np.arange(k) / k)
    out = np.array(x[..., :n])
    out[..., :k] = out[..., :k] * a + x[..., n:] * a[::-1]
    return out


def stereo(left, right):
    return np.stack([left, right])
