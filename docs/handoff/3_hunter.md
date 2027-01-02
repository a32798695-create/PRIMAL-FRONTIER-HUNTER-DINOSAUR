# Handoff 3 - Hunter, Weapons & Economy

## Status

| Area | State |
|---|---|
| Weapon pipeline (`tools/weapons/gunkit`) | works: geometry, atlas, baked maps, GLB, import settings |
| Basic Hunting Rifle | model and draft textures |
| Everything else | not started |

Order of work: controller and camera -> weapon runtime and view model -> three M1 weapons with animations -> touch controls -> binoculars, tracks,
interaction -> trophy payout, missions -> M1 report -> the other twelve weapons -> full economy, missions, achievements, simulation -> M2 report.

## Conventions I decided on

* Gun space in Blender: metres, X right, Y to the muzzle, Z up, origin = trigger on the bore axis. In Godot: X right, Y up, -Z to the muzzle.
* `Sight` marker = eye position when aiming, its -Z runs along the sight line.
* `GripR` / `GripL` markers describe the hand, not the gun: origin in the middle of the palm grip, -Z = direction from wrist to knuckles,
  +Y = direction from the little finger to the index finger (thumb side). Palm normal is -X for the right hand and +X for the left hand.
* One atlas material per weapon: `assets/materials/weapons/<id>.tres` (ORMMaterial3D), textures `<id>_{albedo,normal,orm}.webp`. Lenses, glass and
  glowing parts have their own shared materials in the same folder.

## Rebuilding weapons

`python3 tools/weapons/sketch.py <id> .scratch/x left,q` quick shape picture (Cycles, no textures).
`tools/common/heavy.sh python3 tools/weapons/build.py <id> [--draft]` writes GLB, textures, import settings. `--draft` = 1024 px.
Then `tools/common/import.sh`. Look at it with `tests/hunter/studio.tscn` and `tools/common/shot.sh`.
