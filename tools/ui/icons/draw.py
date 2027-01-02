"""Tiny vector vocabulary for the icon set.

Every icon lives on a 64 x 64 grid with 5 units of margin and one stroke width (4 units). Classes:
  l  line            d  line with a faint body ("duotone", the signature of the set)
  s  solid           f  solid without outline        g  faint body only       t  thin line (3 units)
"""
import math

STYLE = """
.l{fill:none;stroke:#fff;stroke-width:4;stroke-linecap:round;stroke-linejoin:round}
.t{fill:none;stroke:#fff;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.b{fill:none;stroke:#fff;stroke-width:6.2;stroke-linecap:round;stroke-linejoin:round}
.d{fill:#fff;fill-opacity:.24;stroke:#fff;stroke-width:4;stroke-linecap:round;stroke-linejoin:round}
.s{fill:#fff;stroke:#fff;stroke-width:2;stroke-linejoin:round}
.f{fill:#fff;stroke:none}
.g{fill:#fff;fill-opacity:.24;stroke:none}
"""


def n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def pts(text: str) -> list:
    return [tuple(float(c) for c in p.split(",")) for p in text.split()]


def path(d: str, c: str = "l") -> str:
    return f'<path class="{c}" d="{d}"/>'


def line(text: str, c: str = "l") -> str:
    return f'<polyline class="{c}" points="{text}"/>'


def poly(text: str, c: str = "d") -> str:
    return f'<polygon class="{c}" points="{text}"/>'


def circle(x: float, y: float, r: float, c: str = "l") -> str:
    return f'<circle class="{c}" cx="{n(x)}" cy="{n(y)}" r="{n(r)}"/>'


def ellipse(x: float, y: float, rx: float, ry: float, c: str = "l", rot: float = 0.0) -> str:
    t = f' transform="rotate({n(rot)} {n(x)} {n(y)})"' if rot else ""
    return f'<ellipse class="{c}" cx="{n(x)}" cy="{n(y)}" rx="{n(rx)}" ry="{n(ry)}"{t}/>'


def rect(x: float, y: float, w: float, h: float, r: float = 0.0, c: str = "d") -> str:
    return f'<rect class="{c}" x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}"/>'


def spline(text: str, closed: bool = False, tension: float = 1.0) -> str:
    """Catmull-Rom through the points as SVG path data. A point written as x,y! is a sharp corner."""
    raw = text.split()
    sharp = [p.endswith("!") for p in raw]
    p = [tuple(float(c) for c in q.rstrip("!").split(",")) for q in raw]
    count = len(p)
    d = f"M{n(p[0][0])} {n(p[0][1])}"
    for i in range(count if closed else count - 1):
        p1, p2 = p[i], p[(i + 1) % count]
        p0 = p[i - 1] if (closed or i > 0) else p1
        p3 = p[(i + 2) % count] if (closed or i + 2 < count) else p2
        k = tension / 6.0
        c1 = p1 if sharp[i] else (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = p2 if sharp[(i + 1) % count] else (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        d += f"C{n(c1[0])} {n(c1[1])} {n(c2[0])} {n(c2[1])} {n(p2[0])} {n(p2[1])}"
    return d + ("Z" if closed else "")


def curve(text: str, c: str = "l") -> str:
    return path(spline(text), c)


def blob(text: str, c: str = "d") -> str:
    return path(spline(text, True), c)


def polar(cx: float, cy: float, r: float, deg: float) -> tuple:
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def arc(cx: float, cy: float, r: float, a0: float, a1: float, c: str = "l") -> str:
    """Arc from a0 to a1 in degrees, clockwise on screen, 0 = right."""
    x0, y0 = polar(cx, cy, r, a0)
    x1, y1 = polar(cx, cy, r, a1)
    large = 1 if abs(a1 - a0) > 180 else 0
    sweep = 1 if a1 > a0 else 0
    return path(f"M{n(x0)} {n(y0)}A{n(r)} {n(r)} 0 {large} {sweep} {n(x1)} {n(y1)}", c)


def head(x: float, y: float, deg: float, size: float = 9.0, c: str = "l", spread: float = 42.0) -> str:
    """Arrow head whose tip is at x,y and points to deg."""
    ax, ay = polar(x, y, size, deg + 180 - spread)
    bx, by = polar(x, y, size, deg + 180 + spread)
    return line(f"{n(ax)},{n(ay)} {n(x)},{n(y)} {n(bx)},{n(by)}", c)


def at(content: str, x: float = 0.0, y: float = 0.0, s: float = 1.0, rot: float = 0.0, flip: bool = False) -> str:
    """Places content drawn around the origin."""
    sx = -s if flip else s
    return f'<g transform="translate({n(x)} {n(y)}) rotate({n(rot)}) scale({n(sx)} {n(s)})">{content}</g>'


def turn(content: str, deg: float, x: float = 32.0, y: float = 32.0) -> str:
    return f'<g transform="rotate({n(deg)} {n(x)} {n(y)})">{content}</g>'


def rays(cx: float, cy: float, r0: float, r1: float, count: int, start: float = 0.0, step: float = None, c: str = "l") -> str:
    step = 360.0 / count if step is None else step
    d = ""
    for i in range(count):
        a = start + i * step
        x0, y0 = polar(cx, cy, r0, a)
        x1, y1 = polar(cx, cy, r1, a)
        d += f"M{n(x0)} {n(y0)}L{n(x1)} {n(y1)}"
    return path(d, c)


def gear(cx: float, cy: float, r: float, depth: float, teeth: int, c: str = "d") -> str:
    d = ""
    step = 360.0 / teeth
    for i in range(teeth):
        a = i * step - 90
        for frac, rad in ((-0.30, r - depth), (-0.19, r), (0.19, r), (0.30, r - depth)):
            x, y = polar(cx, cy, rad, a + frac * step)
            d += ("M" if not d else "L") + f"{n(x)} {n(y)}"
    return path(d + "Z", c)


def star(cx: float, cy: float, r: float, inner: float = 0.45, points: int = 5, c: str = "d", rot: float = -90.0) -> str:
    out = []
    for i in range(points * 2):
        x, y = polar(cx, cy, r if i % 2 == 0 else r * inner, rot + i * 180.0 / points)
        out.append(f"{n(x)},{n(y)}")
    return poly(" ".join(out), c)


def hexagon(cx: float, cy: float, r: float, c: str = "d", rot: float = -90.0) -> str:
    return poly(" ".join(f"{n(polar(cx, cy, r, rot + i * 60)[0])},{n(polar(cx, cy, r, rot + i * 60)[1])}" for i in range(6)), c)


# --- Shared motifs --------------------------------------------------------------------------------

# Three-toed print of a theropod, drawn around the origin, about 54 units tall: three padded toes with claws and a heel.
TRACK = ("M0 -29C1.4 -25.500 2 -23 3.400 -20.500C5.400 -17 5.800 -12.500 5.200 -7.500C4.900 -3.500 4.600 0 3.400 2.200C1.800 4.600 -1.800 4.600 -3.400 2.200"
         "C-4.600 0 -4.900 -3.500 -5.200 -7.500C-5.800 -12.500 -5.400 -17 -3.400 -20.500C-2 -23 -1.4 -25.500 0 -29Z"
         "M25 -18C23.600 -14.500 23.400 -12 23 -9.200C22.400 -5.200 20 -1.800 16.600 1.200C13.800 3.700 11.400 6 9 6.800C6.400 7.600 4.600 5.600 5.400 3.100C6.400 .2 8.400 -2.600 10.800 -5.600"
         "C13.600 -9.200 16.600 -12.200 19.400 -13.800C21.800 -15.200 23 -16 25 -18Z"
         "M-25 -18C-23.600 -14.500 -23.400 -12 -23 -9.200C-22.400 -5.200 -20 -1.800 -16.600 1.200C-13.800 3.700 -11.400 6 -9 6.800C-6.400 7.600 -4.600 5.600 -5.400 3.100"
         "C-6.400 .2 -8.400 -2.600 -10.800 -5.600C-13.600 -9.200 -16.600 -12.200 -19.400 -13.800C-21.800 -15.200 -23 -16 -25 -18Z"
         "M0 6.800C3.800 6.800 7.600 8.400 7.400 12.400C7.200 16.400 5.600 19.600 4 23C2.600 26.200 -2.600 26.200 -4 23C-5.600 19.600 -7.200 16.400 -7.400 12.400C-7.600 8.400 -3.800 6.800 0 6.800Z")


def track(x: float, y: float, s: float = 1.0, rot: float = 0.0, c: str = "f") -> str:
    return at(path(TRACK, c), x, y, s, rot)


def slash(x0: float, y0: float, x1: float, y1: float, width: float, bend: float = 0.16, c: str = "f") -> str:
    """One tapering claw cut from x0,y0 to x1,y1."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    mx, my = x0 + dx * 0.45, y0 + dy * 0.45
    a = (mx + nx * (bend * length + width), my + ny * (bend * length + width))
    b = (mx + nx * (bend * length - width), my + ny * (bend * length - width))
    return path(f"M{n(x0)} {n(y0)}Q{n(a[0])} {n(a[1])} {n(x1)} {n(y1)}Q{n(b[0])} {n(b[1])} {n(x0)} {n(y0)}Z", c)


def teeth(x0: float, y0: float, x1: float, y1: float, count: int, height: float, c: str = "f") -> str:
    """Row of teeth along a line; positive height points to the right-hand side of the direction."""
    dx, dy = (x1 - x0) / count, (y1 - y0) / count
    length = math.hypot(dx, dy)
    nx, ny = -dy / length * height, dx / length * height
    d = ""
    for i in range(count):
        ax, ay = x0 + dx * (i + 0.06), y0 + dy * (i + 0.06)
        bx, by = x0 + dx * (i + 0.94), y0 + dy * (i + 0.94)
        tx, ty = x0 + dx * (i + 0.42) + nx, y0 + dy * (i + 0.42) + ny
        d += f"M{n(ax)} {n(ay)}L{n(tx)} {n(ty)}L{n(bx)} {n(by)}Z"
    return path(d, c)


def svg(content: str, size: int = 64) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{size}" height="{size}">'
            f"<style>{STYLE}</style>{content}</svg>")
