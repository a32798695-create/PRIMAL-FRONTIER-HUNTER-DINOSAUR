"""Voices of the twelve species. Every species has one idea that carries all its calls:

velociraptor  chatter and a torn screech          carnotaurus     bark that breaks over
dilophosaurus hoot, rattle, spit                  allosaurus      roar with a scream inside
pachycephalo. bleat, grunt, snort                 ankylosaurus    closed-mouth boom and gurgle
parasaurolo.  a horn: the crest is a tube         spinosaurus     crocodile rumble and steam
stegosaurus   hoarse croak                        tyrannosaurus   chest, scream and breath in three storeys
triceratops   bull bellow after a snort           brachiosaurus   slow whale song
"""
import numpy as np

from lib.dsp import (SR, attack, butter, colored, curve, decay, drive, drop, fades, forest_room, formants, glottis, in_room, mix, modes, peak, pitch,
                     rough, samples, scatter, shelf, svf, tick, tract, wander, white)
from lib.registry import add
from lib.throat import footfall, fry, hiss, jaws, sigh, snort, voice

SWELL = ((0, 0), (0.08, 0.9), (0.35, 1), (0.75, 0.75), (1, 0))
STAB = ((0, 0), (0.05, 1), (0.5, 0.8), (1, 0))
MOAN = ((0, 0), (0.25, 1), (0.7, 0.7), (1, 0))


def outside(rng, x, wet=0.16, seconds=1.6):
    """A little air between the animal and the microphone. The reverb of the territory comes from the game.
    The range around 1-3 kHz is lifted: a phone plays nothing below 250 Hz, the size has to be heard in the overtones."""
    x = peak(shelf(x, 650, 4.5), 1700, 2.5, 0.7)
    return in_room(x, forest_room(rng, seconds, 1.2, 18, 0.35), wet, 0.9)


# --- velociraptor ---------------------------------------------------------------------------------

class Raptor:
    mass, claws = 85, 0.5
    clicks = [(1180, 150, 1.0), (2350, 260, 0.8), (3900, 420, 0.5)]

    def idle(self, rng, take):
        if take == 0:
            return mix((fry(rng, 0.75, [(0, 13), (0.5, 25), (1, 11)], self.clicks, irregular=0.10), 0.0, 1.0), (voice(rng, 0.16, [(0, 430), (1, 620)], 0.34, breath=0.3, amp=STAB), 0.80, 0.5))
        if take == 1:
            a = voice(rng, 0.17, [(0, 480), (0.6, 790), (1, 700)], 0.34, 0.3, STAB, breath=0.2, soft=True)
            b = voice(rng, 0.24, [(0, 560), (0.4, 880), (1, 520)], 0.34, 0.4, STAB, breath=0.2, soft=True)
            return mix((a, 0, 0.8), (b, 0.24, 1.0))
        return mix((fry(rng, 1.1, [(0, 26), (0.5, 31), (1, 22)], [(620, 120, 1.0), (1400, 240, 0.7), (2900, 500, 0.3)], MOAN, 0.07), 0, 1.0))

    def alert(self, rng, take):
        a = voice(rng, 0.20, [(0, 340), (0.5, 560), (1, 450)], 0.34, 0.5, STAB, double=0.3, rasp=0.3, breath=0.3)
        b = voice(rng, 0.34, [(0, 620), (0.35, 1240), (0.8, 1130), (1, 760)], 0.33, [(0, 0.2), (0.4, 1), (1, 0.3)], STAB, double=0.25, rasp=0.35, breath=0.3)
        return outside(rng, mix((a, 0, 0.7), (b, 0.19, 1.0), (fry(rng, 0.4, 20 + 4 * take, self.clicks), 0.60, 0.5)))

    def roar(self, rng, take):
        s = 1.15 + 0.15 * take
        f = [(0, 480), (0.10, 1010), (0.30, 930), (0.62, 1040 - 90 * take), (0.85, 690), (1, 360)]
        scream = voice(rng, s, f, 0.33, [(0, 0.2), (0.15, 1), (0.8, 0.8), (1, 0.2)], SWELL, double=[(0, 0.1), (0.3, 0.6), (0.6, 0.85), (1, 0.4)], jitter=0.03, rasp=0.55, rasp_rate=68, breath=0.45, grit=2.6)
        second = voice(rng, s, [(p, v * 1.47) for p, v in f], 0.30, 0.9, SWELL, jitter=0.05, rasp=0.7, rasp_rate=90, breath=0.3, grit=2.2)
        growl = voice(rng, s, [(0, 110), (0.3, 165), (1, 95)], 0.42, 0.7, SWELL, double=0.5, jitter=0.05, rasp=0.5, breath=0.5)
        air = hiss(rng, s, [(3300, 1200, 1.0), (6200, 2400, 0.8)], SWELL, (46, 0.5))
        return outside(rng, mix((scream, 0, 1.0), (second, 0.01, 0.34), (growl, 0, 0.42), (air, 0, 0.30)))

    def attack(self, rng, take):
        f = [(0, 290), (0.3, 720 - 60 * take), (0.7, 560), (1, 330)]
        return mix((voice(rng, 0.36, f, 0.36, 0.9, STAB, double=0.7, jitter=0.05, rasp=0.7, rasp_rate=75, breath=0.6, grit=3), 0, 1.0), (hiss(rng, 0.34, [(3000, 1500, 1), (6500, 3000, 0.7)], STAB), 0, 0.4), (jaws(rng, 0.8), 0.29, 0.8))

    def hurt(self, rng, take):
        return voice(rng, 0.30, [(0, 760), (0.25, 1480), (0.6, 1150), (1, 600)], 0.32, 0.9, STAB, double=0.3, jitter=0.04, rasp=0.4, breath=0.35, grit=2)

    def death(self, rng, take):
        a = voice(rng, 1.5, [(0, 820), (0.12, 1060), (0.5, 560), (1, 170)], 0.34, [(0, 0.9), (1, 0.2)], ((0, 0), (0.05, 1), (0.5, 0.6), (1, 0)), double=[(0, 0.2), (1, 0.9)], jitter=[(0, 0.02), (1, 0.12)], rasp=0.5, breath=[(0, 0.3), (1, 1.0)])
        return outside(rng, mix((a, 0, 1.0), (fry(rng, 0.8, [(0, 22), (1, 8)], self.clicks, ((0, 0), (0.2, 1), (1, 0))), 1.25, 0.4), (sigh(rng, 0.9, 0.5), 1.5, 0.4)))


# --- dilophosaurus --------------------------------------------------------------------------------

class Dilophosaur:
    mass, claws = 400, 0.45

    def hoot(self, rng, seconds, f):
        return voice(rng, seconds, f, 0.55, 0.2, MOAN, soft=True, breath=0.25, drift=0.01, vibrato=(6.0, 0.012), dry=0.03, low=1500)

    def rattle(self, rng, seconds, f0, f1, amp):
        """The skin of the frill trembles: dry noise in quick equal beats."""
        return hiss(rng, seconds, [(2600, 1300, 0.9), (5200, 2000, 1.0), (8800, 3000, 0.6)], amp, ((f0 + f1) / 2, 0.97), 0.0)

    def idle(self, rng, take):
        if take == 1:
            return mix((self.rattle(rng, 0.9, 24, 30, MOAN), 0, 0.5), (self.hoot(rng, 0.45, [(0, 210), (1, 180)]), 0.55, 0.7))
        return mix((self.hoot(rng, 0.55, [(0, 205), (0.3, 250 + 20 * take), (1, 188)]), 0, 1.0), (self.hoot(rng, 0.40, [(0, 235), (1, 176)]), 0.68, 0.6))

    def alert(self, rng, take):
        return mix((self.rattle(rng, 1.25, 30, 44, ((0, 0), (0.6, 0.7), (0.9, 1), (1, 0))), 0, 1.0), (self.hoot(rng, 0.38, [(0, 260), (0.5, 400 + 30 * take), (1, 330)]), 0.15, 0.9), (self.hoot(rng, 0.42, [(0, 300), (0.5, 470), (1, 350)]), 0.62, 0.9))

    def roar(self, rng, take):
        s = 1.5
        flutter = 27 + 3 * take
        n = samples(s)
        t = np.arange(n) / SR
        scream = voice(rng, s, [(0, 330), (0.15, 690), (0.5, 620), (0.8, 740), (1, 400)], 0.5, [(0, 0.2), (0.2, 1), (1, 0.4)], SWELL, double=0.4, jitter=0.03, rasp=0.4, breath=0.5, grit=2.4)
        scream *= 1 - 0.75 * (0.5 + 0.5 * np.sin(2 * np.pi * flutter * t)) ** 2
        return outside(rng, mix((scream, 0, 1.0), (self.rattle(rng, s, flutter, flutter + 12, SWELL), 0, 0.5), (voice(rng, s, [(0, 120), (0.4, 170), (1, 100)], 0.62, 0.6, SWELL, double=0.4, rasp=0.4, breath=0.5), 0, 0.4)))

    def attack(self, rng, take):
        return mix((fry(rng, 0.24, [(0, 34), (1, 60)], [(700, 200, 1), (1900, 500, 0.8)], ((0, 0), (1, 1))), 0, 0.7), (hiss(rng, 0.34, [(1700, 900, 1.0), (4300, 2000, 1.0), (7800, 3000, 0.6)], ((0, 0), (0.04, 1), (0.3, 0.45), (1, 0)), slope=0.0), 0.23, 1.3), (jaws(rng, 1.0), 0.22, 0.4))

    def hurt(self, rng, take):
        return voice(rng, 0.36, [(0, 420), (0.3, 760), (1, 330)], 0.5, 0.8, STAB, double=0.4, rasp=0.5, breath=0.5, grit=2)

    def death(self, rng, take):
        return outside(rng, mix((voice(rng, 1.7, [(0, 520), (0.15, 690), (1, 120)], 0.55, [(0, 0.8), (1, 0.1)], ((0, 0), (0.06, 1), (0.5, 0.6), (1, 0)), double=0.5, rasp=0.5, breath=[(0, 0.4), (1, 1.2)]), 0, 1.0), (self.rattle(rng, 1.3, 30, 9, ((0, 0), (0.1, 1), (1, 0))), 1.2, 0.4)))


# --- pachycephalosaurus ---------------------------------------------------------------------------

class Dome:
    mass, claws = 420, 0.35

    def bleat(self, rng, seconds, f, shake=13.0, amp=SWELL, **more):
        n = samples(seconds)
        x = voice(rng, seconds, f, 0.62, 0.45, amp, **{**dict(breath=0.3, rasp=0.25, double=0.2, damping=0.12), **more})
        return x * (1 - 0.55 * (0.5 + 0.5 * np.sin(2 * np.pi * shake * np.arange(n) / SR * (1 + 0.03 * rng.standard_normal()))) ** 1.5)

    def idle(self, rng, take):
        if take == 2:
            return snort(rng, 1.15)
        return mix((voice(rng, 0.22, [(0, 120), (1, 150)], 0.62, 0.2, STAB, breath=0.5, low=1600), 0, 1.0), (voice(rng, 0.26, [(0, 135), (1, 112)], 0.62, 0.2, STAB, breath=0.5, low=1600), 0.33 + 0.1 * take, 0.8))

    def alert(self, rng, take):
        return mix((snort(rng, 1.0, 0.25), 0, 0.7), (self.bleat(rng, 0.7, [(0, 210), (0.3, 300), (1, 240)], 15), 0.28, 1.0))

    def roar(self, rng, take):
        return outside(rng, mix((self.bleat(rng, 1.25, [(0, 160), (0.2, 270 + 15 * take), (0.7, 240), (1, 130)], 12, double=0.55, rasp=0.5, grit=2.5), 0, 1.0), (voice(rng, 1.2, [(0, 85), (0.3, 120), (1, 75)], 0.7, 0.6, SWELL, double=0.5, breath=0.4), 0, 0.5)))

    def attack(self, rng, take):
        n = samples(0.25)
        skull = modes(n, [310, 640, 1150, 1900], [0.07, 0.05, 0.03, 0.02], [1, 0.8, 0.5, 0.3], rng, 0.04)
        return mix((voice(rng, 0.3, [(0, 150), (0.5, 230), (1, 170)], 0.62, 0.7, STAB, double=0.5, rasp=0.6, breath=0.6, grit=3), 0, 0.9), (skull, 0.24, 1.0))

    def hurt(self, rng, take):
        return self.bleat(rng, 0.42, [(0, 280), (0.3, 430), (1, 220)], 17, STAB, rasp=0.4)

    def death(self, rng, take):
        return outside(rng, mix((self.bleat(rng, 1.6, [(0, 290), (0.2, 330), (1, 90)], 9, ((0, 0), (0.06, 1), (0.6, 0.5), (1, 0)), double=0.6), 0, 1.0), (sigh(rng, 1.0, 1.0), 1.2, 0.5)))


# --- parasaurolophus ------------------------------------------------------------------------------

class Crest:
    """The bony tube in the crest is a wind instrument three metres long. Lips and throat drive it like a trombone: the pitch
    likes to sit on the resonances and jumps between them."""
    mass, claws = 2700, 0.0
    tube = 43.0

    def horn(self, rng, seconds, f0, amp=MOAN, bright=1.0, growl=0.0, breath=0.10, vib=0.010):
        n = samples(seconds)
        t = np.arange(n) / SR
        level = np.maximum(curve(amp, n), 0.0)
        f = pitch(f0, n) * (1 + vib * np.sin(2 * np.pi * 4.6 * t + rng.uniform(0, 6)) * np.minimum(t / 0.5, 1)) * (1 + 0.006 * wander(rng, n, 5)) * rng.uniform(0.98, 1.02)
        src, flow = glottis(rng, f, growl, 0.006 + 0.03 * growl, 0.05, 0.42, 0.78)
        # Loud notes open the lips further: the sound gets brighter with the level, as in brass.
        src = svf(src, 260 + 2400 * bright * level ** 1.5, 0.7)
        src += breath * white(rng, n) * (0.3 + flow)
        bands = [(self.tube * k, 9 + 2.2 * k, 1.0 / (1 + 0.05 * k)) for k in range(1, 24)]
        y = formants(src, bands)
        y = y / (np.std(y) + 1e-9) + 0.25 * src
        y = peak(peak(y, 310, 4, 1.2), 820, 4, 1.5)
        return drive(y * level, 1.4)

    def idle(self, rng, take):
        if take == 2:
            return mix((snort(rng, 1.5, 0.4), 0, 0.5), (self.horn(rng, 0.9, [(0, 92), (1, 84)], bright=0.25), 0.35, 1.0))
        return self.horn(rng, 1.25 + 0.3 * take, [(0, 84), (0.3, 89 + 9 * take), (1, 80)], bright=0.3)

    def alert(self, rng, take):
        top = 172.0 if take == 0 else 194.0
        return outside(rng, self.horn(rng, 1.05, [(0, 128), (0.38, 131), (0.46, top), (0.9, top), (1, top * 0.94)], ((0, 0), (0.07, 0.8), (0.4, 0.7), (0.5, 1), (0.85, 0.8), (1, 0)), 1.0), 0.25, 2.0)

    def roar(self, rng, take):
        melody = [[(0, 86), (0.12, 129), (0.34, 129), (0.40, 172), (0.68, 174), (0.76, 129), (1, 88)],
                  [(0, 108), (0.08, 172), (0.30, 172), (0.36, 215), (0.55, 215), (0.62, 172), (0.85, 168), (1, 110)],
                  [(0, 86), (0.20, 88), (0.28, 129), (0.60, 131), (0.66, 108), (1, 84)]][take]
        s = [2.9, 2.4, 3.2][take]
        main = self.horn(rng, s, melody, ((0, 0), (0.08, 0.9), (0.4, 1), (0.8, 0.8), (1, 0)), 1.3, 0.12)
        under = self.horn(rng, s, [(p, v * 0.5) for p, v in melody], ((0, 0), (0.2, 1), (1, 0)), 0.5)
        return outside(rng, mix((main, 0, 1.0), (under, 0.02, 0.45)), 0.32, 2.4)

    def attack(self, rng, take):
        return mix((self.horn(rng, 0.6, [(0, 129), (0.2, 205 + 10 * take), (1, 150)], STAB, 1.6, 0.6, 0.4, 0.0), 0, 1.0), (voice(rng, 0.5, [(0, 150), (0.4, 230), (1, 130)], 1.0, 0.8, STAB, double=0.5, rasp=0.5, breath=0.4), 0, 0.35))

    def hurt(self, rng, take):
        return self.horn(rng, 0.55, [(0, 215), (0.25, 330), (0.6, 290), (1, 190)], STAB, 1.5, 0.35, 0.3, 0.02)

    def death(self, rng, take):
        return outside(rng, mix((self.horn(rng, 2.5, [(0, 172), (0.15, 205), (0.5, 129), (1, 52)], ((0, 0), (0.06, 1), (0.5, 0.7), (1, 0)), 1.1, 0.25, 0.3, 0.02), 0, 1.0), (sigh(rng, 1.3, 1.7), 2.0, 0.4)), 0.3, 2.2)


# --- stegosaurus ----------------------------------------------------------------------------------

class Plates:
    mass, claws = 5000, 0.0

    def croak(self, rng, seconds, f, amp=SWELL, mouth=0.4, **more):
        return voice(rng, seconds, f, 1.05, mouth, amp, **{**dict(double=0.55, jitter=0.05, rasp=0.45, rasp_rate=38, breath=0.45, chest=(74, 5), grit=2.0, damping=0.11), **more})

    def idle(self, rng, take):
        if take == 2:
            return mix((snort(rng, 1.7, 0.5), 0, 1.0), (sigh(rng, 0.9, 1.6), 0.3, 0.5))
        return self.croak(rng, 0.75 + 0.3 * take, [(0, 52), (0.4, 66), (1, 48)], MOAN, 0.15, low=1300)

    def alert(self, rng, take):
        return mix((self.croak(rng, 0.35, [(0, 70), (0.5, 98), (1, 82)], STAB), 0, 0.9), (self.croak(rng, 0.6, [(0, 78), (0.4, 118), (1, 74)], STAB, 0.6), 0.45, 1.0))

    def roar(self, rng, take):
        s = 1.9 + 0.2 * take
        f = [(0, 56), (0.25, 104 + 8 * take), (0.6, 92), (1, 50)]
        return outside(rng, mix((self.croak(rng, s, f, SWELL, [(0, 0.1), (0.3, 0.9), (1, 0.2)]), 0, 1.0), (voice(rng, s, [(p, v * 2.98) for p, v in f], 0.95, 0.8, SWELL, double=0.3, rasp=0.5, breath=0.5), 0.02, 0.32)), 0.2)

    def attack(self, rng, take):
        return self.croak(rng, 0.65, [(0, 76), (0.3, 128), (1, 84)], STAB, 0.8, rasp=0.6, grit=3)

    def hurt(self, rng, take):
        return self.croak(rng, 0.6, [(0, 110), (0.25, 176), (1, 92)], STAB, 0.8)

    def death(self, rng, take):
        return outside(rng, mix((self.croak(rng, 2.4, [(0, 96), (0.15, 122), (1, 34)], ((0, 0), (0.06, 1), (0.6, 0.55), (1, 0)), [(0, 0.8), (1, 0.1)]), 0, 1.0), (sigh(rng, 1.6, 2.0), 1.9, 0.6)), 0.2)


# --- triceratops ----------------------------------------------------------------------------------

class Horns:
    mass, claws = 8200, 0.0

    def bellow(self, rng, seconds, f, amp=SWELL, mouth=0.5, **more):
        x = voice(rng, seconds, f, 1.28, mouth, amp, **{**dict(double=0.45, jitter=0.025, rasp=0.35, rasp_rate=31, breath=0.3, chest=(66, 6), grit=2.2, count=14), **more})
        # Nasal cavity: a narrow hum and a hole above it.
        return peak(peak(x, 285, 5, 2.5), 560, -6, 2.0)

    def idle(self, rng, take):
        if take == 0:
            return mix((snort(rng, 1.9, 0.55), 0, 1.0), (self.bellow(rng, 0.5, [(0, 58), (1, 50)], MOAN, 0.1, low=900), 0.35, 0.6))
        return self.bellow(rng, 0.9 + 0.25 * take, [(0, 54), (0.35, 68), (1, 50)], MOAN, 0.15, low=1100, rasp=0.2)

    def alert(self, rng, take):
        return mix((snort(rng, 1.6, 0.35), 0, 1.0), (snort(rng, 1.7, 0.3), 0.42, 0.8), (self.bellow(rng, 0.7, [(0, 74), (0.4, 112), (1, 84)], STAB), 0.62 + 0.1 * take, 0.9))

    def roar(self, rng, take):
        s = 2.1 + 0.25 * take
        f = [(0, 62), (0.18, 128), (0.45, 118 + 10 * take), (0.7, 132), (1, 54)]
        main = self.bellow(rng, s, f, ((0, 0), (0.10, 0.85), (0.45, 1), (0.75, 0.85), (1, 0)), [(0, 0.1), (0.25, 0.9), (0.8, 0.8), (1, 0.1)], double=[(0, 0.2), (0.4, 0.7), (1, 0.5)])
        edge = voice(rng, s, [(p, v * 2.52) for p, v in f], 1.1, 0.9, SWELL, double=0.5, jitter=0.04, rasp=0.6, rasp_rate=58, breath=0.6, grit=2.5)
        return outside(rng, mix((snort(rng, 1.9, 0.4), 0, 0.5), (main, 0.25, 1.0), (edge, 0.27, 0.34)), 0.22)

    def attack(self, rng, take):
        return mix((self.bellow(rng, 0.7, [(0, 90), (0.25, 158 + 8 * take), (1, 96)], STAB, 0.9, rasp=0.6, grit=3), 0, 1.0), (snort(rng, 1.6, 0.4), 0.05, 0.5))

    def hurt(self, rng, take):
        return self.bellow(rng, 0.65, [(0, 130), (0.25, 212), (1, 105)], STAB, 0.9, rasp=0.5)

    def death(self, rng, take):
        return outside(rng, mix((self.bellow(rng, 2.6, [(0, 118), (0.15, 148), (0.5, 90), (1, 33)], ((0, 0), (0.05, 1), (0.6, 0.55), (1, 0)), [(0, 0.9), (1, 0.1)], double=[(0, 0.3), (1, 0.9)]), 0, 1.0), (sigh(rng, 1.8, 2.2), 2.1, 0.6)), 0.22)


# --- carnotaurus ----------------------------------------------------------------------------------

class Bull:
    mass, claws = 1900, 0.5

    def bark(self, rng, seconds, f, amp=STAB, **more):
        return voice(rng, seconds, f, 0.78, [(0, 0.1), (0.3, 1), (1, 0.4)], amp, **{**dict(double=0.6, jitter=0.05, rasp=0.6, rasp_rate=62, breath=0.5, chest=(95, 5), grit=3.0), **more})

    def idle(self, rng, take):
        return mix((fry(rng, 0.9, [(0, 24), (0.5, 33 + 3 * take), (1, 20)], [(190, 50, 1.0), (430, 100, 0.8), (980, 220, 0.5)], MOAN, 0.12), 0, 1.0), (sigh(rng, 0.7, 1.1), 0.5, 0.4))

    def alert(self, rng, take):
        return mix((self.bark(rng, 0.28, [(0, 130), (0.4, 205), (1, 150)]), 0, 1.0), (self.bark(rng, 0.34, [(0, 140), (0.4, 225 + 15 * take), (1, 130)]), 0.40, 0.95))

    def roar(self, rng, take):
        s = 1.35
        f = [(0, 112), (0.15, 214), (0.5, 196 + 12 * take), (0.85, 150), (1, 92)]
        scream = voice(rng, s, [(p, v * 2.9) for p, v in f], 0.7, 1.0, SWELL, double=0.5, jitter=0.05, rasp=0.7, rasp_rate=80, breath=0.6, grit=2.6)
        return outside(rng, mix((self.bark(rng, 0.24, [(0, 120), (0.5, 190), (1, 140)]), 0, 0.7), (self.bark(rng, s, f, SWELL), 0.30, 1.0), (scream, 0.31, 0.38), (hiss(rng, 0.8, [(900, 500, 1), (2600, 1200, 0.5)], MOAN), 1.35, 0.3)), 0.2)

    def attack(self, rng, take):
        return mix((self.bark(rng, 0.36, [(0, 150), (0.3, 262 - 14 * take), (1, 170)], grit=4), 0, 1.0), (jaws(rng, 1.5), 0.30, 0.8))

    def hurt(self, rng, take):
        return self.bark(rng, 0.42, [(0, 230), (0.25, 390), (1, 180)], rasp=0.5)

    def death(self, rng, take):
        return outside(rng, mix((self.bark(rng, 1.8, [(0, 210), (0.12, 250), (1, 46)], ((0, 0), (0.05, 1), (0.5, 0.6), (1, 0)), double=[(0, 0.4), (1, 0.95)]), 0, 1.0), (sigh(rng, 1.3, 1.5), 1.4, 0.6)), 0.2)


# --- allosaurus -----------------------------------------------------------------------------------

class Hatchet:
    mass, claws = 2300, 0.5

    def body(self, rng, seconds, f, amp=SWELL, **more):
        return voice(rng, seconds, f, 0.98, [(0, 0.1), (0.25, 0.95), (1, 0.3)], amp, **{**dict(double=0.5, jitter=0.035, rasp=0.5, rasp_rate=48, breath=0.45, chest=(80, 5), grit=2.6), **more})

    def scream(self, rng, seconds, f, amp=SWELL):
        return voice(rng, seconds, f, 0.55, 1.0, amp, double=0.35, jitter=0.03, rasp=0.5, rasp_rate=72, breath=0.45, grit=2.4)

    def idle(self, rng, take):
        return mix((fry(rng, 1.2, [(0, 19), (0.5, 28), (1, 16)], [(140, 40, 1.0), (330, 80, 0.8), (760, 170, 0.5), (1700, 400, 0.25)], MOAN, 0.14), 0, 1.0), (sigh(rng, 0.9, 1.4), 0.7, 0.45)) if take != 1 else self.body(rng, 0.9, [(0, 72), (0.4, 92), (1, 64)], MOAN, low=1200)

    def alert(self, rng, take):
        return mix((self.body(rng, 0.7, [(0, 92), (0.4, 146), (1, 104)], STAB), 0, 1.0), (self.scream(rng, 0.45, [(0, 330), (0.5, 520 + 40 * take), (1, 400)], STAB), 0.06, 0.35))

    def roar(self, rng, take):
        s = 1.9 + 0.15 * take
        f = [(0, 82), (0.15, 168), (0.45, 156), (0.75, 128 + 8 * take), (1, 66)]
        return outside(rng, mix((self.body(rng, s, f), 0, 1.0), (self.scream(rng, s * 0.85, [(0, 360), (0.15, 640), (0.5, 590), (0.8, 430), (1, 300)]), 0.03, 0.42), (hiss(rng, 1.0, [(700, 400, 1), (2100, 1000, 0.6), (5200, 2400, 0.3)], MOAN, (30, 0.4)), s - 0.4, 0.35)), 0.22)

    def attack(self, rng, take):
        return mix((self.body(rng, 0.5, [(0, 120), (0.3, 214 - 10 * take), (1, 130)], STAB, grit=3.4), 0, 1.0), (self.scream(rng, 0.4, [(0, 420), (0.4, 700), (1, 480)], STAB), 0, 0.35), (jaws(rng, 1.7), 0.42, 0.8))

    def hurt(self, rng, take):
        return mix((self.scream(rng, 0.5, [(0, 480), (0.25, 860), (1, 400)], STAB), 0, 0.7), (self.body(rng, 0.5, [(0, 170), (0.3, 250), (1, 130)], STAB), 0, 0.8))

    def death(self, rng, take):
        return outside(rng, mix((self.body(rng, 2.2, [(0, 160), (0.15, 190), (1, 38)], ((0, 0), (0.05, 1), (0.55, 0.6), (1, 0)), double=[(0, 0.4), (1, 0.95)]), 0, 1.0), (self.scream(rng, 1.3, [(0, 560), (0.2, 640), (1, 220)], ((0, 0), (0.05, 1), (1, 0))), 0, 0.3), (sigh(rng, 1.5, 1.8), 1.7, 0.6)), 0.22)


# --- ankylosaurus ---------------------------------------------------------------------------------

class Armour:
    mass, claws = 6000, 0.0

    def boom(self, rng, seconds, f, amp=MOAN, low=520, **more):
        return voice(rng, seconds, f, 1.15, 0.0, amp, **{**dict(soft=True, double=0.2, breath=0.3, chest=(58, 7), low=low, damping=0.07, drift=0.01), **more})

    def gurgle(self, rng, seconds, amp=MOAN):
        return fry(rng, seconds, [(0, 11), (0.5, 17), (1, 9)], [(118, 34, 1.0), (290, 70, 0.8), (640, 150, 0.45), (1350, 320, 0.2)], amp, 0.22, 0.3)

    def idle(self, rng, take):
        return mix((self.boom(rng, 1.1 + 0.2 * take, [(0, 50), (0.4, 61), (1, 46)]), 0, 1.0), (self.gurgle(rng, 1.0), 0.25, 0.6))

    def alert(self, rng, take):
        return mix((snort(rng, 2.0, 0.4), 0, 0.9), (self.boom(rng, 0.55, [(0, 62), (0.5, 84), (1, 70)], STAB, 900), 0.4, 1.0), (self.boom(rng, 0.6, [(0, 66), (0.5, 92 + 5 * take), (1, 62)], STAB, 900), 1.0, 1.0))

    def roar(self, rng, take):
        s = 2.2
        open_ = voice(rng, s, [(0, 52), (0.3, 88 + 5 * take), (0.7, 78), (1, 44)], 1.15, [(0, 0), (0.35, 0.7), (1, 0.05)], SWELL, double=0.7, jitter=0.05, rasp=0.5, rasp_rate=27, breath=0.5, chest=(60, 6), grit=2.4)
        return outside(rng, mix((open_, 0, 1.0), (self.boom(rng, s, [(0, 50), (0.3, 62), (1, 42)], SWELL), 0, 0.6), (self.gurgle(rng, 1.4), 1.0, 0.6)), 0.2)

    def attack(self, rng, take):
        return voice(rng, 0.6, [(0, 80), (0.3, 126), (1, 82)], 1.1, 0.7, STAB, double=0.7, jitter=0.05, rasp=0.6, rasp_rate=40, breath=0.6, chest=(66, 5), grit=3)

    def hurt(self, rng, take):
        return voice(rng, 0.7, [(0, 104), (0.3, 158), (1, 84)], 1.1, 0.5, STAB, double=0.5, rasp=0.5, breath=0.5, chest=(66, 4), grit=2)

    def death(self, rng, take):
        return outside(rng, mix((voice(rng, 2.3, [(0, 92), (0.2, 108), (1, 30)], 1.15, [(0, 0.6), (1, 0)], ((0, 0), (0.06, 1), (0.6, 0.6), (1, 0)), double=0.6, rasp=0.5, breath=0.5, chest=(58, 6)), 0, 1.0), (self.gurgle(rng, 1.8, ((0, 0), (0.2, 1), (1, 0))), 1.6, 0.6)), 0.2)


# --- spinosaurus ----------------------------------------------------------------------------------

class Sail:
    mass, claws = 7400, 0.4
    throat = [(88, 26, 1.0), (205, 48, 0.9), (410, 90, 0.6), (820, 190, 0.4), (1900, 500, 0.2)]

    def rumble(self, rng, seconds, rate, amp=MOAN):
        """Crocodile bellow: the whole flank shakes, every pulse can be heard."""
        return fry(rng, seconds, rate, self.throat, amp, 0.07, 0.25)

    def steam(self, rng, seconds, amp=MOAN):
        return hiss(rng, seconds, [(620, 420, 1.0), (1700, 900, 0.8), (4200, 2200, 0.5)], amp, (0, 0), -1.5)

    def idle(self, rng, take):
        return mix((self.rumble(rng, 1.5 + 0.2 * take, [(0, 15), (0.4, 23), (1, 13)]), 0, 1.0), (self.steam(rng, 0.9), 1.1, 0.25))

    def alert(self, rng, take):
        return mix((self.steam(rng, 1.1, ((0, 0), (0.1, 1), (0.7, 0.8), (1, 0))), 0, 0.9), (self.rumble(rng, 1.0, [(0, 20), (1, 34)], ((0, 0), (0.7, 1), (1, 0))), 0.1, 0.8))

    def roar(self, rng, take):
        s = 2.5 + 0.2 * take
        f = [(0, 46), (0.2, 96), (0.55, 84 + 6 * take), (1, 40)]
        body = voice(rng, s, f, 1.55, [(0, 0.1), (0.25, 0.9), (1, 0.2)], SWELL, double=0.75, jitter=0.045, rasp=0.5, rasp_rate=36, breath=0.5, chest=(58, 7), grit=2.8, count=16)
        edge = voice(rng, s * 0.8, [(0, 210), (0.2, 340), (0.6, 300), (1, 170)], 0.9, 1.0, SWELL, double=0.6, jitter=0.05, rasp=0.7, rasp_rate=64, breath=0.8, grit=2.6)
        return outside(rng, mix((body, 0, 1.0), (self.rumble(rng, s, [(0, 18), (0.4, 29), (1, 12)], SWELL), 0, 0.6), (edge, 0.05, 0.34), (self.steam(rng, 1.3), s - 0.6, 0.4)), 0.24, 2.0)

    def attack(self, rng, take):
        return mix((voice(rng, 0.55, [(0, 84), (0.3, 152), (1, 88)], 1.5, 0.9, STAB, double=0.7, jitter=0.05, rasp=0.6, breath=0.7, chest=(62, 6), grit=3.4), 0, 1.0), (self.steam(rng, 0.4, STAB), 0, 0.4), (jaws(rng, 2.6), 0.46, 1.0))

    def hurt(self, rng, take):
        return mix((voice(rng, 0.65, [(0, 150), (0.25, 236), (1, 98)], 1.4, 0.9, STAB, double=0.5, rasp=0.5, breath=0.6, chest=(70, 5), grit=2.4), 0, 1.0), (self.steam(rng, 0.5, STAB), 0.1, 0.4))

    def death(self, rng, take):
        return outside(rng, mix((voice(rng, 2.5, [(0, 110), (0.15, 132), (1, 30)], 1.55, [(0, 0.9), (1, 0.1)], ((0, 0), (0.05, 1), (0.6, 0.6), (1, 0)), double=0.7, rasp=0.5, breath=0.6, chest=(58, 6)), 0, 1.0), (self.rumble(rng, 2.0, [(0, 20), (1, 7)], ((0, 0), (0.2, 1), (1, 0))), 1.6, 0.7), (self.steam(rng, 1.8), 2.2, 0.4)), 0.22)


# --- tyrannosaurus rex ----------------------------------------------------------------------------

class Tyrant:
    """Three storeys: a chest below 90 Hz that is felt, a torn voice around 200-900 Hz that small loudspeakers can play, and air."""
    mass, claws = 8600, 0.35

    def chest(self, rng, seconds, f, amp=SWELL, **more):
        return voice(rng, seconds, f, 1.85, [(0, 0.05), (0.2, 0.9), (0.75, 0.8), (1, 0.1)], amp, **{**dict(double=0.7, jitter=0.03, rasp=0.4, rasp_rate=26, breath=0.35, chest=(52, 8), grit=2.8, count=18), **more})

    def torn(self, rng, seconds, f, amp=SWELL, **more):
        return voice(rng, seconds, f, 0.82, [(0, 0.2), (0.2, 1), (1, 0.3)], amp, **{**dict(double=[(0, 0.2), (0.25, 0.6), (0.6, 0.9), (1, 0.6)], jitter=0.045, rasp=0.75, rasp_rate=57, breath=0.55, grit=3.0), **more})

    def air(self, rng, seconds, amp=MOAN):
        return hiss(rng, seconds, [(430, 300, 1.0), (1250, 700, 0.8), (3100, 1700, 0.45)], amp, (24, 0.35), -2.0)

    def rattle(self, rng, seconds, rate, amp=MOAN):
        return fry(rng, seconds, rate, [(72, 22, 1.0), (165, 40, 1.0), (350, 80, 0.7), (760, 180, 0.45), (1600, 420, 0.2)], amp, 0.13, 0.3)

    def idle(self, rng, take):
        if take == 0:
            return mix((self.rattle(rng, 1.8, [(0, 12), (0.45, 21), (1, 10)]), 0, 1.0), (self.air(rng, 1.3), 1.0, 0.32))
        if take == 1:
            return mix((self.air(rng, 0.9, MOAN), 0, 0.35), (self.chest(rng, 1.3, [(0, 42), (0.4, 54), (1, 38)], MOAN, low=900, rasp=0.3), 0.7, 1.0))
        return mix((snort(rng, 2.3, 0.6), 0, 0.9), (self.rattle(rng, 1.1, [(0, 18), (1, 9)], ((0, 0), (0.1, 1), (1, 0))), 0.25, 0.8))

    def alert(self, rng, take):
        return outside(rng, mix((self.chest(rng, 1.1, [(0, 52), (0.4, 88 + 8 * take), (1, 60)]), 0, 1.0), (self.torn(rng, 0.7, [(0, 150), (0.4, 236), (1, 170)]), 0.12, 0.45), (self.rattle(rng, 1.0, [(0, 24), (1, 11)], ((0, 0), (0.15, 1), (1, 0))), 0.9, 0.6)), 0.2)

    def roar(self, rng, take):
        s = [3.0, 2.5, 3.4][take]
        low = [[(0, 44), (0.10, 92), (0.35, 104), (0.60, 86), (0.80, 66), (1, 34)], [(0, 60), (0.08, 118), (0.4, 108), (0.8, 74), (1, 40)], [(0, 40), (0.18, 74), (0.40, 110), (0.62, 98), (0.85, 60), (1, 30)]][take]
        high = [[(0, 170), (0.10, 352), (0.30, 398), (0.55, 326), (0.80, 214), (1, 120)], [(0, 230), (0.10, 440), (0.45, 404), (0.8, 250), (1, 140)], [(0, 150), (0.20, 288), (0.42, 420), (0.60, 372), (0.85, 200), (1, 110)]][take]
        shape = ((0, 0), (0.07, 0.9), (0.35, 1), (0.62, 0.85), (0.82, 0.5), (1, 0))
        squeal = voice(rng, s * 0.62, [(0, 640), (0.15, 1130), (0.45, 980), (1, 520)], 0.36, 1.0, ((0, 0), (0.15, 1), (0.6, 0.6), (1, 0)), double=0.5, jitter=0.05, rasp=0.8, rasp_rate=83, breath=0.5, grit=2.4)
        inhale = self.air(rng, 0.45, ((0, 0), (0.7, 1), (1, 0)))
        x = mix((inhale, 0, 0.22), (self.chest(rng, s, low, shape), 0.36, 1.0), (self.torn(rng, s * 0.94, high, shape), 0.38, 0.85), (squeal, 0.45, 0.22),
                (self.air(rng, s, shape), 0.40, 0.30), (self.rattle(rng, 1.9, [(0, 26), (0.3, 19), (1, 8)], ((0, 0), (0.25, 1), (0.6, 0.6), (1, 0))), 0.36 + s * 0.62, 0.75), (self.air(rng, 1.4), 0.2 + s * 0.92, 0.28))
        return outside(rng, drive(x, 1.5), 0.26, 2.4)

    def attack(self, rng, take):
        return mix((self.chest(rng, 0.75, [(0, 70), (0.25, 132 - 6 * take), (1, 72)], STAB, grit=3.6), 0, 1.0), (self.torn(rng, 0.65, [(0, 220), (0.3, 430), (1, 240)], STAB), 0, 0.75), (jaws(rng, 3.2), 0.60, 1.1))

    def hurt(self, rng, take):
        return mix((self.torn(rng, 0.75, [(0, 300), (0.22, 560 - 40 * take), (1, 230)], STAB), 0, 1.0), (self.chest(rng, 0.8, [(0, 96), (0.3, 140), (1, 70)], STAB), 0, 0.8))

    def death(self, rng, take):
        x = mix((self.chest(rng, 3.0, [(0, 96), (0.12, 122), (0.5, 66), (1, 24)], ((0, 0), (0.05, 1), (0.6, 0.6), (1, 0))), 0, 1.0), (self.torn(rng, 2.0, [(0, 320), (0.15, 410), (1, 110)], ((0, 0), (0.05, 1), (1, 0))), 0, 0.6),
                (self.rattle(rng, 2.4, [(0, 20), (1, 5)], ((0, 0), (0.2, 1), (1, 0))), 2.2, 0.8), (self.air(rng, 2.2), 2.9, 0.4))
        return outside(rng, x, 0.24, 2.2)


# --- brachiosaurus --------------------------------------------------------------------------------

class Tower:
    mass, claws = 42000, 0.0

    def song(self, rng, seconds, f, amp=MOAN, parts=7, rough_=0.06):
        """Long tone with few overtones that swell one after the other, as in whales."""
        n = samples(seconds)
        t = np.arange(n) / SR
        f = pitch(f, n) * (1 + 0.010 * wander(rng, n, 2.5)) * (1 + 0.006 * np.sin(2 * np.pi * 3.1 * t))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.zeros(n)
        for h in range(1, parts + 1):
            swell = 0.55 + 0.45 * np.sin(2 * np.pi * (t / seconds * (0.7 + 0.35 * h) + rng.random()))
            x += np.sin(ph * h + rng.uniform(0, 6)) / h ** 0.75 * swell
        air = formants(colored(rng, n, -4), [(180, 90, 1.0), (520, 260, 0.6)])
        x = x * (1 + rough_ * wander(rng, n, 30)) + 0.35 * air / (np.std(air) + 1e-9) * 0.3
        return drive(x * curve(amp, n), 1.5)

    def idle(self, rng, take):
        return outside(rng, mix((self.song(rng, 2.2 + 0.4 * take, [(0, 62), (0.4, 78 + 8 * take), (1, 56)]), 0, 1.0), (sigh(rng, 1.8, 3.0), 1.6, 0.35)), 0.25, 2.2)

    def alert(self, rng, take):
        return outside(rng, mix((self.song(rng, 1.3, [(0, 92), (0.5, 148), (1, 138)], SWELL, 9, 0.15), 0, 1.0), (self.song(rng, 1.5, [(0, 110), (0.5, 184 + 10 * take), (1, 120)], SWELL, 9, 0.15), 1.2, 0.9)), 0.28, 2.4)

    def roar(self, rng, take):
        s = 4.0 + 0.3 * take
        f = [[(0, 58), (0.25, 132), (0.5, 196), (0.75, 148), (1, 62)], [(0, 84), (0.2, 176), (0.45, 148), (0.7, 220), (1, 78)], [(0, 66), (0.35, 104), (0.6, 176), (0.8, 170), (1, 70)]][take]
        under = voice(rng, s, [(0, 34), (0.4, 52), (1, 30)], 2.9, 0.4, SWELL, double=0.3, breath=0.3, chest=(44, 7), low=700, count=16)
        return outside(rng, mix((self.song(rng, s, f, SWELL, 10, 0.12), 0, 1.0), (under, 0, 0.55), (sigh(rng, 1.6, 2.6), s - 0.5, 0.35)), 0.36, 3.0)

    def attack(self, rng, take):
        return mix((voice(rng, 1.0, [(0, 52), (0.3, 96), (1, 54)], 2.6, 0.8, STAB, double=0.6, rasp=0.5, rasp_rate=24, breath=0.5, chest=(46, 7), grit=3, count=16), 0, 1.0), (self.song(rng, 1.0, [(0, 120), (0.3, 190), (1, 110)], STAB, 10, 0.4), 0, 0.5))

    def hurt(self, rng, take):
        return mix((self.song(rng, 1.1, [(0, 180), (0.25, 290), (1, 150)], STAB, 10, 0.35), 0, 1.0), (voice(rng, 0.9, [(0, 70), (0.3, 108), (1, 60)], 2.6, 0.7, STAB, double=0.5, rasp=0.5, breath=0.5, count=16), 0, 0.5))

    def death(self, rng, take):
        return outside(rng, mix((self.song(rng, 4.4, [(0, 148), (0.2, 176), (0.6, 92), (1, 36)], ((0, 0), (0.08, 1), (0.6, 0.6), (1, 0)), 10, 0.2), 0, 1.0), (sigh(rng, 2.6, 3.2), 3.2, 0.6)), 0.34, 3.0)


SPECIES = {
    "velociraptor": Raptor(), "dilophosaurus": Dilophosaur(), "pachycephalosaurus": Dome(), "parasaurolophus": Crest(), "stegosaurus": Plates(), "triceratops": Horns(),
    "carnotaurus": Bull(), "allosaurus": Hatchet(), "ankylosaurus": Armour(), "spinosaurus": Sail(), "tyrannosaurus_rex": Tyrant(), "brachiosaurus": Tower()}

# call -> takes, loudness, mixing level, priority
CALLS = {"idle": (3, -21, -9, 3), "alert": (2, -18, -4, 5), "roar": (3, -14, 0, 8), "attack": (3, -15, -2, 7), "hurt": (2, -16, -3, 6), "death": (1, -16, -2, 8)}

for name, animal in SPECIES.items():
    reach = 26.0 + 17.0 * np.log10(animal.mass / 85.0 + 1)        # big animals carry further
    for call, (takes, level, volume, priority) in CALLS.items():
        far = {"idle": 0.35, "roar": 1.6}.get(call, 1.0)
        add(f"dino.{name}.{call}", lambda rng, take, m=getattr(animal, call): m(rng, take), takes=takes, level=level, volume=volume, pitch=0.05, bus="Voices",
            size=round(reach * far * 0.4, 1), range=round(reach * far * 11), voices=2 if call == "idle" else 3, priority=priority, quality=3)
    w = np.log10(animal.mass / 85.0)
    add(f"dino.{name}.step", lambda rng, take, a=animal: footfall(rng, a.mass, a.claws), takes=3, level=round(-24 + 3.2 * w, 1), volume=round(-8 + 3 * w, 1), pitch=0.07,
        size=round(5 + 9 * w, 1), range=round(45 + 80 * w), voices=5, priority=2 + int(w), quality=2)
