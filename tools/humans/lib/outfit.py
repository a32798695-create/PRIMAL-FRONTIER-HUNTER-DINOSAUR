"""Soft garments cut from the CC0 'tights' helper of the base mesh and settled with the cloth solver."""
import numpy as np

from . import cloth, mh, quads


class Wearer:
    """A morphed body with everything garments need to know about it."""

    def __init__(self, targets):
        b = mh.base()
        self.verts = mh.body(targets)
        self.w, self.names = mh.weights()
        self.ix = {n: i for i, n in enumerate(self.names)}
        self.j = mh.joints(self.verts)
        self.skin_f = b["faces"][b["groups"] == "body"]
        self.tights_f = b["faces"][b["groups"] == "helper-tights"]
        self.ground = self.verts[np.unique(self.skin_f)][:, 1].min()
        self.arm = self.weight_of("upperarm", "forearm", "forearm_twist", "hand", *mh.FINGERS)
        self.leg = self.weight_of("thigh", "shin", "foot", "toes")
        self.foot = self.weight_of("foot", "toes")
        self.neck = self.weight_of("neck", "head")
        self.hand = self.weight_of("hand", *mh.FINGERS)

    def weight_of(self, *stems):
        cols = [i for n, i in self.ix.items() if n.split(".")[0] in stems or n.split(".")[0].rsplit("_", 1)[0] in stems and n.split(".")[0].rsplit("_", 1)[0] in mh.FINGERS]
        return self.w[:, cols].sum(1)

    def up(self, name):
        return float(self.j[name][0][1])


def extend_loop(m, loop, step, count, flare=0.0, weights_from=None):
    """Adds `count` rings below a boundary loop (jacket hems, coat tails)."""
    c = m.v[loop].mean(0)
    rings = [list(loop)]
    v, w, f, z = list(m.v), list(m.w), list(map(list, m.f)), list(m.zone)
    for k in range(1, count + 1):
        ids = []
        for i in loop:
            d = m.v[i] - c
            d[1] = 0
            d /= max(np.linalg.norm(d), 1e-6)
            v.append(m.v[i] + step * k + d * flare * k)
            w.append(m.w[i])
            ids.append(len(v) - 1)
        rings.append(ids)
    zone = m.zone[0]
    n = len(loop)
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(n):
            f.append([a[(k + 1) % n], a[k], b[k], b[(k + 1) % n]])
            z.append(zone)
    out = quads.QuadMesh(np.array(v), np.array(f), np.array(w), zone=np.array(z))
    out.seams = set(m.seams)
    return out, rings


def label_seams(m, label):
    """Cuts along edges between faces of different panels."""
    u, fe, _c = quads.edges(m.f)
    lo, hi = np.full(len(u), 99), np.full(len(u), -99)
    for k in range(4):
        np.minimum.at(lo, fe[:, k], label)
        np.maximum.at(hi, fe[:, k], label)
    for a, b in u[lo != hi]:
        m.seams.add((int(a), int(b)))
    return np.unique(u[lo != hi])


def panels(m, side):
    """Face labels from the cut lines: 0 torso, 1 left sleeve, 2 right sleeve (side: rough -1/0/1 per face)."""
    u, fe, _c = quads.edges(m.f)
    seam = np.array([(int(a), int(b)) in m.seams for a, b in u])
    by = {}
    for i, row in enumerate(fe):
        for e in row:
            if not seam[e]:
                by.setdefault(int(e), []).append(i)
    parent = np.arange(len(m.f))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for pair in by.values():
        if len(pair) == 2:
            parent[find(pair[0])] = find(pair[1])
    root = np.array([find(i) for i in range(len(m.f))])
    out = np.zeros(len(m.f), dtype=int)
    for r in np.unique(root):
        k = root == r
        v = side[k].mean()
        out[k] = 1 if v > 0.5 else 2 if v < -0.5 else 0
    return out


def cut(m, a, b, plane=None, weight=40.0):
    """Cuts along the cheapest edge path from a to b, kept close to a plane (point, normal)."""
    bias = None
    if plane is not None:
        o, n = (np.asarray(k, dtype=float) for k in plane)
        n = n / np.linalg.norm(n)
        bias = lambda q: weight * np.abs((q - o) @ n)
    ids = quads.path(m, int(a), int(b), bias)
    quads.add_seam(m, ids)
    return ids


def level_loop(m, loop, y):
    for i in loop:
        m.v[i, 1] = y


def jacket(p, hem=0.045, tail=0.075, ease=0.013, sleeve_ease=0.015, waist_ease=0.020, belt=None, cuff=0.030, slack=0.09, sleeve_to=None, body_slack=0.45, under=None):
    """Torso and sleeves. Returns (low mesh, settled high mesh, info)."""
    f, v = p.tights_f, p.verts
    y = v[:, 1]
    torso = (p.arm[f] < 0.5).all(1) & (v[f][:, :, 1].mean(1) > hem) & (p.neck[f].mean(1) < 0.45)
    wrist, elbow = p.j["hand.L"][0], p.j["forearm.L"][0]
    sl = (p.arm[f] >= 0.5).any(1) & (p.neck[f].mean(1) < 0.45)
    lim = cuff if sleeve_to is None else sleeve_to
    keep = np.ones(len(f), dtype=bool)
    for s in (1, -1):
        m = np.array([s, 1, 1])
        up = (elbow - wrist) * m
        ln = np.linalg.norm(up)
        up = up / ln
        along = (v - wrist * m) @ up
        keep &= ~((v[f][:, :, 0].mean(1) * s > 0) & sl & (along[f].mean(1) < lim) & (p.arm[f].mean(1) > 0.9))
    m0 = quads.extract(v, f[(torso | sl) & keep], p.w, zone=0)
    arm = p.arm[m0.src]
    n = quads.normals(m0.v, m0.f)
    hip_y, chest_y = p.up("hips"), p.up("spine_03")
    yy = m0.v[:, 1]
    waist = np.exp(-(((yy - (hip_y + 0.10)) / 0.075) ** 2))
    e = np.where(arm > 0.5, sleeve_ease, ease + (waist_ease - ease) * waist)
    m0.v = m0.v + n * e[:, None]
    bd = quads.boundary_vertices(m0.f)
    m0.v = quads.taubin(m0.v, m0.f, 7, keep=bd)
    # straight edges
    info = {}
    for loop in quads.loops(m0.f):
        c = m0.v[loop].mean(0)
        if abs(c[0]) > 0.25:
            s = np.sign(c[0])
            up = (elbow - wrist) * np.array([s, 1, 1])
            up /= np.linalg.norm(up)
            w0 = wrist * np.array([s, 1, 1])
            for i in loop:
                m0.v[i] += up * (lim - (m0.v[i] - w0) @ up)
            info["cuff_" + ("L" if s > 0 else "R")] = loop
        elif c[1] < chest_y:
            level_loop(m0, loop, hem + 0.008)
            info["hem"] = loop
        else:
            info["neck"] = loop
    if tail > 0:
        m0, rings = extend_loop(m0, info["hem"], np.array([0, -tail / 3, 0]), 3, flare=0.004)
        info["hem"] = rings[-1]
    sleeve = m0.w[:, [i for n, i in p.ix.items() if n.split(".")[0] in ("upperarm", "forearm", "forearm_twist", "hand")]].sum(1)
    fa = (sleeve[m0.f].mean(1) > 0.5) * np.sign(m0.v[m0.f][:, :, 0].mean(1))
    rough = quads.edges(m0.f)
    lo, hi_ = np.full(len(rough[0]), 99.0), np.full(len(rough[0]), -99.0)
    for k in range(4):
        np.minimum.at(lo, rough[1][:, k], fa)
        np.maximum.at(hi_, rough[1][:, k], fa)
    holes = []
    for s in (1, -1):
        e = rough[0][(lo != hi_)]
        ring = np.unique(e[m0.v[e].mean(1)[:, 0] * s > 0])
        pit, top = ring[np.argmin(m0.v[ring, 1])], ring[np.argmax(m0.v[ring, 1])]
        # the seam lies in one plane through arm pit and shoulder point, front and back half are cut separately
        c = m0.v[ring].mean(0)
        nrm = np.cross(m0.v[top] - m0.v[pit], (0, 0, 1.0))
        nrm /= np.linalg.norm(nrm)
        loop = []
        for side in (1, -1):
            bias = lambda q, side=side: 70 * np.abs((q - m0.v[pit]) @ nrm) + 8 * np.clip(-(q[:, 2] - c[2]) * side - 0.0, 0, 1) * 10
            ids = quads.path(m0, int(pit), int(top), bias)
            quads.add_seam(m0, ids)
            m0.plain |= {(min(a, b), max(a, b)) for a, b in zip(ids[:-1], ids[1:])}
            loop.append(ids)
        info.setdefault("armhole", []).append((m0.v[pit].copy(), nrm))
        closed = loop[0] + loop[1][::-1][1:-1]
        x = m0.v[closed]
        for _ in range(3):
            x = x * 0.5 + 0.25 * (np.roll(x, 1, 0) + np.roll(x, -1, 0))
        keep_ = [0, len(loop[0]) - 1]
        y_ = m0.v[closed].copy()
        y_[[i for i in range(len(closed)) if i not in keep_]] = x[[i for i in range(len(closed)) if i not in keep_]]
        m0.v[closed] = y_
        holes.append(np.array(closed))
    m0.zone = panels(m0, fa)
    holes = np.concatenate(holes)
    for s, side in ((1, "L"), (-1, "R")):
        ring = holes[m0.v[holes, 0] * s > 0]
        pit, top = ring[np.argmin(m0.v[ring, 1])], ring[np.argmax(m0.v[ring, 1])]
        hemv = np.array(info["hem"])
        hemv = hemv[np.argmax(m0.v[hemv, 0] * s - 0.5 * np.abs(m0.v[hemv, 2] - m0.v[pit, 2]))]
        cut(m0, pit, hemv, (m0.v[pit], (0, 0, 1)))
        nk = np.array(info["neck"])
        nk = nk[np.argmax(m0.v[nk, 0] * s)]
        cut(m0, top, nk, (m0.v[top], (0, 0, 1)))
        cf = np.array(info["cuff_" + side])
        axis = (wrist - elbow) * np.array([s, 1, 1])
        down = np.array([-0.5 * s, -1.0, -0.2])
        down -= (down @ axis) * axis / (axis @ axis)
        end = cf[np.argmax(m0.v[cf] @ down)]
        mid = np.nonzero(np.abs((m0.v - elbow * np.array([s, 1, 1])) @ axis / np.linalg.norm(axis)) < 0.02)[0]
        mid = mid[(m0.v[mid, 0] * s > 0.2)]
        mid = mid[np.argmax((m0.v[mid] - elbow * np.array([s, 1, 1])) @ down)]
        cut(m0, pit, mid)
        cut(m0, mid, end)
    info["elbow"], info["wrist"] = elbow, wrist
    hi = quads.subdivide(quads.subdivide(m0))
    pins = np.zeros(len(hi.v))
    low_y = hi.v[:, 1]
    for name in ("neck", "cuff_L", "cuff_R"):
        if name not in info:
            continue
        ring = m0.v[info[name]]
        d = np.min(np.linalg.norm(hi.v[:, None] - ring[None], axis=2), 1) if len(ring) < 64 else None
        pins[d < (0.022 if name == "neck" else 0.030)] = 1.0
    if belt is not None:
        on = (np.abs(low_y - belt) < 0.017) & (np.abs(hi.v[:, 0]) < 0.28)
        # draw the cloth in to the belt radius
        body = quads.extract(v, p.tights_f, p.w)
        bn = quads.normals(body.v, body.f)
        for i in np.nonzero(on)[0]:
            q = np.argmin(((body.v - hi.v[i]) ** 2).sum(1))
            hi.v[i] = body.v[q] + bn[q] * 0.010 + (hi.v[i] - body.v[q] - bn[q] * ((hi.v[i] - body.v[q]) @ bn[q]))
        pins[on] = 1.0
    arm_hi = hi.w[:, [i for n, i in p.ix.items() if n.split(".")[0] in ("upperarm", "forearm", "forearm_twist", "hand")]].sum(1)
    loose = body_slack + (1 - body_slack) * np.clip(arm_hi, 0, 1)
    if belt is not None:
        loose = np.maximum(loose, 0.85 * np.exp(-(((hi.v[:, 1] - belt - 0.05) / 0.05) ** 2)))
    col = [(v, p.skin_f)] + ([(under.v, under.f)] if under is not None else [])
    hi.v = cloth.drape(hi, col, pins, slack=slack, slack_weight=loose)
    hi.v = quads.laplacian(hi.v, hi.f, 1, 0.5)
    low = m0.copy()
    sm = quads.laplacian(hi.v, hi.f, 4, 0.5)
    low.v = sm[: len(m0.v)]
    return low, hi, info


def trousers(p, top=None, bottom=-0.55, ease=0.016, knee_ease=0.018, slack=0.07):
    f, v = p.tights_f, p.verts
    top = p.up("hips") + 0.07 if top is None else top
    cy = v[f][:, :, 1].mean(1)
    m0 = quads.extract(v, f[(cy < top) & (cy > bottom) & (p.arm[f].mean(1) < 0.5)], p.w, zone=0)
    n = quads.normals(m0.v, m0.f)
    knee = p.up("shin.L")
    yy = m0.v[:, 1]
    e = ease + (knee_ease - ease) * np.exp(-(((yy - knee) / 0.10) ** 2))
    e *= np.clip((top - yy) / 0.10, 0.35, 1)
    m0.v = m0.v + n * e[:, None]
    bd = quads.boundary_vertices(m0.f)
    m0.v = quads.taubin(m0.v, m0.f, 6, keep=bd)
    info = {}
    for loop in quads.loops(m0.f):
        c = m0.v[loop].mean(0)
        if c[1] > p.up("hips") - 0.02:
            info["waist"] = loop
            level_loop(m0, loop, top)
        else:
            info["ankle_" + ("L" if c[0] > 0 else "R")] = loop
            level_loop(m0, loop, bottom)
    crotch = np.nonzero(np.abs(m0.v[:, 0]) < 0.004)[0]
    crotch = crotch[np.argmin(m0.v[crotch, 1])]
    waist = np.array(info["waist"])
    for z in (1, -1):
        c = waist[np.argmax(m0.v[waist, 2] * z - 3 * np.abs(m0.v[waist, 0]))]
        cut(m0, crotch, c, ((0, 0, 0), (1, 0, 0)), 400)
    for s, side in ((1, "L"), (-1, "R")):
        an = np.array(info["ankle_" + side])
        cut(m0, crotch, an[np.argmin(m0.v[an, 0] * s)], (p.j["shin.L"][0], (0, 0, 1)), 60)
        cut(m0, waist[np.argmax(m0.v[waist, 0] * s)], an[np.argmax(m0.v[an, 0] * s)], (p.j["shin.L"][0], (0, 0, 1)), 60)
    hi = quads.subdivide(quads.subdivide(m0))
    pins = ((hi.v[:, 1] > top - 0.025) | (hi.v[:, 1] < bottom + 0.02)).astype(float)
    hi.v = cloth.drape(hi, [(v, p.skin_f)], pins, slack=slack)
    hi.v = quads.laplacian(hi.v, hi.f, 1, 0.5)
    low = m0.copy()
    low.v = quads.laplacian(hi.v, hi.f, 4, 0.5)[: len(m0.v)]
    return low, hi, info


def boot(p, top=-0.535, ease=0.006, shaft=0.012, flare=0.006):
    """Left boot upper from the sock-like foot of the helper mesh."""
    f, v = p.tights_f, p.verts
    c = v[f].mean(1)
    m0 = quads.extract(v, f[(c[:, 1] < top) & (c[:, 0] > 0)], p.w, zone=0)
    ankle, toe = p.j["foot.L"][0], p.j["toes.L"][0]
    n = quads.normals(m0.v, m0.f)
    y = m0.v[:, 1]
    up = np.clip((y - ankle[1]) / (top - ankle[1]), 0, 1)
    e = ease + (shaft - ease) * up + flare * up**4
    m0.v = m0.v + n * e[:, None]
    bd = quads.boundary_vertices(m0.f)
    foot = np.nonzero(m0.v[:, 1] > ankle[1] + 0.05)[0]
    m0.v = quads.laplacian(m0.v, m0.f, 6, 0.5, keep=np.union1d(bd, foot))
    m0.v = quads.taubin(m0.v, m0.f, 6, keep=bd)
    # roomy, rounded toe box
    t = np.clip((m0.v[:, 2] - toe[2]) / 0.05, 0, 1)
    low_part = np.clip((ankle[1] - m0.v[:, 1]) / 0.03, 0, 1)
    m0.v[:, 2] += 0.010 * t * low_part
    m0.v[:, 1] += 0.009 * np.sin(np.clip((m0.v[:, 2] - toe[2] + 0.02) / 0.075, 0, 1) * np.pi) * (m0.v[:, 1] > p.ground + 0.012)
    m0.v[:, 1] = np.maximum(m0.v[:, 1], p.ground + 0.003)
    for loop in quads.loops(m0.f):
        if m0.v[loop][:, 1].mean() > ankle[1]:
            level_loop(m0, loop, top)
            rim = loop
    # the sole is a separate piece
    q = m0.v[m0.f]
    flat = (q[:, :, 1].max(1) < p.ground + 0.006)
    src, seams = m0.src, m0.seams
    m0 = QuadKeep(m0, ~flat)
    _ = src, seams
    back = np.array(rim_ids(m0, top))
    a = back[np.argmin(m0.v[back, 2])]
    lowb = quads.boundary_vertices(m0.f)
    lowb = lowb[m0.v[lowb, 1] < p.ground + 0.02]
    b = lowb[np.argmin(m0.v[lowb, 2] + 2 * np.abs(m0.v[lowb, 0] - m0.v[a, 0]))]
    cut(m0, a, b, (m0.v[a], (1, 0, 0)), 80)
    return m0


def QuadKeep(m, mask):
    """The faces of a mesh where mask holds, with unused vertices removed."""
    ids, inv = np.unique(m.f[mask], return_inverse=True)
    out = quads.QuadMesh(m.v[ids], inv.reshape(-1, 4), m.w[ids], m.uv[mask], m.zone[mask])
    pos = {int(i): k for k, i in enumerate(ids)}
    out.seams = {(pos[a], pos[b]) for a, b in m.seams if a in pos and b in pos}
    out.plain = {(pos[a], pos[b]) for a, b in m.plain if a in pos and b in pos}
    out.src = m.src[ids] if len(m.src) == len(m.v) else ids
    return out


def rim_ids(m, top):
    b = quads.boundary_vertices(m.f)
    return [i for i in b if abs(m.v[i, 1] - top) < 0.012]


def vest(p, low, hi, hem=0.07, gap=0.030, vneck=0.20, lift=0.010, smooth=10):
    """Sleeveless vest that lies on the settled jacket, open in front."""
    b = low.copy()
    c = b.v[b.f].mean(1)
    neck = p.up("neck")
    zc = np.median(b.v[:, 2])
    front = c[:, 2] > zc
    width = gap + 0.055 * np.clip((c[:, 1] - (neck - vneck)) / vneck, 0, 1) ** 1.3
    keep = (b.zone == 0) & (c[:, 1] > hem) & ~(front & (np.abs(c[:, 0]) < width)) & (c[:, 1] < neck + 0.015)
    m = QuadKeep(b, keep)
    bd = quads.boundary_vertices(m.f)
    m.v = quads.laplacian(m.v, m.f, smooth, 0.5, keep=bd)
    u, _i, cnt = quads.edges(m.f)
    e = u[cnt == 1]
    for _ in range(4):
        s, d = np.zeros_like(m.v), np.zeros(len(m.v))
        for x, y in ((0, 1), (1, 0)):
            np.add.at(s, e[:, x], m.v[e[:, y]])
            np.add.at(d, e[:, x], 1)
        on = d > 0
        m.v[on] = 0.5 * m.v[on] + 0.5 * s[on] / d[on][:, None]
    n = quads.normals(m.v, m.f)
    for _ in range(4):
        n = quads.laplacian(n, m.f, 1, 0.5)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
    m.v = m.v + n * lift
    m.seams, m.plain = set(), set()
    # side seams
    bd = quads.boundary_vertices(m.f)
    for s in (1, -1):
        low_b = bd[m.v[bd, 1] < hem + 0.04]
        arm_b = bd[(m.v[bd, 0] * s > 0.10) & (m.v[bd, 1] > hem + 0.15)]
        a = arm_b[np.argmin(m.v[arm_b, 1])]
        z = m.v[a, 2]
        b_ = low_b[np.argmax(m.v[low_b, 0] * s - np.abs(m.v[low_b, 2] - z))]
        cut(m, a, b_, (m.v[a], (0, 0, 1)))
        top = bd[(m.v[bd, 1] > p.up("upperarm.L")) & (m.v[bd, 0] * s > 0)]
        o = top[np.argmax(m.v[top, 0] * s)]
        i = top[np.argmin(m.v[top, 0] * s + 0.5 * np.abs(m.v[top, 2] - m.v[o, 2]))]
        cut(m, o, i, (m.v[o], (0, 0, 1)))
    return m


def skin_part(p, face_mask):
    """Body faces with the original UV layout of the base mesh."""
    b = mh.base()
    sel = np.nonzero(b["groups"] == "body")[0][face_mask]
    m = quads.extract(p.verts, b["faces"][sel], p.w)
    m.uv = b["uvs"][b["face_uvs"][sel]]
    return m
