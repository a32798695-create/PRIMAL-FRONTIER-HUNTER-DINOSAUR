#!/usr/bin/env python3
"""Paints the particle sheet of the dinosaurs and writes the effect scenes scenes/fx/dino_*.tscn.

    python3 tools/dinosaurs/effects.py            sheet and scenes
    python3 tools/dinosaurs/effects.py scenes     only the scenes

The sheet has 4 x 4 cells: row 0 dust clouds, row 1 clods of earth, row 2 drops and splashes, row 3 vapour and hide flakes.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "assets/textures/dinosaurs/fx_sheet.png"
N = 256


def fractal(seed, n=N, octaves=5, base=3, gain=.55):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n))
    amp = 1.0
    for o in range(octaves):
        k = base * 2 ** o + 1
        g = rng.random((k, k))
        out += amp * ndimage.zoom(g, n / k, order=3, mode="nearest")[:n, :n]
        amp *= gain
    out -= out.min()
    return out / out.max()


def grid():
    a = (np.arange(N) + .5) / N * 2 - 1
    x, y = np.meshgrid(a, a)
    return x, y, np.hypot(x, y)


def lit(height, strength=3.0):
    """Shade of a height field from the upper left, 0..1."""
    gy, gx = np.gradient(ndimage.gaussian_filter(height, 1.2))
    s = .5 - (gx * .6 + gy * .8) * strength * N / 32
    return np.clip(s, 0, 1)


def cloud(seed):
    """A puff: many round lobes, torn and thin at the edge, lighter on top."""
    x, y, r = grid()
    rng = np.random.default_rng(seed)
    f = fractal(seed + 50, base=3, octaves=6, gain=.6)
    g = fractal(seed + 90, base=5, octaves=5, gain=.6)
    wx, wy = x + (f - .5) * .34, y + (g - .5) * .34
    body = np.zeros_like(x)
    for i in range(16):
        a, d, q = rng.random() * 6.28, rng.random() ** .7 * .48, rng.uniform(.20, .46)
        rr = np.hypot(wx - np.cos(a) * d, wy - np.sin(a) * d * .85) / q
        body = body + np.clip(1 - rr * rr, 0, 1) ** 1.5 * q
    h = body * (.45 + .9 * f)
    alpha = np.clip(h * 1.55 - .10, 0, 1) ** 1.1 * np.clip((.98 - r) * 3.5, 0, 1)
    light = .58 + .42 * lit(ndimage.gaussian_filter(h, 2), .55) + .05 * (-y)
    return light, alpha * .9


def clod(seed):
    """Crumbs of earth: angular, with a broken surface."""
    x, y, r = grid()
    rng = np.random.default_rng(seed)
    f = fractal(seed + 9, base=5)
    g = fractal(seed + 19, base=9, octaves=4)
    d = np.full_like(x, -9.0)
    h = np.full_like(x, 9.0)
    for k in range(8):
        a = (k + rng.uniform(-.35, .35)) / 8 * 6.28
        side = x * np.cos(a) + y * np.sin(a) * rng.uniform(.95, 1.25) - rng.uniform(.42, .66)
        d = np.maximum(d, side)
        h = np.minimum(h, -side * rng.uniform(1.0, 2.4))
    d = d + (g - .5) * .16
    h = np.minimum(h, .42) + (f - .5) * .22 + (g - .5) * .10
    alpha = np.clip(-d * 24, 0, 1)
    return np.clip(.22 + .78 * lit(h, .55), 0, 1) * (.65 + .45 * f), alpha


def drop(seed):
    """Splash: a torn sheet with beads."""
    x, y, r = grid()
    rng = np.random.default_rng(seed)
    h = np.zeros_like(x)
    for _ in range(26):
        a, d = rng.random() * 6.28, rng.random() ** .6 * .80
        q = rng.uniform(.025, .13) * (1.15 - d)
        px, py = np.cos(a) * d, np.sin(a) * d
        long = 1.0 + 2.6 * d
        u = (x - px) * np.cos(a) + (y - py) * np.sin(a)
        v = -(x - px) * np.sin(a) + (y - py) * np.cos(a)
        rr = np.hypot(u / long, v) / q
        h = np.maximum(h, np.sqrt(np.clip(1 - rr * rr, 0, 1)) * q * 4)
    alpha = np.clip(h * 3.5, 0, 1)
    shine = np.clip(lit(h, 1.0) - .62, 0, 1) * 2.4
    return np.clip(.55 + .35 * lit(h, .7) + shine, 0, 1), alpha * .85


def vapour(seed):
    """Thin breath: soft, streaky."""
    x, y, r = grid()
    f = fractal(seed, base=2, octaves=6, gain=.62)
    f2 = fractal(seed + 5, base=3, octaves=4)
    alpha = np.exp(-(r * 1.75) ** 2) * np.clip(f * 1.7 - .45, 0, 1) * (.5 + .7 * f2) * np.clip((1 - r) * 4, 0, 1)
    return .85 + .15 * f, np.clip(alpha * 1.25, 0, 1)


def flake(seed):
    """Scuffed hide: a thin curved chip."""
    x, y, r = grid()
    rng = np.random.default_rng(seed)
    c, s = np.cos(.5 + seed), np.sin(.5 + seed)
    u, v = x * c + y * s, -x * s + y * c
    v = v + .35 * u * u - .1
    d = np.hypot(u / .62, v / rng.uniform(.17, .26))
    alpha = np.clip((1 - d) * 9, 0, 1)
    return np.clip(.55 + .45 * (1 - d) + .2 * fractal(seed + 3), 0, 1), alpha


def paint():
    sheet = np.zeros((N * 4, N * 4, 4), np.float32)
    rows = [[cloud(3 + i * 7) for i in range(4)], [clod(20 + i) for i in range(4)], [drop(40 + i) for i in range(4)], [vapour(60), vapour(61), flake(2), flake(5)]]
    for j, row in enumerate(rows):
        for i, (light, alpha) in enumerate(row):
            cell = sheet[j * N:(j + 1) * N, i * N:(i + 1) * N]
            cell[..., :3] = np.clip(light, 0, 1)[..., None]
            cell[..., 3] = np.clip(alpha, 0, 1)
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((sheet * 255 + .5).astype(np.uint8)).save(SHEET)
    # Ring of pressed air and dust on the ground.
    n = 512
    a = (np.arange(n) + .5) / n * 2 - 1
    x, y = np.meshgrid(a, a)
    r, t = np.hypot(x, y), np.arctan2(y, x)
    f = ndimage.zoom(fractal(99), 2, order=1)
    w = .80 + .03 * np.sin(t * 7 + 1) + .05 * (f - .5)
    ring = np.exp(-((r - w) / .055) ** 2) * (.45 + .8 * f) + .30 * np.exp(-((r - w + .16) / .14) ** 2) * f
    ring *= np.clip((1 - r) * 12, 0, 1)
    img = np.zeros((n, n, 4), np.float32)
    img[..., :3] = 1
    img[..., 3] = np.clip(ring, 0, 1)
    Image.fromarray((img * 255 + .5).astype(np.uint8)).save(SHEET.with_name("fx_ring.png"))


# ------------------------------------------------------------------ scenes

CLOUD, CLOD, DROP, VAPOUR, FLAKE = (0, 3), (4, 7), (8, 11), (12, 13), (14, 15)
GROW = [(0, .35), (.25, .8), (1, 1)]
SHRINK = [(0, 1), (.7, .9), (1, .55)]
SOFT = [(0, 0), (.08, 1), (.35, .7), (1, 0)]
QUICK = [(0, 1), (.7, 1), (1, 0)]


def emitter(name, cells, amount, life, speed, size, color, spread=25, direction=(0, 1, 0), flat=0, gravity=-9.8, damping=(0, 0), radius=.1,
            grow=GROW, fade=SOFT, burst=.95, spin=40, tint=True, pos=(0, 0, 0), vary=.12, lit_=True):
    return locals()


EFFECTS = {
    # size 1 is a footprint of about half a metre
    "dino_step_dust": dict(life=1.7, parts=[
        emitter("Dust", CLOUD, 9, 1.5, (.5, 1.5), (.55, 1.05), (.80, .70, .56, .55), spread=180, direction=(1, .1, 0), flat=.86, gravity=.35, damping=(1.1, 2.0), radius=.22),
        emitter("Crumbs", CLOD, 7, .7, (1.0, 2.3), (.03, .075), (.50, .40, .30, 1), spread=48, radius=.25, grow=SHRINK, fade=QUICK, spin=300)]),
    "dino_step_mud": dict(life=1.1, parts=[
        emitter("Splash", DROP, 8, .55, (1.1, 2.5), (.10, .24), (.34, .27, .20, .95), spread=52, radius=.25, grow=SHRINK, fade=QUICK, spin=90),
        emitter("Clods", CLOD, 7, .75, (1.2, 2.8), (.03, .08), (.30, .23, .17, 1), spread=45, radius=.22, grow=SHRINK, fade=QUICK, spin=260)]),
    "dino_splash": dict(life=1.4, ring=dict(size=2.6, time=1.2, color=(.85, .93, .96, .5)), parts=[
        emitter("Spray", DROP, 12, .7, (1.4, 3.2), (.14, .34), (.86, .93, .96, .8), spread=42, radius=.28, grow=GROW, fade=QUICK, spin=60, tint=False),
        emitter("Mist", VAPOUR, 4, 1.0, (.3, .9), (.7, 1.2), (.92, .96, .98, .45), spread=70, radius=.3, gravity=-.6, damping=(.5, 1), tint=False)]),
    # size 1 is the fall of a T. rex sized body or a stomp of 7 m
    "dino_shockwave": dict(life=3.0, ring=dict(size=15.0, time=.85, color=(.86, .77, .63, .55)), parts=[
        emitter("Wall", CLOUD, 26, 2.3, (6.0, 8.5), (1.5, 2.7), (.78, .68, .54, .62), spread=180, direction=(1, .02, 0), flat=.97, gravity=.5, damping=(4.5, 6.5), radius=.8, pos=(0, .5, 0)),
        emitter("Column", CLOUD, 10, 2.6, (1.0, 3.0), (1.6, 2.8), (.80, .71, .58, .45), spread=60, gravity=.3, damping=(1.0, 2.0), radius=1.2, pos=(0, .4, 0)),
        emitter("Clods", CLOD, 26, 1.5, (4.0, 9.5), (.07, .22), (.48, .38, .28, 1), spread=58, radius=1.0, grow=SHRINK, fade=QUICK, spin=300)]),
    "dino_impact": dict(life=1.2, parts=[
        emitter("Puff", CLOUD, 6, .8, (.5, 1.7), (.30, .60), (.76, .66, .54, .55), spread=65, gravity=.2, damping=(1.5, 2.5), radius=.08, tint=False),
        emitter("Flakes", FLAKE, 9, .9, (1.2, 3.6), (.035, .085), (.56, .46, .36, 1), spread=62, radius=.08, grow=SHRINK, fade=QUICK, spin=420, tint=False)]),
    # local up is the direction of the voice; size 1.4 is a T. rex
    "dino_roar": dict(life=2.4, parts=[
        emitter("Breath", VAPOUR, 14, 1.5, (2.2, 5.2), (.50, 1.15), (.95, .96, .97, .34), spread=17, gravity=.25, damping=(2.2, 3.4), radius=.10, burst=.35, tint=False),
        emitter("Spittle", DROP, 9, .6, (4.5, 8.5), (.02, .055), (.92, .95, .96, .7), spread=20, radius=.10, grow=SHRINK, fade=QUICK, burst=.5, tint=False)],
        waves=dict(count=3, size=2.6, travel=4.2, time=.95, color=(.93, .95, .97, .10))),
    "dino_venom": dict(life=1.3, parts=[
        emitter("Drops", DROP, 10, .75, (.8, 3.0), (.07, .18), (.50, .62, .16, .95), spread=75, radius=.06, grow=SHRINK, fade=QUICK, spin=60, tint=False),
        emitter("Haze", VAPOUR, 5, 1.1, (.2, .9), (.45, .90), (.62, .74, .26, .55), spread=90, gravity=.1, damping=(.5, 1), radius=.1, tint=False)]),
    "dino_dig": dict(life=1.9, parts=[
        emitter("Dust", CLOUD, 12, 1.7, (.6, 1.9), (.60, 1.15), (.78, .67, .53, .55), spread=180, direction=(1, .15, 0), flat=.8, gravity=.3, damping=(1.2, 2.2), radius=.45),
        emitter("Clods", CLOD, 18, .95, (2.0, 4.6), (.04, .12), (.44, .34, .25, 1), spread=40, radius=.4, grow=SHRINK, fade=QUICK, spin=320)]),
}


def curve(points):
    data = ", ".join(f"Vector2({x}, {y}), 0.0, 0.0, 0, 0" for x, y in points)
    return f"_data = [{data}]\npoint_count = {len(points)}\n"


def scene(name, spec):
    subs, nodes, ids = [], [], {}

    def sub(kind, body):
        key = (kind, body)
        if key not in ids:
            ids[key] = f"s{len(ids) + 1}"
            subs.append(f'[sub_resource type="{kind}" id="{ids[key]}"]\n{body}')
        return f'SubResource("{ids[key]}")'

    title = "".join(p.capitalize() for p in name.split("_"))
    quad = sub("QuadMesh", 'material = ExtResource("2")\n')
    for e in spec["parts"]:
        fade = e["fade"]
        ramp = sub("Gradient", "offsets = PackedFloat32Array(%s)\ncolors = PackedColorArray(%s)\n" % (", ".join(str(x) for x, _ in fade), ", ".join(f"1, 1, 1, {a}" for _, a in fade)))
        v = e["vary"]
        start = sub("Gradient", f"colors = PackedColorArray({1 - v}, {1 - v}, {1 - v}, 1, {1 + v}, {1 + v}, {1 + v}, 1)\n")
        size = sub("Curve", curve(e["grow"]))
        c = e["color"]
        a, b = e["cells"]
        nodes.append(f'''[node name="{e['name']}" type="CPUParticles3D" parent="."]
{"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, %s, %s, %s)" % e["pos"] + chr(10) if any(e["pos"]) else ""}cast_shadow = 0
emitting = false
amount = {e["amount"]}
lifetime = {e["life"]}
one_shot = true
explosiveness = {e["burst"]}
randomness = 0.25
local_coords = false
mesh = {quad}
emission_shape = 1
emission_sphere_radius = {e["radius"]}
direction = Vector3{e["direction"]}
spread = {float(e["spread"])}
flatness = {float(e["flat"])}
gravity = Vector3(0, {e["gravity"]}, 0)
initial_velocity_min = {e["speed"][0]}
initial_velocity_max = {e["speed"][1]}
angular_velocity_min = {-float(e["spin"])}
angular_velocity_max = {float(e["spin"])}
damping_min = {e["damping"][0]}
damping_max = {e["damping"][1]}
angle_min = -180.0
angle_max = 180.0
scale_amount_min = {e["size"][0]}
scale_amount_max = {e["size"][1]}
scale_amount_curve = {size}
color = Color{c}
color_ramp = {ramp}
color_initial_ramp = {start}
anim_offset_min = {(a + .02) / 16:.4f}
anim_offset_max = {(b + .98) / 16:.4f}
metadata/tint = {str(e["tint"]).lower()}
''')
    extra = ""
    ext = ['[ext_resource type="Script" path="res://scripts/dinosaurs/dino_burst.gd" id="1"]', '[ext_resource type="Material" path="res://assets/materials/dinosaurs/fx_lit.tres" id="2"]']
    if "ring" in spec or "waves" in spec:
        ext.append('[ext_resource type="Material" path="res://assets/materials/dinosaurs/fx_ring.tres" id="3"]')
        ring = sub("QuadMesh", 'material = ExtResource("3")\norientation = 1\n')
        r = spec.get("ring") or spec["waves"]
        count = 1 if "ring" in spec else spec["waves"]["count"]
        for i in range(count):
            nodes.append(f'''[node name="Ring{i + 1}" type="MeshInstance3D" parent="."]
visible = false
cast_shadow = 0
mesh = {ring}
''')
        extra = f'ring_size = {float(r["size"])}\nring_time = {r["time"]}\nring_color = Color{r["color"]}\nring_travel = {float(r.get("travel", 0))}\n'
    return f'[gd_scene format=3]\n\n' + "\n".join(ext) + "\n\n" + "\n".join(subs) + f'\n[node name="{title}" type="Node3D"]\nscript = ExtResource("1")\n{extra}metadata/lifetime = {spec["life"]}\n\n' + "\n".join(nodes)


def write_scenes():
    for name, spec in EFFECTS.items():
        (ROOT / f"scenes/fx/{name}.tscn").write_text(scene(name, spec))
    (ROOT / "assets/materials/dinosaurs/fx_lit.tres").write_text('''[gd_resource type="StandardMaterial3D" format=3]

[ext_resource type="Texture2D" path="res://assets/textures/dinosaurs/fx_sheet.png" id="1"]

[resource]
transparency = 1
cull_mode = 2
shading_mode = 2
diffuse_mode = 1
specular_mode = 2
vertex_color_use_as_albedo = true
albedo_texture = ExtResource("1")
backlight_enabled = true
backlight = Color(0.35, 0.33, 0.3, 1)
disable_receive_shadows = true
billboard_mode = 3
billboard_keep_scale = true
particles_anim_h_frames = 4
particles_anim_v_frames = 4
distance_fade_mode = 1
distance_fade_min_distance = 0.4
distance_fade_max_distance = 1.6
''')
    (ROOT / "assets/shaders/dinosaurs/dino_ring.gdshader").write_text('''// Ring of pressed air or dust that runs outwards; colour and strength per instance.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled, diffuse_lambert_wrap;

uniform sampler2D ring : source_color, filter_linear_mipmap, repeat_disable;
instance uniform vec4 tint : source_color = vec4(1.0);

void fragment() {
	ALBEDO = tint.rgb;
	ALPHA = texture(ring, UV).a * tint.a;
}
''')
    (ROOT / "assets/materials/dinosaurs/fx_ring.tres").write_text('''[gd_resource type="ShaderMaterial" format=3]

[ext_resource type="Shader" path="res://assets/shaders/dinosaurs/dino_ring.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/dinosaurs/fx_ring.png" id="2"]

[resource]
render_priority = 1
shader = ExtResource("1")
shader_parameter/ring = ExtResource("2")
''')


if __name__ == "__main__":
    if "scenes" not in sys.argv[1:]:
        paint()
    write_scenes()
