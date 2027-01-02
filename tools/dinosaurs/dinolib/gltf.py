"""Writes GLB files: one skinned mesh, its skeleton and the clips. Author space (f, h, s) becomes (x = s, y = h, z = -f)."""
import json
import struct

import numpy as np

C = np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]])


def to_engine(v):
    return np.asarray(v, float) @ C.T


def quat(m):
    """Rotation matrices (..., 3, 3) -> quaternions xyzw."""
    m = np.asarray(m, float)
    t = np.stack([1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2],
                  1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]], -1)
    k = t.argmax(-1)
    s = 0.5 / np.sqrt(np.maximum(np.take_along_axis(t, k[..., None], -1)[..., 0], 1e-12))
    a = (m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1])
    b = (m[..., 1, 0] + m[..., 0, 1], m[..., 0, 2] + m[..., 2, 0], m[..., 2, 1] + m[..., 1, 2])
    full = np.stack([np.stack([t[..., 0], b[0], b[1], a[0]], -1), np.stack([b[0], t[..., 1], b[2], a[1]], -1),
                     np.stack([b[1], b[2], t[..., 2], a[2]], -1), np.stack([a[0], a[1], a[2], t[..., 3]], -1)], -2)
    q = np.take_along_axis(full, k[..., None, None], -2)[..., 0, :] * s[..., None]
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


class Writer:
    def __init__(self):
        self.bin = bytearray()
        self.views, self.acc = [], []

    def add(self, a, kind, comp, target=None, bounds=False, normalized=False):
        a = np.ascontiguousarray(a)
        while len(self.bin) % 4:
            self.bin.append(0)
        view = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": a.nbytes}
        if target:
            view["target"] = target
        self.bin += a.tobytes()
        self.views.append(view)
        acc = {"bufferView": len(self.views) - 1, "componentType": comp, "count": len(a), "type": kind}
        if normalized:
            acc["normalized"] = True
        if bounds:
            lo, hi = a.min(0), a.max(0)
            acc["min"], acc["max"] = np.atleast_1d(lo).astype(float).tolist(), np.atleast_1d(hi).astype(float).tolist()
        self.acc.append(acc)
        return len(self.acc) - 1


def rest_matrices(rig):
    """Model space rest transforms of the bones (n, 4, 4) in engine coordinates."""
    n = len(rig.names)
    m = np.tile(np.eye(4), (n, 1, 1))
    m[:, :3, :3] = np.einsum("ij,njk->nik", C, rig.basis)
    m[:, :3, 3] = to_engine(rig.head)
    return m


def write(path, name, rig, surfaces, clips, fps=30):
    """surfaces: [(material name, mesh dict from model.assemble)]; clips: {name: anim.Baked}."""
    w = Writer()
    prims, mats = [], []
    for mat, a in surfaces:
        W = a["weights"]
        o = np.argsort(-W, axis=1)[:, :4]
        q = np.take_along_axis(W, o, 1)
        q = q / q.sum(1, keepdims=True)
        o = np.where(q > 0, o, 0)
        f = a["f"]
        idx = f.reshape(-1).astype(np.uint16 if len(a["v"]) < 65536 else np.uint32)
        attr = {
            "POSITION": w.add(to_engine(a["v"]).astype(np.float32), "VEC3", 5126, 34962, True),
            "NORMAL": w.add(to_engine(a["n"]).astype(np.float32), "VEC3", 5126, 34962),
            "TANGENT": w.add(np.concatenate([to_engine(a["t"]), a["w"][:, None]], 1).astype(np.float32), "VEC4", 5126, 34962),
            "TEXCOORD_0": w.add(a["uv"].astype(np.float32), "VEC2", 5126, 34962),
            "JOINTS_0": w.add(o.astype(np.uint8), "VEC4", 5121, 34962),
            "WEIGHTS_0": w.add(q.astype(np.float32), "VEC4", 5126, 34962)}
        if "color" in a:
            attr["COLOR_0"] = w.add((np.clip(a["color"], 0, 1) * 255 + .5).astype(np.uint8), "VEC4", 5121, 34962, normalized=True)
        prims.append({"attributes": attr, "indices": w.add(idx, "SCALAR", 5123 if idx.dtype == np.uint16 else 5125, 34963), "material": len(mats)})
        mats.append({"name": mat, "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.8}})
    rest = rest_matrices(rig)
    inv = np.linalg.inv(rest)
    nodes, n = [], len(rig.names)
    for i, bone in enumerate(rig.names):
        p = rig.parent[i]
        local = (inv[p] if p >= 0 else np.eye(4)) @ rest[i]
        node = {"name": bone, "translation": local[:3, 3].tolist(), "rotation": quat(local[:3, :3]).tolist()}
        kids = [int(k) for k in np.flatnonzero(rig.parent == i)]
        if kids:
            node["children"] = kids
        nodes.append(node)
    nodes.append({"name": name, "mesh": 0, "skin": 0})
    nodes.append({"name": "rig", "children": [0, n]})
    ibm = w.add(inv.transpose(0, 2, 1).astype(np.float32), "MAT4", 5126)
    anims = []
    for cname, clip in clips.items():
        t = w.add((np.arange(clip.rot.shape[0]) / fps).astype(np.float32), "SCALAR", 5126, None, True)
        ch, sm = [], []

        def track(bone, prop, values):
            sm.append({"input": t, "output": values, "interpolation": "LINEAR"})
            ch.append({"sampler": len(sm) - 1, "target": {"node": bone, "path": prop}})

        for b in range(n):
            q = clip.rot[:, b]
            still = np.abs(q - q[0]).max() < 2e-5
            if still and np.abs(np.abs((q[0] * np.array(nodes[b]["rotation"])).sum()) - 1) < 1e-7:
                pass
            else:
                track(b, "rotation", w.add(np.round(q * 32767).astype(np.int16), "VEC4", 5122, normalized=True))
            if clip.move[b]:
                track(b, "translation", w.add(clip.pos[:, b].astype(np.float32), "VEC3", 5126))
            if clip.scale is not None and b in clip.scale:
                track(b, "scale", w.add(clip.scale[b].astype(np.float32), "VEC3", 5126))
        anims.append({"name": cname, "channels": ch, "samplers": sm})
    doc = {"asset": {"version": "2.0", "generator": "dinolib"}, "scene": 0, "scenes": [{"nodes": [n + 1]}], "nodes": nodes,
           "meshes": [{"name": name, "primitives": prims}], "materials": mats,
           "skins": [{"joints": list(range(n)), "inverseBindMatrices": ibm, "skeleton": 0}],
           "buffers": [{"byteLength": 0}], "bufferViews": w.views, "accessors": w.acc}
    if anims:
        doc["animations"] = anims
    while len(w.bin) % 4:
        w.bin.append(0)
    doc["buffers"][0]["byteLength"] = len(w.bin)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(w.bin)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(w.bin), 0x004E4942) + bytes(w.bin))
