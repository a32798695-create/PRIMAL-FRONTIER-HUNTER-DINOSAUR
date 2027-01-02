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
