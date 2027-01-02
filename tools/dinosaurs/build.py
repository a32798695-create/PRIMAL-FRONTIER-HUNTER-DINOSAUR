#!/usr/bin/env python3
"""Builds one animal: python3 tools/dinosaurs/build.py <species> [--stages geo,tex,anim,glb] [--size 2048]

geo   sculpt, mesh, atlas, skeleton, weights (cached in tools/dinosaurs/out)
tex   albedo, normal and ORM textures -> assets/textures/dinosaurs/<species>/
anim  clips and their check numbers (cached)
glb   model with skeleton and clips -> assets/models/dinosaurs/<species>.glb, runtime data -> <species>_rig.json"""
import argparse
import importlib
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import numpy as np

from dinolib import bake, export, feathers, gltf, grid, model, rig, skin


def geo(sp, name, cache, coarse=1.0):
    sc = sp.sculpt()
    program = sc.compile()
    g = grid.build(program, sc.regs["body"], sp.GRID["bounds"], sp.GRID["knots"], coarse)
    r = rig.build(sc, sp.RIG)
    opt = getattr(sp, "MESH", {})
    m = model.build(sc, program, grid.extract(g), r, sp.RIG, opt.get("triangles", 7600),
                    lambda p: model.detail_map(sc, p, spec=sp.RIG, **opt.get("detail", {})), opt.get("density", {}))
    with open(cache, "wb") as f:
        pickle.dump((sc, g, r, m), f)
    tris = 2 * (len(m.f) + sum(len(p.f) for p in m.parts))
    print(f"geo: {len(r.names)} bones, {tris} triangles, {2 * (len(m.v) + sum(len(p.v) for p in m.parts))} vertices, atlas use {m.used:.2f}, "
          f"{m.scale * 2048:.0f} texels/m at 2048")


MATERIAL = """[gd_resource type="ShaderMaterial" load_steps=6 format=3]

[ext_resource type="Shader" path="res://assets/shaders/dinosaurs/dino_skin.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/dinosaurs/{id}/{id}_albedo.webp" id="2"]
[ext_resource type="Texture2D" path="res://assets/textures/dinosaurs/{id}/{id}_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://assets/textures/dinosaurs/{id}/{id}_orm.webp" id="4"]
[ext_resource type="Texture2D" path="res://assets/textures/dinosaurs/common/skin_detail_normal.webp" id="5"]

[resource]
shader = ExtResource("1")
shader_parameter/albedo_tex = ExtResource("2")
shader_parameter/normal_tex = ExtResource("3")
shader_parameter/orm_tex = ExtResource("4")
shader_parameter/detail_tex = ExtResource("5")
{params}"""


def material(sp, name, m):
    """Material file; the micro scales keep their size in metres whatever the atlas scale is."""
    p = {"detail_tiling": round(1.0 / m.scale / (0.085 * sp.RIG["leg"]["hip"][1] ** 0.5 * 1.2), 1)}
    p.update(getattr(sp, "MATERIAL", {}))
    path = f"{ROOT}/assets/materials/dinosaurs/{name}.tres"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(MATERIAL.format(id=name, params="".join(f"shader_parameter/{k} = {v}\n" for k, v in p.items())))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("species")
    ap.add_argument("--stages", default="geo,tex,anim,glb")
    ap.add_argument("--size", type=int, default=2048)
    a = ap.parse_args()
    sp = importlib.import_module("species." + a.species)
    os.makedirs(f"{HERE}/out", exist_ok=True)
    cache = f"{HERE}/out/{a.species}.pkl"
    stages = a.stages.split(",")
    if "geo" in stages:
        t = time.time()
        geo(sp, a.species, cache)
        print(f"  {time.time() - t:.0f} s")
    sc, g, r, m = pickle.load(open(cache, "rb"))
    if "tex" in stages:
        t = time.time()
        program = sc.compile()
        b = bake.Baker(sc, program, g, m, skin.Coords(sc, r, sp.RIG), sp, a.size)
        n = b.scales(seed=3)
        out = b.run()
        bake.write(out, f"{ROOT}/assets/textures/dinosaurs/{a.species}", a.species, a.size)
        material(sp, a.species, m)
        if hasattr(sp, "FEATHERS"):
            feathers.sheet(f"{ROOT}/assets/textures/dinosaurs/{a.species}/{a.species}_feathers.webp", sp.FEATHERS)
            with open(f"{ROOT}/assets/materials/dinosaurs/{a.species}_1.tres", "w") as f:
                f.write(feathers.MATERIAL.format(id=a.species))
        print(f"tex: {n} scales, {time.time() - t:.0f} s")
    clips_file = f"{HERE}/out/{a.species}_clips.pkl"
    if "anim" in stages:
        from dinolib import clips
        t = time.time()
        done = clips.build(sp, sc, r, m)
        pickle.dump(done, open(clips_file, "wb"))
        print(f"anim: {len(done.clips)} clips, {time.time() - t:.0f} s")
    if "glb" in stages:
        os.makedirs(f"{ROOT}/assets/models/dinosaurs", exist_ok=True)
        done = pickle.load(open(clips_file, "rb")) if os.path.exists(clips_file) else None
        path = f"{ROOT}/assets/models/dinosaurs/{a.species}.glb"
        surfaces = [("skin", model.assemble(m, r))]
        if hasattr(sp, "feathers"):
            cards = feathers.Cards(sc, r)
            sp.feathers(cards)
            surfaces.append(("feathers", cards.mesh()))
        gltf.write(path, a.species, r, surfaces, done.clips if done else {})
        if done:
            export.write(ROOT, sp, sc, r, m, done.clips)
        print(f"glb: {os.path.getsize(path) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
