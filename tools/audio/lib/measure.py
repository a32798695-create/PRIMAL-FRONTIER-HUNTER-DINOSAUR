"""Numbers that stand in for ears: loudness after ITU-R BS.1770, peaks, clicks, loop seams, spectrum."""
import numpy as np
from scipy import signal

from .dsp import SR, samples


def _k_weight(x):
    """Head and low cut filters of BS.1770 for any sample rate."""
    out = x
    for f0, q, gain, kind in [(1681.974450955533, 0.7071752369554196, 3.999843853973347, "shelf"), (38.13547087602444, 0.5003270373238773, 0.0, "high")]:
        k = np.tan(np.pi * f0 / SR)
        if kind == "shelf":
            vh = 10 ** (gain / 20)
            vb = vh ** 0.4996667741545416
            a0 = 1 + k / q + k * k
            b = np.array([(vh + vb * k / q + k * k), 2 * (k * k - vh), (vh - vb * k / q + k * k)]) / a0
        else:
            a0 = 1 + k / q + k * k
            b = np.array([1.0, -2.0, 1.0]) / a0 * 1.0
        a = np.array([1.0, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])
        out = signal.lfilter(b, a, out, axis=-1)
    return out


def _blocks(x, window, hop):
    y = _k_weight(np.atleast_2d(x)) ** 2
    power = y.sum(axis=0)
    w = samples(window)
    if power.size < w:
        power = np.pad(power, (0, w - power.size))
    c = np.concatenate([[0.0], np.cumsum(power)])
    at = np.arange(0, power.size - w + 1, samples(hop))
    return (c[at + w] - c[at]) / w


def loudness(x):
    """Integrated loudness (LUFS) with the usual gates; for loops and music."""
    p = _blocks(x, 0.4, 0.1)
    p = p[p > 10 ** ((-70 + 0.691) / 10)]
    if p.size == 0:
        return -120.0
    gate = np.mean(p) * 0.1
    return float(-0.691 + 10 * np.log10(np.mean(p[p > gate]) + 1e-12))


def loudness_short(x, window=0.2):
    """Loudest 200 ms of a single sound."""
    return float(-0.691 + 10 * np.log10(np.max(_blocks(x, window, 0.01)) + 1e-12))


def peak_db(x):
    """Highest value between the samples (four times oversampled)."""
    y = signal.resample_poly(np.atleast_2d(x), 4, 1, axis=-1)
    return float(20 * np.log10(np.max(np.abs(y)) + 1e-12))


def crest_db(x):
    return peak_db(x) - float(10 * np.log10(np.mean(np.square(x)) + 1e-12))


def centroid(x):
    m = np.atleast_2d(x).mean(axis=0)
    f, p = signal.welch(m, SR, nperseg=min(4096, m.size))
    return float(np.sum(f * p) / (np.sum(p) + 1e-20))


def seam(x):
    """Step at the loop point compared with the usual step between neighbours. Above about 6 it clicks."""
    m = np.atleast_2d(x)
    d = np.abs(np.diff(m, axis=-1))
    jump = np.abs(m[:, 0] - m[:, -1])
    return float(np.max(jump / (np.quantile(d, 0.95, axis=-1) + 1e-9)))


def limit(x, ceiling_db=-1.0, release=0.06):
    """Look-ahead limiter: keeps peaks below the ceiling without clipping."""
    c = 10 ** (ceiling_db / 20)
    m = np.max(np.abs(np.atleast_2d(x)), axis=0)
    need = np.minimum(1.0, c / np.maximum(m, 1e-9))
    w = samples(0.002)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = minimum_filter1d(need, 2 * w + 1)
    # Recover slowly, fall at once.
    k = np.exp(-1.0 / (release * SR))
    g = _release(g, k)
    return x * uniform_filter1d(g, w)


def _release(g, k):
    from numba import njit
    global _release_jit
    try:
        return _release_jit(g, k)
    except NameError:
        @njit
        def run(g, k):
            out = np.empty_like(g)
            s = 1.0
            for i in range(g.size):
                s = min(g[i], 1.0 - (1.0 - s) * k)
                out[i] = s
            return out
        _release_jit = run
        return run(g, k)
