"""Engraver's vocabulary: scrolls with leaves, borders, stippled ground and animal silhouettes, drawn as masks for paint.Artwork."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .curves import spline2

# Closed outlines in a box of width 1, looking to the right, feet at 0.
SILHOUETTES = {
    "rex": [(0.00, 0.300), (0.12, 0.322), (0.25, 0.345), (0.37, 0.378), (0.47, 0.405), (0.57, 0.412), (0.66, 0.428), (0.715, 0.462), (0.755, 0.502), (0.81, 0.520),
            (0.865, 0.508), (0.93, 0.478), (0.972, 0.452), (0.968, 0.428), (0.91, 0.424), (0.855, 0.418), (0.90, 0.398), (0.948, 0.392), (0.935, 0.374), (0.86, 0.368),
            (0.80, 0.372), (0.755, 0.338), (0.745, 0.312), (0.775, 0.290), (0.782, 0.262), (0.765, 0.262), (0.752, 0.280), (0.718, 0.292), (0.675, 0.262), (0.612, 0.238),
            (0.612, 0.190), (0.632, 0.150), (0.596, 0.108), (0.588, 0.060), (0.640, 0.030), (0.668, 0.006), (0.60, 0.000), (0.548, 0.006), (0.556, 0.060), (0.548, 0.112),
            (0.560, 0.148), (0.520, 0.192), (0.470, 0.176), (0.418, 0.132), (0.385, 0.090), (0.335, 0.060), (0.345, 0.030), (0.300, 0.022), (0.290, 0.060), (0.330, 0.105),
            (0.362, 0.160), (0.380, 0.220), (0.395, 0.275), (0.30, 0.285), (0.15, 0.290)],
    "triceratops": [(0.00, 0.180), (0.10, 0.262), (0.20, 0.340), (0.32, 0.395), (0.45, 0.410), (0.56, 0.392), (0.635, 0.400), (0.640, 0.470), (0.672, 0.520), (0.715, 0.520),
                    (0.742, 0.470), (0.760, 0.420), (0.800, 0.470), (0.868, 0.535), (0.872, 0.515), (0.830, 0.435), (0.820, 0.385), (0.872, 0.350), (0.905, 0.392), (0.915, 0.350),
                    (0.930, 0.300), (0.965, 0.255), (0.958, 0.222), (0.900, 0.238), (0.840, 0.222), (0.760, 0.240), (0.700, 0.225), (0.690, 0.150), (0.680, 0.080), (0.700, 0.004),
                    (0.630, 0.000), (0.632, 0.070), (0.612, 0.150), (0.560, 0.165), (0.45, 0.145), (0.385, 0.150), (0.372, 0.085), (0.392, 0.004), (0.318, 0.000), (0.318, 0.075),
                    (0.275, 0.135), (0.235, 0.200), (0.15, 0.185), (0.07, 0.165)],
    "raptor": [(0.00, 0.330), (0.14, 0.336), (0.28, 0.345), (0.40, 0.368), (0.50, 0.388), (0.59, 0.392), (0.655, 0.418), (0.690, 0.470), (0.720, 0.528), (0.765, 0.556),
               (0.825, 0.545), (0.900, 0.515), (0.905, 0.492), (0.845, 0.488), (0.790, 0.478), (0.755, 0.440), (0.735, 0.385), (0.725, 0.335), (0.770, 0.300), (0.830, 0.305),
               (0.828, 0.285), (0.760, 0.268), (0.705, 0.290), (0.650, 0.275), (0.590, 0.262), (0.600, 0.215), (0.612, 0.165), (0.560, 0.110), (0.560, 0.055), (0.618, 0.022),
               (0.610, 0.000), (0.530, 0.002), (0.528, 0.058), (0.518, 0.115), (0.545, 0.160), (0.505, 0.205), (0.455, 0.175), (0.400, 0.120), (0.345, 0.075), (0.352, 0.035),
               (0.300, 0.030), (0.302, 0.080), (0.352, 0.140), (0.395, 0.205), (0.425, 0.285), (0.28, 0.305), (0.14, 0.315)],
    "sauropod": [(0.00, 0.170), (0.10, 0.235), (0.20, 0.285), (0.30, 0.325), (0.40, 0.355), (0.50, 0.375), (0.58, 0.400), (0.64, 0.455), (0.69, 0.540), (0.73, 0.640), (0.765, 0.730),
                 (0.80, 0.795), (0.835, 0.825), (0.87, 0.832), (0.905, 0.815), (0.95, 0.785), (0.965, 0.768), (0.955, 0.755), (0.90, 0.760), (0.855, 0.762), (0.83, 0.735), (0.805, 0.660),
                 (0.785, 0.560), (0.765, 0.450), (0.745, 0.360), (0.725, 0.290), (0.715, 0.220), (0.712, 0.120), (0.722, 0.010), (0.655, 0.000), (0.652, 0.100), (0.645, 0.200), (0.60, 0.215),
                 (0.50, 0.205), (0.42, 0.200), (0.405, 0.120), (0.412, 0.008), (0.345, 0.000), (0.343, 0.100), (0.325, 0.190), (0.27, 0.225), (0.18, 0.215), (0.08, 0.175)],
}


class Art:
    """A panel of w x h pixels; layers cut (lines), ground (sunk, darkened background) and inlay (precious metal)."""

    def __init__(self, w, h, px_per_m=14000):
        self.w, self.h, self.k = w, h, px_per_m / 1000.0
        self.layers = {n: Image.new("L", (w, h), 0) for n in ("cut", "ground", "inlay")}
        self.pen = {n: ImageDraw.Draw(im) for n, im in self.layers.items()}

    def line(self, pts, w0, w1=None, layer="cut", value=255):
        """Stroke through points (pixels) whose width swells from w0 in the middle to w1 at the ends; widths in millimetres."""
        p = np.asarray(pts, float)
        w1 = w0 * 0.35 if w1 is None else w1
        n = len(p)
        d = self.pen[layer]
        for i in range(n):
            u = i / max(n - 1, 1)
            r = (w1 + (w0 - w1) * math.sin(math.pi * u) ** 0.7) * self.k * 0.5
            d.ellipse((p[i, 0] - r, p[i, 1] - r, p[i, 0] + r, p[i, 1] + r), fill=value)
            if i:
                d.line((p[i - 1, 0], p[i - 1, 1], p[i, 0], p[i, 1]), fill=value, width=max(1, int(r * 2)))
        return self

    def scroll(self, x, y, r, start, turns=1.45, sense=1, width=1.15, leaves=9, layer="cut"):
        """A spiral that winds inwards from radius r, with full leaves along the outside and a flower in the middle. x, y, r in pixels."""
        n = int(60 * turns)
        pts = []
        for i in range(n + 1):
            u = i / n
            a = start + sense * 2 * math.pi * turns * u
            q = r * (1 - u) ** 0.85 + r * 0.16
            pts.append((x + q * math.cos(a), y + q * math.sin(a)))
        for i in range(leaves):
            u = 0.03 + 0.66 * i / max(leaves - 1, 1)
            a = start + sense * 2 * math.pi * turns * u
            q = r * (1 - u) ** 0.85 + r * 0.16
            self.leaf(x + q * math.cos(a), y + q * math.sin(a), a + sense * 1.05, r * 0.56 * (1 - u * 0.6), layer, width * 0.5)
        self.line(pts, width, width * 0.6, layer)
        for i in range(5):
            a = start + i * 2 * math.pi / 5
            q = r * 0.10
            self.pen[layer].ellipse((x + q * math.cos(a) - q * 0.8, y + q * math.sin(a) - q * 0.8, x + q * math.cos(a) + q * 0.8, y + q * math.sin(a) + q * 0.8), fill=255)
        return self

    def leaf(self, x, y, angle, size, layer="cut", width=0.45):
        """Curved acanthus leaf: one half in shadow, a vein and two notches."""
        ca, sa = math.cos(angle), math.sin(angle)
        put = lambda lx, ly: (x + lx * ca - ly * sa, y + lx * sa + ly * ca)
        up, down, mid = [], [], []
        for i in range(13):
            u = i / 12
            bend = 0.34 * u * u * size
            half = 0.24 * size * math.sin(math.pi * u ** 0.75) * (1.0 - 0.28 * (0.5 + 0.5 * math.cos(u * math.pi * 6.0)))
            up.append(put(u * size, bend + half))
            down.append(put(u * size, bend - half))
            mid.append(put(u * size, bend))
        self.pen[layer].polygon(mid + up[::-1], fill=150)
        self.line(up, width, width * 0.6, layer)
        self.line(down, width, width * 0.6, layer)
        self.line(mid, width * 0.8, width * 0.4, layer)
        return self

    def border(self, inset=1.2, width=0.55, gap=1.1, radius=4.0, layer="cut", outline=None):
        """Double line along the panel edge, or along a given outline in pixels."""
        if outline is not None:
            self.line(list(outline) + [outline[0]], width, width, layer)
            return self
        d = self.pen[layer]
        for off, wd in ((inset, width), (inset + gap, width * 0.55)):
            q = off * self.k
            d.rounded_rectangle((q, q, self.w - q, self.h - q), radius * self.k, outline=255, width=max(1, int(wd * self.k)))
        return self

    def animal(self, kind, x, y, size, layer="inlay", flip=False, outline=0.0):
        """Silhouette whose box starts at the lower left (x, y) and is size pixels long."""
        p = np.array(SILHOUETTES[kind], float)
        p = np.vstack([p, p[:1]])
        q = spline2([tuple(v) for v in p], 260)
        q = np.array(q)
        if flip:
            q[:, 0] = 1 - q[:, 0]
        pts = [(x + a * size, y - b * size) for a, b in q]
        self.pen["ground"].polygon(pts, fill=0)
        self.pen["cut"].polygon(pts, fill=0)
        if layer:
            self.pen[layer].polygon(pts, fill=255)
        if outline:
            self.line(pts, outline, outline, "cut")
        return self

    def shade(self, x0, y0, x1, y1, step=0.9, width=0.28, slope=0.5):
        """Fine parallel shading lines."""
        x = x0
        while x < x1:
            self.pen["cut"].line((x, y1, x + (y1 - y0) * slope, y0), fill=170, width=max(1, int(width * self.k)))
            x += step * self.k
        return self

    def sink(self, inset=2.6, radius=3.0, clear=0.55):
        """Fills the ground around everything that is cut so far, leaving a bright margin along the lines."""
        d = ImageDraw.Draw(self.layers["ground"])
        q = inset * self.k
        d.rounded_rectangle((q, q, self.w - q, self.h - q), radius * self.k, fill=255)
        keep = self.layers["cut"].filter(ImageFilter.MaxFilter(int(clear * self.k) * 2 + 1))
        g = np.asarray(self.layers["ground"], float) * (1 - np.asarray(keep, float) / 255.0)
        self.layers["ground"] = Image.fromarray(g.astype(np.uint8))
        self.pen["ground"] = ImageDraw.Draw(self.layers["ground"])
        return self

    def out(self, blur=0.8):
        return {n: np.asarray(im.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255.0 for n, im in self.layers.items()}


SCROLLS = ((0.115, 0.60, 0.25, 0.3, 1), (0.885, 0.60, 0.25, math.pi - 0.3, -1), (0.235, 0.24, 0.15, 2.4, -1), (0.765, 0.24, 0.15, 0.7, 1),
           (0.055, 0.17, 0.11, 1.0, 1), (0.945, 0.17, 0.11, math.pi - 1.0, -1), (0.225, 0.84, 0.10, 3.6, 1), (0.775, 0.84, 0.10, -0.5, -1))


def panel(w, h, px_per_m=14000, scrolls=SCROLLS, animal=None, size=0.5, at=(0.25, 0.86), flip=False, ground=True,
          inlay="inlay", border=True):
    """Ready-made side plate: scrolls (x, y, r as a share of the height, start, sense) around an animal."""
    a = Art(w, h, px_per_m)
    for x, y, r, start, sense in scrolls:
        a.scroll(x * w, y * h, r * h, start, sense=sense)
    if ground:
        a.sink()
    if border:
        a.border()
    if animal:
        a.animal(animal, at[0] * w, at[1] * h, size * w, inlay, flip, 0.35)
    return a.out()
