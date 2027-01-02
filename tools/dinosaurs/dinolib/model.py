"""Puts the pieces of one animal together: skin half, hard parts, atlas, weights, and the mirrored whole for export."""
import numpy as np

from . import mesh, rig as rig_mod, skin
from .curves import smoothstep


class Model:
    """Right half: v f n t b uv weights groups (split along the texture seams); parts with packed uv."""


def build(sc, program, grid_mesh, rig, spec, triangles, detail, density):
    v0, f0 = mesh.largest_parts(*grid_mesh)
    v, f = mesh.reduce(v0, f0, program, sc.regs["body"], triangles, detail)
    n = mesh.smooth_normals(v, f)
    W = rig_mod.weights(sc, program, rig, spec, v, f)
    g = skin.groups(rig, W)
    # The skin is cut into regions of their own texel density first; xatlas cuts each of them into charts.
    c = {k: w[f].mean(1) for k, w in g.items()}
    label = np.zeros(len(f), int)
    label[c["tail"] > .5] = 1
    label[c["neck"] > .5] = 2
    label[(c["thigh"] + c["shin"]) > .6] = 3
    label[(c["meta"] + c["foot"]) > .5] = 4
    label[(c["forearm"] + c["hand"]) > .5] = 5
    label[(c["head"] + c["jaw"]) > .5] = 6
    label = _clean(label, f, len(v))
    dens = [density.get(k, d) for k, d in (("trunk", 1.0), ("tail", .9), ("neck", 1.12), ("leg", 1.0), ("foot", 1.3), ("hand", 1.4), ("head", 1.9))]
    jobs, used = [], []
    for k in range(7):
        ff = f[label == k]
        if not len(ff):
            continue
        u = np.unique(ff)
        r = np.full(len(v), -1)
        r[u] = np.arange(len(u))
        jobs.append((v[u], r[ff], n[u], dens[k], None))
        used.append(u)
    patches = list({p.share: p for p in reversed(sc.hard)}.values())[::-1]
    for p in patches:
        jobs.append((p.v, p.f, p.n, p.density, p.uv - p.uv.min(0)))
    res, scale, share = mesh.atlas(jobs)
    m = Model()
    idx, uv, ff, k0 = [], [], [], 0
    for (vm, fi, u), own in zip(res, used):
        idx.append(own[vm])
        uv.append(u)
        ff.append(fi + k0)
        k0 += len(vm)
    idx = np.concatenate(idx)
    m.v, m.n, m.uv, m.f = v[idx], n[idx], np.concatenate(uv), np.concatenate(ff)
    m.weights = W[idx]
    m.groups = {k: w[idx] for k, w in g.items()}
    m.t, m.w = mesh.tangents(m.v, m.n, m.uv, m.f)
    m.b = np.cross(m.n, m.t) * m.w[:, None]
    m.scale, m.used = scale, share
    packed = {p.share: u for p, (_, _, u) in zip(patches, res[len(used):])}
    m.patches = patches
    m.parts = sc.hard
    for p in sc.hard:
        p.uvp = packed[p.share]
        assert len(p.uvp) == len(p.v), (p.kind, p.share)
        p.t, p.w = mesh.tangents(p.v, p.n, p.uvp, p.f)
        p.weights = _part_weights(p, rig, v, W)
    return m


def _clean(label, f, n):
    """Removes single stray triangles of another region."""
    for _ in range(3):
        count = np.zeros((n, label.max() + 1))
        for k in range(3):
            np.add.at(count, (f[:, k], label), 1)
        s = count[f].sum(1)
        s[np.arange(len(f)), label] += 1.5
        label = s.argmax(1)
    return label


def _part_weights(p, rig, v, W):
    w = np.zeros((len(p.v), len(rig.names)))
    if p.bone:
        name = p.bone if p.bone in rig.index else p.bone + ".R"
        w[:, rig.index[name]] = 1.0
        return w
    near = np.argsort(np.linalg.norm(v - p.anchor, axis=1))[:6]
    d = np.linalg.norm(v[near] - p.anchor, axis=1)
    k = np.exp(-d / (d.mean() + 1e-6))
    w[:] = rig_mod.limit((W[near] * k[:, None]).sum(0, keepdims=True) / k.sum())
    return w


def assemble(m, rig):
    """Whole animal: dict of arrays in author coordinates. Skin and parts are one mesh with one material."""
    out = {k: [] for k in ("v", "n", "t", "w", "uv", "weights", "f", "kind")}
    flip = np.array([1.0, 1.0, -1.0])
    start = 0

    def put(v, n, t, w, uv, weights, f, kind, left):
        nonlocal start
        if left:
            v, n, t, w, weights, f = v * flip, n * flip, t * flip, -w, rig_mod.mirror_weights(rig, weights), f[:, ::-1]
        out["v"].append(v)
        out["n"].append(n)
        out["t"].append(t)
        out["w"].append(w)
        out["uv"].append(uv)
        out["weights"].append(weights)
        out["f"].append(f + start)
        out["kind"].append(np.full(len(v), kind))
        start += len(v)

    for left in (False, True):
        put(m.v, m.n, m.t, m.w, m.uv, m.weights, m.f, 0, left)
        for p in m.parts:
            if left and p.middle:
                continue
            put(p.v, p.n, p.t, p.w, p.uvp, p.weights, p.f, 1, left)
    return {k: np.concatenate(a) for k, a in out.items()}


def detail_map(sc, p, head=3.0, hand=2.0, foot=1.8, spec=None):
    """How much more exact the simplifier keeps head, hands and feet."""
    c = sc.marks["head_frame"].points((.5, .25, 0))
    hs = sc.marks["head_scale"]
    w = np.ones(len(p))
    w += (head - 1) * (1 - smoothstep(.55 * hs, 1.15 * hs, np.linalg.norm((p - c) * (1, 1, 1), axis=1)))
    for key, k, a in (("arm", "knuckle", hand), ("leg", "toe", foot)):
        q = np.asarray(spec[key][k], float)
        size = np.linalg.norm(np.asarray(spec[key][k], float) - np.asarray(spec[key]["wrist" if key == "arm" else "ankle"], float)) * 1.1
        w += (a - 1) * (1 - smoothstep(size, size * 1.9, np.linalg.norm(p - q, axis=1)))
    return w
