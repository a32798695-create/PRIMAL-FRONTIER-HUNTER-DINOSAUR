"""Footsteps. A step is two contacts, heel and ball, and each of them shakes a crowd of small particles (Cook's stochastic
model): what differs between the grounds is the size, hardness and number of the particles and what the ground does below."""
import numpy as np

from lib.dsp import attack, butter, colored, curve, decay, drop, mix, modes, pitch, samples, scatter, svf, tick, white
from lib.registry import add


def thud(rng, f, t60, seconds=0.22):
    """Weight of the body on the ground."""
    n = samples(seconds)
    t = np.arange(n)
    return np.sin(2 * np.pi * np.cumsum(pitch([(0, f * 1.6), (0.15, f), (1, f * 0.8)], n)) / 44100) * decay(n, t60) * attack(n, 0.004) + 0.3 * butter(white(rng, n) * decay(n, t60 * 0.5), f * 4, "low")


def crush(rng, seconds, density, low, high, t60, loud=2.0, shape=((0, 0.2), (0.12, 1), (0.5, 0.35), (1, 0))):
    n = samples(seconds)
    kernels = [tick(rng, max(t60 * 2, 0.003), low * rng.uniform(0.8, 1.25), high * rng.uniform(0.8, 1.2), t60) for _ in range(6)]
    return scatter(rng, n, density * curve(shape, n), kernels, loud) * curve(shape, n) ** 0.5


def rub(rng, seconds, f, q, shape=((0, 0), (0.3, 1), (1, 0))):
    n = samples(seconds)
    return svf(colored(rng, n, -2), f, q, "band") * curve(shape, n)


def step(rng, heel, ball, gap):
    """Heel and ball of the foot, never twice the same."""
    return mix((heel, 0, rng.uniform(0.85, 1.1)), (ball, gap * rng.uniform(0.85, 1.2), rng.uniform(0.55, 0.85)))


def grass(rng, take):
    def part():
        return mix((rub(rng, 0.19, rng.uniform(2600, 3600), 0.8), 0, 0.9), (crush(rng, 0.17, 1500, 2200, 8000, 0.0025, 3), 0.01, 1.6), (thud(rng, 78, 0.10), 0, 0.55))
    return step(rng, part(), part(), 0.085)


def leaves(rng, take):
    """Dry litter: crisp breaks of very different strength."""
    def part():
        return mix((crush(rng, 0.24, 1900, 1400, 7500, 0.005, 3.2), 0, 2.4), (crush(rng, 0.20, 160, 700, 4200, 0.014, 2), 0.01, 1.4), (rub(rng, 0.2, 1900, 0.7), 0, 0.35), (thud(rng, 85, 0.09), 0, 0.5))
    return step(rng, part(), part(), 0.10)


def dirt(rng, take):
    def part():
        return mix((thud(rng, 92, 0.11), 0, 1.0), (crush(rng, 0.14, 700, 500, 3600, 0.006, 2.4), 0, 1.3), (rub(rng, 0.13, 800, 0.8), 0.005, 0.5))
    return step(rng, part(), part(), 0.08)


def mud(rng, take):
    """Press, squeeze, and the boot is pulled out again with a small pop."""
    n = samples(0.30)
    squeeze = svf(white(rng, n), pitch([(0, 420), (0.4, 900), (1, 340)], n), 3.5, "band") * curve([(0, 0), (0.2, 1), (0.6, 0.5), (1, 0)], n)
    bubbles = mix(*[(drop(rng, rng.uniform(260, 900), rng.uniform(0.02, 0.05), rng.uniform(0.3, 0.9), 0.09), rng.uniform(0.02, 0.28), rng.uniform(0.2, 0.7)) for _ in range(7)])
    pop = drop(rng, rng.uniform(190, 280), 0.05, 1.6, 0.1)
    return mix((thud(rng, 70, 0.10), 0, 0.9), (squeeze, 0.01, 0.9), (bubbles, 0, 0.7), (pop, rng.uniform(0.25, 0.32), 0.8))


def sand(rng, take):
    def part():
        return mix((rub(rng, 0.20, rng.uniform(1500, 2100), 0.6, ((0, 0), (0.18, 1), (0.5, 0.4), (1, 0))), 0, 1.2), (crush(rng, 0.18, 5200, 2500, 9000, 0.0015, 1.6), 0, 0.9), (thud(rng, 64, 0.08), 0, 0.45))
    return step(rng, part(), part(), 0.09)


def gravel(rng, take):
    def part():
        return mix((crush(rng, 0.22, 850, 1300, 6200, 0.009, 1.8), 0, 2.2), (crush(rng, 0.18, 130, 800, 2600, 0.02, 1.4), 0, 1.5), (thud(rng, 105, 0.07), 0, 0.5))
    return step(rng, part(), part(), 0.095)


def rock(rng, take):
    """Hard sole on stone, a few grains below it."""
    def part():
        n = samples(0.16)
        sole = modes(n, [240, 610, 1180, 2050, 3300], [0.035, 0.028, 0.022, 0.015, 0.010], [0.9, 1, 0.7, 0.5, 0.3], rng, 0.05)
        return mix((sole, 0, 0.9), (butter(white(rng, n) * decay(n, 0.008), [900, 7000], "band", 1), 0, 0.8), (crush(rng, 0.14, 320, 2400, 9000, 0.004, 2.2), 0.008, 0.9), (rub(rng, 0.10, 3200, 0.8), 0.01, 0.25))
    return step(rng, part(), part(), 0.085)


def water(rng, take):
    n = samples(0.55)
    burst = svf(white(rng, n), pitch([(0, 900), (0.15, 2600), (1, 1100)], n), 0.7, "band") * curve([(0, 0), (0.06, 1), (0.25, 0.35), (1, 0)], n)
    bubbles = mix(*[(drop(rng, rng.uniform(420, 2100), rng.uniform(0.015, 0.05), rng.uniform(0.2, 0.8), 0.08), abs(rng.normal(0.1, 0.13)), rng.uniform(0.1, 0.6)) for _ in range(26)])
    spray = crush(rng, 0.5, 900, 2500, 9000, 0.003, 2.5, ((0, 0), (0.15, 1), (1, 0)))
    return mix((burst, 0, 1.0), (bubbles, 0, 0.55), (spray, 0.03, 0.9), (thud(rng, 90, 0.08), 0, 0.5))


def boards(rng, take):
    """Planks of a dock: hollow, with a rare creak."""
    def part():
        n = samples(0.24)
        f = rng.uniform(112, 138)
        return mix((modes(n, [f, f * 1.9, f * 2.9, f * 4.6, f * 7.1], [0.11, 0.08, 0.06, 0.035, 0.02], [1, 0.8, 0.5, 0.35, 0.2], rng, 0.03), 0, 1.0), (butter(white(rng, n) * decay(n, 0.010), [500, 4000], "band", 1), 0, 0.5))
    x = step(rng, part(), part(), 0.09)
    if take % 3 == 2:
        n = samples(0.22)
        creak = svf(np.sign(np.sin(2 * np.pi * np.cumsum(pitch([(0, 70), (0.5, 120), (1, 90)], n)) / 44100)) * 1.0, pitch([(0, 700), (1, 1100)], n), 6, "band") * curve([(0, 0), (0.4, 1), (1, 0)], n)
        x = mix((x, 0, 1), (creak, 0.12, 0.25))
    return x


GROUNDS = {"grass": grass, "leaves": leaves, "dirt": dirt, "mud": mud, "sand": sand, "gravel": gravel, "rock": rock, "water": water, "wood": boards}
for name, make in GROUNDS.items():
    add("player.step." + name, make, takes=6, level=-24, volume=-7, pitch=0.06, size=4, range=45, voices=4, priority=2, quality=2)

# People of the camps and patrols, heard from outside.
add("npc.step", lambda rng, take: [dirt, leaves, grass, gravel][take % 4](rng, take), takes=8, level=-24, volume=-4, pitch=0.08, size=4, range=35, voices=4, priority=1, quality=2, bus="World")
