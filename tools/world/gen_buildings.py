"""The large pieces: log cabin, stilt hut, dock, boardwalk, bridges. They join gen_props.PROPS when that module imports this one."""
import numpy as np

from propkit import WHITE

PROPS = {}


def prop(fn):
    PROPS[fn.__name__] = fn
    return fn


def roof(p, w, l, y0, rise, over, layer="shingle", sag=0.05, tint=WHITE, thick=0.07):
    """Gable roof, ridge along x. w along x, l along z (eave to eave without the overhang)."""
    n, m = p.pick(9, 3), p.pick(7, 3)
    half = l / 2 + over
    run = np.hypot(half, rise * half / (l / 2))
    for s in (-1, 1):
        u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
        y = y0 + rise - v * rise * half / (l / 2) - sag * np.sin(np.pi * v) - 0.04 * np.sin(u * 2.2 + 1) * (1 - v)
        g = np.stack([u * (w / 2 + over * 0.8) * s, y, v * half * s], -1)
        uv = np.stack([u * (w / 2 + over) / 1.6, v * run / 1.6], -1)
        p.sheet(g, layer, tint, uv=uv, thick=thick)
    p.pole((-w / 2 - over * 0.8, y0 + rise + 0.03, 0), (w / 2 + over * 0.8, y0 + rise + 0.03, 0), 0.07, None, 8, "timber", (0.7, 0.62, 0.55))
    for sx in (-1, 1):                    # barge boards
        for s in (-1, 1):
            x = sx * (w / 2 + over * 0.8 - 0.02)
            p.pole((x, y0 + rise - 0.05, 0), (x, y0 + rise - rise * half / (l / 2) - 0.07, s * half), 0.05, None, 6, "timber", (0.75, 0.68, 0.6))


def log_wall(p, a, b, rows, r, y0, gaps=(), ends=0.28, seed=0):
    """Stacked logs from a to b (x, z); gaps = [(from, to, low row, high row)] in metres along the wall."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    d = (b - a) / L
    rng = np.random.default_rng(seed)
    for i in range(rows):
        y = y0 + r + i * r * 1.80
        cuts = [(-ends - rng.uniform(0, 0.10), L + ends + rng.uniform(0, 0.10))]
        for g0, g1, lo, hi in gaps:
            if lo <= i < hi:
                cuts = [c for s, e in cuts for c in ((s, min(e, g0)), (max(s, g1), e)) if c[1] - c[0] > 0.05]
        t = rng.uniform(0.82, 1.08)
        for s, e in cuts:
            p0, p1 = a + d * s, a + d * e
            k = rng.normal(0, 0.006, 4)
            p.pole((p0[0], y + k[0], p0[1]), (p1[0], y + k[1], p1[1]), r * (1 + k[2] * 4), r * (1 + k[3] * 4), p.pick(10, 6), "timber", (t * 0.92, t * 0.84, t * 0.74))


@prop
def log_cabin(p):
    w, l, r, rows = 6.6, 5.2, 0.135, 10
    x, z, y0 = w / 2, l / 2, 0.28
    top = y0 + rows * r * 1.8
    door, win = (2.6, 3.65, 0, 8), (4.5, 5.55, 4, 7)
    # foundation stones and floor
    rng = np.random.default_rng(5)
    for (ax, az), (bx, bz) in (((-x, -z), (x, -z)), ((x, -z), (x, z)), ((x, z), (-x, z)), ((-x, z), (-x, -z))):
        n = int(np.hypot(bx - ax, bz - az) / 0.55)
        for i in range(n):
            t = (i + 0.5) / n
            p.lump((0.60, 0.42, 0.42), "stone", (0.72, 0.72, 0.7), (ax + (bx - ax) * t, 0.10 + rng.normal(0, 0.02), az + (bz - az) * t), 0.10, 3.4, 6, 600 + i, floor=-0.2, yaw=90.0 if ax == bx else 0.0)
    nb = 13
    for i in range(nb):
        p.box((w, 0.045, l / nb - 0.008), "planks", (0.82, 0.75, 0.68), (0, y0, (i - (nb - 1) / 2) * l / nb), 0.005)
    log_wall(p, (-x, -z), (x, -z), rows, r, y0, [door, win, (0.9, 1.95, 4, 7)], seed=1)
    log_wall(p, (-x, z), (x, z), rows, r, y0, [(2.7, 3.8, 4, 7)], seed=2)
    log_wall(p, (-x, -z), (-x, z), rows, r, y0 + r * 0.9, [(2.0, 3.1, 4, 7)], seed=3)
    log_wall(p, (x, -z), (x, z), rows, r, y0 + r * 0.9, seed=4)
    rise = 1.85
    for i in range(6):                       # gables
        k = 1 - (i + 0.6) / 6.6
        for sx in (-1, 1):
            p.pole((sx * x, top + r * 1.1 + i * 0.29, -z * k), (sx * x, top + r * 1.1 + i * 0.29, z * k), r, None, p.pick(9, 5), "timber", (0.86, 0.78, 0.69))
    roof(p, w, l, top + 0.02, rise + 0.25, 0.65)
    # frames, shutters, door
    fw = (0.78, 0.66, 0.54)

    def frame(cx, cz, ww, y, h, side=True):
        ax = (1, 0) if side else (0, 1)
        for s in (-1, 1):
            p.box((0.09, h, 0.30) if side else (0.30, h, 0.09), "planks", fw, (cx + ax[0] * s * ww / 2, y + h / 2, cz + ax[1] * s * ww / 2), 0.008, 1)
        for yy in (y, y + h):
            p.box((ww + 0.16, 0.08, 0.32) if side else (0.32, 0.08, ww + 0.16), "planks", fw, (cx, yy, cz), 0.008)
    yw = y0 + 4 * r * 1.8
    hw = 3 * r * 1.8
    for cx, cz, side in ((-x + 5.02, -z, True), (-x + 1.42, -z, True), (-x + 3.25, z, True), (-x, -z + 2.55, False)):
        frame(cx, cz, 1.06, yw, hw, side)
        d = (1, 0) if side else (0, 1)
        p.box((0.03, hw, 0.03), "planks", fw, (cx, yw + hw / 2, cz), 0.0, 1)
        p.box((1.0, 0.03, 0.03) if side else (0.03, 0.03, 1.0), "planks", fw, (cx, yw + hw / 2, cz), 0.0)
        if cz == -z:
            for s in (-1, 1):
                p.box((0.52, hw, 0.04), "planks", (0.45, 0.55, 0.45), (cx + s * 0.80, yw + hw / 2, cz - 0.17), 0.006, 1)
        _ = d
    frame(-x + 3.125, -z, 1.05, y0 + 0.03, 8 * r * 1.8 - 0.05)
    with p.at(-x + 2.62, y0 + 0.03, -z + 0.06, -112):
        for i in range(5):
            p.box((0.19, 1.86, 0.045), "planks", (0.70, 0.58, 0.48), (0.10 + i * 0.195, 0.95, 0), 0.006, 1)
        for y in (0.40, 1.50):
            p.box((0.95, 0.12, 0.03), "planks", (0.62, 0.50, 0.42), (0.49, y, -0.035), 0.006)
            p.box((0.60, 0.05, 0.012), "steel", (0.35, 0.33, 0.3), (0.34, y, -0.055), 0.002)
    # porch
    pz = -z - 2.0
    for i in range(7):
        p.box((w + 0.3, 0.05, 0.265), "planks", (0.84, 0.77, 0.7), (0, y0 - 0.02, -z - 0.16 - i * 0.275), 0.006)
    for px in (-x, -x / 3, x / 3, x):
        p.pole((px, 0, pz + 0.1), (px, top + 0.05, pz + 0.1), 0.085, 0.070, 9, "timber")
        p.pole((px, top - 0.45, pz + 0.1), (px + (0.4 if px < 0 else -0.4), top + 0.02, pz + 0.1), 0.045, None, 6, "timber")
    p.pole((-x - 0.3, top + 0.06, pz + 0.1), (x + 0.3, top + 0.06, pz + 0.1), 0.08, None, 9, "timber")
    n = p.pick(9, 3)
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, p.pick(4, 2)))
    g = np.stack([-u * (w / 2 + 0.5), top + 0.62 - v * 0.52 - 0.03 * np.sin(np.pi * v), -z - 0.05 - v * 2.45], -1)
    p.sheet(g, "shingle", (0.95, 0.95, 0.95), uv=np.stack([u * (w / 2 + 0.5) / 1.6, v * 2.5 / 1.6], -1), thick=0.06)
    for s in (-1, 1):
        for px0, px1 in ((s * x, s * x / 3),):
            for y in (0.75, 1.10):
                p.pole((px0, y + 0.1, pz + 0.1), (px1, y + 0.1, pz + 0.1), 0.035, None, 7, "timber")
    for i in range(2):
        p.box((1.5, 0.10, 0.34), "planks", (0.8, 0.72, 0.64), (-x + 3.1, 0.18 - i * 0.12, pz - 0.28 - i * 0.30), 0.01)
    # chimney
    cy = 0.0
    cz = 0.6
    k = 0
    while cy < top + rise + 0.95:
        s = 1.05 if cy < 1.9 else 0.72
        for j in range(4):
            a = j * 90 + (k % 2) * 45
            p.lump((0.62 * s, 0.30, 0.44 * s), "stone", (0.66, 0.65, 0.63), (x + 0.45 + np.cos(np.radians(a)) * 0.25 * s, cy + 0.13, cz + np.sin(np.radians(a)) * 0.28 * s), 0.09, 3.6, p.pick(5, 4), 700 + k * 4 + j, yaw=-a + 90)
        cy += 0.255
        k += 1
    p.extra["smoke"] = [x + 0.45, cy + 0.1, cz]
    # inside: bunk, table, stove corner
    with p.at(-x + 0.75, y0 + 0.02, 1.35):
        p.box((0.9, 0.10, 2.0), "planks", WHITE, (0, 0.42, 0), 0.01, 2)
        p.lump((0.82, 0.16, 1.9), "blanket", WHITE, (0, 0.52, 0), 0.04, 4.5, 7, 41)
        p.lump((0.6, 0.15, 0.32), "canvas", (1.3, 1.25, 1.15), (0, 0.62, 0.72), 0.05, 3, 6, 42)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.box((0.08, 0.62, 0.08), "timber", WHITE, (sx * 0.42, 0.31, sz * 0.98), 0.008, 1)
    import gen_props as G
    with p.at(0.9, y0 + 0.02, 1.4):
        G.folding_table(p, 1.3, 0.8)
        G.lamp(p, 0.3, 0.92, 0.1)
    p.solids = [s for s in p.solids if s[0] == "box" and False]
    for s, gaps in ((-1, [(door[0], door[1])]), (1, [])):
        xs = [0.0] + [g for q in gaps for g in q] + [w]
        for i in range(0, len(xs), 2):
            p.solid_box(-x + (xs[i] + xs[i + 1]) / 2, top / 2, s * z, xs[i + 1] - xs[i], top, 0.28)
            p.block_line(-x + xs[i], s * z, -x + xs[i + 1], s * z, 0.3)
    for s in (-1, 1):
        p.solid_box(s * x, top / 2, 0, 0.28, top, l)
        p.block_line(s * x, -z, s * x, z, 0.3)
    p.solid_box(0, y0 - 0.12, -1.0, w + 0.3, 0.26, l + 2.0)
    p.solid_box(x + 0.45, 2.5, cz, 0.95, 5.0, 1.0)
    p.block(x + 0.45, cz, 0.6)
    p.solid_box(-x + 0.75, 0.55, 1.35, 0.9, 0.6, 2.0)
    for px in (-x, -x / 3, x / 3, x):
        p.solid_round(px, pz + 0.1, 0.09, 0, top)
        p.block(px, pz + 0.1, 0.18)
    p.solid_box(0, top + 1.0, 0, w, 0.2, 1.2)
    p.lights.append((0.9, y0 + 1.25, 1.5, "lamp"))
    with p.at(-x + 2.2, top - 0.42, -z - 0.45):
        G.lamp(p, 0, 0, 0)
    p.lights.append((-x + 2.2, top - 0.3, -z - 0.45, "lamp"))


@prop
def stilt_hut(p):
    import gen_props as G
    w, l, h = 4.4, 3.8, 1.35
    x, z = w / 2, l / 2
    rng = np.random.default_rng(9)
    for px in (-x, 0, x):
        for pz in (-z - 1.3, -z, 0, z):
            q = rng.normal(0, 0.03, 2)
            p.pole((px + q[0], -0.8, pz + q[1]), (px, h, pz), 0.095, 0.080, p.pick(9, 6), "bark")
            p.solid_round(px, pz, 0.11, 0, h)
            p.block(px, pz, 0.25)
    for pz in (-z - 1.3, -z, 0, z):
        p.pole((-x - 0.25, h - 0.09, pz), (x + 0.25, h - 0.09, pz), 0.075, None, 7, "timber")
    for s in (-1, 1):
        p.pole((s * x, 0.15, z), (s * x, h - 0.15, 0), 0.04, None, 6, "timber")
        p.pole((s * x, 0.15, 0), (s * x, h - 0.15, -z), 0.04, None, 6, "timber")
    n = 19
    for i in range(n):
        p.box((w + 0.5, 0.045, 0.262), "planks", (0.85, 0.8, 0.74) if i % 3 else (0.7, 0.66, 0.6), (rng.normal(0, 0.03), h, -z - 1.45 + (i + 0.5) * 0.274), 0.006)
    ph = 2.05
    for px in (-x, x):
        for pz in (-z, z):
            p.pole((px, h, pz), (px, h + ph, pz), 0.07, 0.06, 8, "timber")
    k = 15
    for s in (-1, 1):                         # side walls of split cane, front with door and window
        for i in range(k):
            zz = -z + (i + 0.5) * l / k
            if s == 1 and 5 <= i <= 8:
                p.box((0.035, 0.72, l / k - 0.01), "timber", (0.8, 0.78, 0.62), (s * x, h + 0.40, zz), 0.004, 1)
                p.box((0.035, 0.42, l / k - 0.01), "timber", (0.8, 0.78, 0.62), (s * x, h + ph - 0.22, zz), 0.004, 1)
            else:
                p.box((0.035, ph, l / k - 0.01), "timber", (0.8 + 0.1 * (i % 2), 0.78, 0.62), (s * x, h + ph / 2 + 0.02, zz), 0.004, 1)
        for y in (0.35, 1.15, 1.85):
            p.pole((s * (x + 0.03), h + y, -z), (s * (x + 0.03), h + y, z), 0.022, None, 5, "timber", (0.7, 0.65, 0.55))
    k = 18
    for i in range(k):
        xx = -x + (i + 0.5) * w / k
        p.box((w / k - 0.01, ph, 0.035), "timber", (0.78, 0.76, 0.6), (xx, h + ph / 2 + 0.02, z), 0.004, 1)
        if not 7 <= i <= 10:
            p.box((w / k - 0.01, ph, 0.035), "timber", (0.82, 0.78, 0.62), (xx, h + ph / 2 + 0.02, -z), 0.004, 1)
    for y in (0.35, 1.15, 1.85):
        p.pole((-x, h + y, z + 0.03), (x, h + y, z + 0.03), 0.022, None, 5, "timber", (0.7, 0.65, 0.55))
    # curtain in the doorway, tied to the side
    g = []
    for v in np.linspace(0, 1, p.pick(8, 3)):
        u = np.linspace(0, 1, p.pick(7, 3))
        g.append(np.stack([-0.45 + u * (0.72 - 0.45 * np.sin(np.pi * v) * 0.9), np.full(len(u), h + 1.98 - v * 1.85), -z - 0.03 + 0.05 * np.sin(u * 14)], -1))
    p.sheet(np.array(g)[::-1], "blanket", (0.9, 0.9, 0.85), wind=np.linspace(1, 0, len(g))[:, None] * np.ones(len(g[0])) * 0.3)
    # thatched roof, thick and drooping
    n, m = p.pick(13, 5), p.pick(8, 4)
    for lay in range(p.pick(2, 1)):
        for s in (-1, 1):
            u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m))
            over = 0.85 - lay * 0.25
            y = h + ph + 1.65 + lay * 0.10 - v * 2.05 - 0.14 * np.sin(np.pi * v) - 0.10 * u ** 2 * (1 - v)
            fringe = 0.05 * np.sin(u * 23 + lay) * (v > 0.99)
            pts = np.stack([u * (x + over) * s, y + fringe, v * (z + over + 0.3) * s], -1)
            p.sheet(pts, "thatch", (1.0, 0.95, 0.85), uv=np.stack([u * 2.0, v * 1.9], -1), thick=0.16)
    for s in (-1, 1):
        for k2 in (-1, 1):
            p.pole((s * (x + 0.45), h + ph + 1.95, -k2 * 0.25), (s * (x + 0.45), h + ph - 0.1, k2 * (z + 0.7)), 0.045, None, 6, "timber")
    # railing and steps
    for px in (-x - 0.15, -0.75, 0.75, x + 0.15):
        p.pole((px, h, -z - 1.35), (px, h + 0.95, -z - 1.35), 0.04, None, 7, "timber")
    for a, b in ((-x - 0.15, -0.75), (0.75, x + 0.15)):
        for y in (0.5, 0.92):
            p.pole((a, h + y, -z - 1.35), (b, h + y, -z - 1.35), 0.028, None, 6, "rope" if y < 0.6 else "timber")
    for s in (-1, 1):
        p.pole((s * 0.62, 0.0, -z - 2.75), (s * 0.60, h + 0.02, -z - 1.42), 0.06, None, 7, "timber")
    for i in range(6):
        t = (i + 0.5) / 6
        p.box((1.25, 0.05, 0.25), "planks", WHITE, (0, t * h + 0.03, -z - 2.75 + t * 1.33), 0.006)
    with p.at(0.0, h, -z - 2.08 + 0.0, 0, 45):
        pass
    p.solids.append(("ramp", 0, h / 2 - 0.02, -z - 2.08, 1.25, 0.08, float(np.hypot(h, 1.33)), float(np.degrees(np.arctan2(h, 1.33)))))
    G.lamp(p, 0.55, h + 1.55, -z - 0.45)
    p.lights.append((0.55, h + 1.7, -z - 0.5, "lamp"))
    p.solid_box(0, h - 0.06, -0.65, w + 0.5, 0.16, l + 1.6)
    for s in (-1, 1):
        p.solid_box(s * x, h + ph / 2, 0, 0.10, ph, l)
        p.solid_box(s * (x + 0.75) / 2 * 1.0 + s * 0.05, h + ph / 2, -z, x - 0.55, ph, 0.10)
    p.solid_box(0, h + ph / 2, z, w, ph, 0.10)


@prop
def dock(p):
    """Landing stage that runs from the origin along -Z over the water."""
    import gen_props as G
    L, w, y = 15.0, 2.3, 0.16
    rng = np.random.default_rng(12)
    n = int(L / 0.27)
    for i in range(n):
        z = 0.6 - (i + 0.5) * 0.27
        if i in (17, 38):
            continue
        t = rng.uniform(0.72, 1.0)
        with p.at(rng.normal(0, 0.03), y + rng.normal(0, 0.006), z, rng.normal(0, 1.2), 0, rng.normal(0, 0.6)):
            p.box((w + rng.normal(0, 0.05), 0.045, 0.25), "planks", (t, t * 0.96, t * 0.92), (0, 0, 0), 0.006)
    for s in (-1, 1):
        p.pole((s * 0.85, y - 0.10, 0.6), (s * 0.85, y - 0.10, -L + 0.7), 0.075, None, 7, "timber", (0.75, 0.72, 0.68))
    for i in range(6):
        z = 0.2 - i * 2.9
        for s in (-1, 1):
            hi = 0.95 if (i + (s > 0)) % 2 == 0 else 0.25
            q = rng.normal(0, 0.05, 2)
            p.pole((s * (w / 2 + 0.05) + q[0], -3.6, z + q[1]), (s * (w / 2 + 0.05), y + hi, z), 0.10, 0.085, p.pick(9, 6), "bark", (0.8, 0.8, 0.8))
            p.solid_round(s * (w / 2 + 0.05), z, 0.11, -3, y + hi)
            if hi > 0.5:
                a = np.linspace(0, 2 * np.pi, p.pick(10, 6))
                for k in range(3):
                    p.tube(np.stack([s * (w / 2 + 0.05) + np.cos(a) * 0.105, np.full(len(a), y + 0.55 + k * 0.03), z + np.sin(a) * 0.105], -1), 0.016, 5, "rope", caps=False)
    for i in range(0, 5, 2):
        z = 0.2 - i * 2.9
        p.pole((-w / 2 - 0.05, y + 0.72, z), (-w / 2 - 0.05, y + 0.72, z - 5.8 if i < 4 else z - 2.6), 0.018, None, 5, "rope", bend=0.18)
    with p.at(0.55, y + 0.02, -L + 2.0, 20):
        G.small_crate(p, 0, 0, 0)
        G.small_crate(p, 0.02, 0.34, 0.03, 12, (0.8, 0.85, 0.66))
    with p.at(-0.7, y + 0.02, -L + 1.5):
        a = np.linspace(0, 2 * np.pi * 4, p.pick(40, 16))
        p.tube(np.stack([np.cos(a) * (0.30 - a * 0.004), 0.03 + a * 0.006, np.sin(a) * (0.30 - a * 0.004)], -1), 0.02, 5, "rope")
    G.lamp(p, w / 2 + 0.05, y + 0.95, -L + 0.6)
    p.pole((w / 2 + 0.05, -3.4, -L + 0.6), (w / 2 + 0.05, y + 0.95, -L + 0.6), 0.09, 0.08, 8, "bark")
    p.lights.append((w / 2 + 0.05, y + 1.1, -L + 0.6, "lamp"))
    p.solids = [s for s in p.solids if s[0] != "box"]
    p.solid_box(0, y - 0.08, -L / 2 + 0.6, w, 0.20, L)
