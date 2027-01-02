# World and environment - handoff

## Status
**Works:** offline land generator (relief, erosion, rivers, canyons, crater, ruins terraces, roads), material maps, twelve self-made ground sets,
solved atmosphere, `World` scene with terrain renderer, whole-map collision and sky (first version, still being judged in pictures).

**Next (M1):** water, plants with LOD and streaming, grass, places and POI data, main camp, weather.

**Known faults:** nothing places plants, water surfaces or places yet.

## How it fits together
`tools/world/*.py` -> `.scratch/` (raw arrays, not in git) -> `pack_*.py|gd` -> `assets/**/environment`, `data/world` -> `scripts/world/*.gd`.

| Step | Command (from `tools/world`) | Time |
|---|---|---|
| land | `python3 gen_terrain.py 1` | 50 s |
| maps | `python3 gen_maps.py` | 10 s |
| ground sets | `python3 gen_ground.py [names]`, then `python3 pack_arrays.py ground` | 3 min |
| land textures and arrays | `python3 pack_terrain.py`, then `godot --headless --path ../.. --script res://tools/world/pack_world.gd` | 20 s |
| sky | `python3 gen_sky.py; python3 gen_sky_textures.py`, then `pack_sky.gd` the same way | 1 min |

Run `tools/common/import.sh` afterwards.

## Runtime
* `World` (`scripts/world/world.gd`) implements `WorldBase`; every query reads `WorldData` and works for the whole map at any time.
* `WorldData` heights are exact: drawn triangles, collision and `height()` share the same diagonal (checked: 20 000 rays, worst difference 0.4 mm).
* `TerrainCollision` keeps all 256 height-map tiles alive (90 ms to build on the test machine), near ones first.
* `TerrainRenderer`: quadtree of patches, morphing in the vertex shader, four shader variants by `terrain_detail`.
* `SkyDirector`: sun, moon, visible dome, ambient sky, fog, environment.

## Data of camp places (agreed with the lead)

Every point is a Dictionary `{position: Vector3 on the ground, yaw: radians (person looks along -Z turned by yaw), kind: StringName, ...}`.

* `work_points`, kind = what the person does there: `hammer` (in front of a bench or crate 0.95 m high, 0.45 m from its edge), `saw` (the same), `dig` (open soil in front), `chop` (block 0.9 m in front, 0.4 m high),
  `table` (researcher at a table), `kneel` (something small 0.45 m in front), `crate_from` / `crate_to` (0.5 m in front of a stack of crates), `look` (tower platform, camp edge), `idle` (talk places in pairs: same key
  `pair`: int, 1.1 m apart, facing each other).
* `sit_points`: position = MIDDLE of the seat on the ground, yaw = where the person looks (towards the fire), `height` = top of the seat above the ground (0.40-0.50). 0.9 m free in front of each seat.
* Confirmed distances (newer than the list above): stand 0.55-0.75 m from the edge of benches and tables (tops 0.90-0.95 m); `chop` stump 0.35-0.45 m high, its middle 0.85 m in front; crates (0.46 x 0.34 x 0.34 m) 0.6 m in front.
* `obstacles_near` must also return tents, tables, crates, logs, fences and other camp props as circles (long things as several circles).
* Ready tools to lay around: `res://assets/models/humans/camp_tools.glb` (Hammer, Saw, Shovel, Axe, Crate) with `res://assets/materials/humans/camp_tools.tres`. Example camp: `tests/people/camp_world.gd`, simulation `tests/people/camp_sim.tscn`.
* `trader_point`, `board_point`: one dictionary each. The trader stands behind the counter facing the customer; `board_point` is where the player stands to read.
* `patrol_points`: Array[Vector3], closed walk, 6-10 points, 25-70 m from the centre, straight lines between neighbours free of steep slopes, deep water and big rocks.
* `shelter_points`: Array[Vector3], 4-8 points behind or inside tents.
* Main camp: about 9 work points of mixed kinds, 2 talk pairs, 4 sit points at the fire. Other camps: 4-5 work points, 1 pair, 2-3 sit points, shelter and patrol points.
* One more POI kind `patrol_route`, data `{"points": Array[Vector3]}`: 3-4 routes between camps along roads or easy ground, 20-60 m between points.
* Size reference: `res://assets/models/humans/{hunter,researcher,researcher_f,worker,trader,ranger}.tscn` (AnimationPlayer: idle, walk, sit, hammer, ...).

## Division of work (changed by the lead)

The lead builds the post stack (AO, contact shadows, sun shafts, motion blur, grading, vignette, DOF helper, bloom tuning), rain streaks, splashes, drips, mist, gusts with leaves, floating life and all `scenes/fx/env_*`
in `scripts/fx/`, `assets/shaders/fx/`, `assets/textures/fx/`, `scenes/fx/world_fx.tscn`. `GameScene` adds `world_fx.tscn`; the menu diorama instantiates it as a child as soon as it exists.
World keeps: sky, sun, moon, ambient light, fog, lightning flash and bolts, wet ground, puddles, rain rings on water, waterfall foam and mist, campfire flames and smoke.

Actions of `Interactable.payload.action`: "trade", "board", "sleep", "supplies", "nest" (+ "species"), "lore" (+ "text", one or two sentences), "feed". Optional scene that the lead loads when it exists:
`scenes/environments/scent_post.tscn`, a weathered dead trunk or standing stone about 2.5 m high with deep claw marks, origin on the ground.
