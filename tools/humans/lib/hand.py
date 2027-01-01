"""Splits the base mesh hand into a half-finger leather glove and bare fingertips, with hems and its own UV space.

Everything is built for the LEFT hand; the right one is mirrored later.
"""
from collections import defaultdict

import numpy as np

from . import mh

CUTS = {"thumb": 1.28, "index": 0.82, "middle": 0.95, "ring": 0.84, "pinky": 0.82}


def finger_coords(verts, j, finger, side="L"):
    """t (0 knuckle, 1, 2 joints, 3 tip), distance from the bone line, arc length from the knuckle."""
    pts = np.array([j[f"{finger}_0{k}.{side}"][0] for k in (1, 2, 3)] + [j[f"{finger}_03.{side}"][1]])
    lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    start = np.concatenate([[0], np.cumsum(lens)])
    best = np.full(len(verts), 1e9)
    t = np.zeros(len(verts))
    arc = np.zeros(len(verts))
    axis = np.zeros((len(verts), 3))
    for k in range(3):
        d = pts[k + 1] - pts[k]
        u = ((verts - pts[k]) @ d) / lens[k] ** 2
        uc = np.clip(u, -9 if k == 0 else 0, 9 if k == 2 else 1)
        dist = np.linalg.norm(verts - (pts[k] + uc[:, None] * d), axis=1)
        m = dist < best
        best[m], t[m], arc[m], axis[m] = dist[m], k + uc[m], start[k] + uc[m] * lens[k], d / lens[k]
    return t, best, arc, axis


def vertex_normals(verts, faces):
    faces = np.asarray(faces)
    n = np.zeros_like(verts)
    a, b, c, d = (verts[faces[:, k]] for k in range(4))
    fn = np.cross(c - a, d - b)
    for k in range(4):
        np.add.at(n, faces[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def boundary_loops(faces):
    """Ordered boundary loops; each item is a list of (vertex a, vertex b, face index, corner index)."""
    count = defaultdict(list)
    for fi, q in enumerate(faces):
        m = len(q)
        for k in range(m):
            count[tuple(sorted((q[k], q[(k + 1) % m])))].append((q[k], q[(k + 1) % m], fi, k))
    nxt = {e[0][0]: e[0] for e in count.values() if len(e) == 1}
    loops, seen = [], set()
    for s in list(nxt):
        if s in seen:
            continue
        loop, v = [], s
        while v in nxt and v not in seen:
            seen.add(v)
            loop.append(nxt[v])
            v = nxt[v][1]
        loops.append(loop)
    return loops


class Part:
    """Growing mesh: vertices with weights, quads/tris with corner UVs and a material zone id."""

    def __init__(self):
        self.v, self.w, self.f, self.uv, self.zone = [], [], [], [], []

    def add_vert(self, p, w):
        self.v.append(np.asarray(p, dtype=float))
        self.w.append(np.asarray(w, dtype=float))
        return len(self.v) - 1

    def add_face(self, ids, uvs, zone):
        self.f.append(list(ids))
        self.uv.append([tuple(u) for u in uvs])
        self.zone.append(zone)

    def merge(self, other):
        o = len(self.v)
        self.v += other.v
        self.w += other.w
        self.f += [[i + o for i in q] for q in other.f]
        self.uv += other.uv
        self.zone += other.zone


def build(verts, glove=0.0016, uv_rect=(0.0, 0.0, 1.0, 1.0), hem_uv=0.006, cuff=0.045, cuff_rect=(0.0, 0.0, 0.3, 0.1)):
    """Returns (glove Part, skin Part, info). UVs of the hand go into uv_rect = (u0, v0, u1, v1); the glove reaches
    `cuff` metres up the forearm, and that band is unwrapped as a cylinder into cuff_rect."""
    b = mh.base()
    w, names = mh.weights()
    ix = {n: i for i, n in enumerate(names)}
    j = mh.joints(verts)
    body = b["groups"] == "body"
    F, FU = b["faces"][body], b["face_uvs"][body]
    hand_bones = [ix[n] for n in names if n.endswith(".L") and (n.startswith("hand") or n.split("_")[0] in mh.FINGERS)]
    uvs = b["uvs"]
    wrist, elbow = j["hand.L"][0], j["forearm.L"][0]
    up_arm = (elbow - wrist) / np.linalg.norm(elbow - wrist)
    along = (verts - wrist) @ up_arm  # metres from the wrist towards the elbow
    arm_w = w[:, hand_bones + [ix["forearm.L"], ix["forearm_twist.L"]]].sum(1)
    near = np.linalg.norm(verts - wrist, axis=1) < 0.30
    use = ((arm_w > 0.5) & near)[F].all(1) & (along[F].mean(1) < cuff)
    F, FU = F[use], FU[use]
    # faces above the hand's own UV island get cylinder coordinates
    on_island = (uvs[FU].mean(1)[:, 1] < 0.21)
    band = ~on_island

    v = verts.copy()
    # straight upper edge
    for loop in boundary_loops(F):
        for a, _b, _f, _k in loop:
            v[a] = v[a] + up_arm * (cuff - along[a])
    along = (v - wrist) @ up_arm
    skin_face = np.zeros(len(F), dtype=bool)
    for fn in mh.FINGERS:
        bones = [ix[f"{fn}_0{k}.L"] for k in (1, 2, 3)]
        fw = w[:, bones].sum(1)
        t, _, _, axis = finger_coords(verts, j, fn)
        sel = (fw[F] > 0.5).all(1) & (t[F].mean(1) > CUTS[fn])
        skin_face |= sel
        # straighten the cut line
        for loop in boundary_loops(F[sel]):
            for a, _b, _f, _k in loop:
                seg = min(int(CUTS[fn]), 2)
                length = np.linalg.norm(j[f"{fn}_0{seg+1}.L"][1] - j[f"{fn}_0{seg+1}.L"][0])
                v[a] = v[a] + axis[a] * np.clip(CUTS[fn] - t[a], -0.3, 0.3) * length

    n = vertex_normals(v, F)
    lo, hi = uvs[FU[on_island]].reshape(-1, 2).min(0), uvs[FU[on_island]].reshape(-1, 2).max(0)
    span = (hi - lo).max()
    u0, v0, u1, v1 = uv_rect
    scale = min(u1 - u0, v1 - v0) / span

    def place(uv):
        return (uv - lo) * scale + np.array([u0, v0])

    # cylinder coordinates of the cuff band, seam on the palm side
    side = j["index_01.L"][0] - j["pinky_01.L"][0]
    side = side - (side @ up_arm) * up_arm
    side /= np.linalg.norm(side)
    back = np.cross(side, -up_arm)
    rel = v - wrist
    ang = np.arctan2(rel @ side, rel @ back)  # 0 = back of the hand
    cu0, cv0, cu1, cv1 = cuff_rect
    lowest = along[F[band]].min() if band.any() else 0.0

    def cylinder(ids):
        a = ang[list(ids)]
        if a.max() - a.min() > np.pi:
            a = np.where(a < 0, a + 2 * np.pi, a)
        return np.stack([cu0 + (cu1 - cu0) * (a / (2 * np.pi) + 0.5), cv0 + (cv1 - cv0) * (along[list(ids)] - lowest) / (cuff - lowest)], 1)

    # move bare finger flaps away from the glove in UV space to make room for the hems
    shift = np.zeros((len(F), 2))
    comp = _uv_components(FU, skin_face)
    for ids in comp:
        flap = place(uvs[FU[ids]]).reshape(-1, 2)
        others = place(uvs[FU[~skin_face]]).reshape(-1, 2)
        d2 = ((flap[:, None] - others[None]) ** 2).sum(-1)
        near = flap[d2.min(1) < 1e-10]
        if len(near):
            d = flap.mean(0) - near.mean(0)
            shift[ids] = d / np.linalg.norm(d) * hem_uv * 2.4

    gl, sk = Part(), Part()
    gmap, smap = {}, {}
    for fi, q in enumerate(F):
        uv = cylinder(q) if band[fi] else place(uvs[FU[fi]]) + shift[fi]
        if skin_face[fi]:
            ids = [smap.setdefault(i, None) if smap.get(i) is not None else smap.update({i: sk.add_vert(v[i], w[i])}) or smap[i] for i in q]
            sk.add_face(ids, uv, "skin")
        else:
            ids = [gmap.setdefault(i, None) if gmap.get(i) is not None else gmap.update({i: gl.add_vert(v[i] + n[i] * glove, w[i])}) or gmap[i] for i in q]
            gl.add_face(ids, uv, "glove")

    # hems: the leather edge rolls over and dives under itself down to the skin
    gf = F[~skin_face]
    guv = [cylinder(q) if band[fi] else place(uvs[FU[fi]]) for fi, q in enumerate(F) if not skin_face[fi]]
    loops = boundary_loops(gf)
    for loop in loops:
        ring = [e[0] for e in loop]
        c = np.mean([v[i] for i in ring], 0)
        # outward direction along the limb at this loop
        pts = np.array([v[i] for i in ring])
        _, _, vt = np.linalg.svd(pts - pts.mean(0))
        axis = vt[2]
        inner = np.mean([v[i] for i in np.unique(gf[[e[2] for e in loop]])], 0)
        if (c - inner) @ axis < 0:
            axis = -axis
        lip1, lip2 = {}, {}
        for i in ring:
            lip1[i] = gl.add_vert(v[i] + n[i] * glove * 0.75 + axis * 0.0011, w[i])
            lip2[i] = gl.add_vert(v[i] - n[i] * 0.0002 + axis * 0.0004, w[i])
        for a, b2, fi, k in loop:
            ua, ub = guv[fi][k], guv[fi][(k + 1) % 4]
            mid = guv[fi].mean(0)
            e = ub - ua
            nrm = np.array([e[1], -e[0]])
            nrm /= max(np.linalg.norm(nrm), 1e-9)
            if nrm @ (ua - mid) < 0:
                nrm = -nrm
            o1, o2 = nrm * hem_uv, nrm * hem_uv * 1.8
            gl.add_face([gmap[b2], gmap[a], lip1[a], lip1[b2]], [ub, ua, ua + o1, ub + o1], "hem")
            gl.add_face([lip1[b2], lip1[a], lip2[a], lip2[b2]], [ub + o1, ua + o1, ua + o2, ub + o2], "hem")
    info = {"joints": j, "names": names, "verts": v, "loops": loops, "normals": n, "up_arm": up_arm, "back": back, "side": side}
    return gl, sk, info


def _uv_components(FU, sel):
    """Groups of selected faces connected through shared UV indices."""
    ids = np.nonzero(sel)[0]
    parent = {i: i for i in ids}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    owner = {}
    for i in ids:
        for u in FU[i]:
            if u in owner:
                parent[find(i)] = find(owner[u])
            else:
                owner[u] = i
    groups = defaultdict(list)
    for i in ids:
        groups[find(i)].append(i)
    return [np.array(g) for g in groups.values()]
