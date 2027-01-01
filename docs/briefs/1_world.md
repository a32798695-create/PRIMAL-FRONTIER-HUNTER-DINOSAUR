# Brief 1 - World & Environment Specialist

You build the place. When the player stops walking just to look, you have done your job. Graphics is the client's first priority and the
client explicitly rejects primitive models, square trees, flat textures, empty or repetitive locations.

Read first: `docs/SPEC_RU.md` (sections 2, 3, 4, 11, 16, 19), `docs/DESIGN.md` (1, 2, 7), `docs/ARCHITECTURE.md` (all), `scripts/core/world_base.gd`,
`scripts/core/world_info.gd`, `scripts/world/climate.gd`, `scripts/settings/settings.gd`.

## Deliverables

### A. Terrain (offline generation, `tools/world/`)
* 2048 x 2048 m height field, 1 m or 2 m grid, generated in Python (numpy + numba): hand-placed macro layout of the ten territories from DESIGN.md,
  domain-warped ridged noise for mountains, terraces for cliffs and canyons, river and stream beds carved along splines with strictly falling beds,
  lake and swamp basins, thermal and hydraulic erosion so that slopes show gullies and fans, levelled pads for camps and ruins, worn paths between
  camps. Store raw data as Godot resources (`.res` with Packed arrays made by a headless Godot tool script) so that exported builds read them without
  import tricks. Keep the generator deterministic and committed.
* Derived maps: territory ids, surface ids (for footsteps), material weights, flow/wetness, canopy density, vegetation densities, water height,
  steepness, a hillshaded hand-painted looking `map` texture (1024 or 2048) for minimap and map screen.
* Runtime: chunked LOD terrain. A good fit for mobile is a few shared grid meshes displaced in the vertex shader from a height texture with a quadtree
  or ring LOD and skirts; static chunk meshes are fine too. No cracks, no visible popping. Collision: `HeightMapShape3D` tiles streamed around the focus
  node and around physics actors. Height and normal queries must be O(1) and match the rendered and collided surface to within 2 cm near the camera.
* Terrain material: at least 10 self-made PBR ground sets in texture arrays (forest litter with needles and leaves, moss, short grass soil, dry grass,
  path dirt, wet mud, dark swamp soil, river gravel, rippled sand, grey cliff, red strata sandstone). Height-based blending, macro colour variation,
  anti-tiling, triplanar on cliffs (from HIGH), puddles and darkening from `wetness`, cheaper variants at LOW/MEDIUM (`terrain_detail`).

### B. Textures
Make them, do not fake them. The best method here is to model and render: in Blender scatter thousands of real leaf, needle, twig, pebble and grass
meshes on displaced ground, wrap instances across the borders so that the tile repeats, and render albedo, normal, height and AO orthographically from
above with Cycles. Bark, rock and mud come from layered noise displacement. Leaf and fern atlases are rendered from modelled plants with clean alpha
(dilate colour under transparent texels, keep coverage in mip maps). Check every set tiled 4x4 under raking light.

### C. Vegetation and nature props (`assets/models/environment/`)
* Trees with real branching, tapered and curved trunks, root flares, bark normal maps, layered leaf cards with good normals (bent outward), two or
  three variants each, wind weights in vertex colours: giant redwood 45-65 m, araucaria, mountain pine or spruce, broad crown broadleaf, umbrella savannah
  tree, bald cypress with buttress and hanging moss, river willow, tree fern, cycad, ginkgo, dead snag, saplings.
* Undergrowth: sword fern, bracken, horsetail, broadleaf shrub, berry bush, cattail and reeds, tall golden grass, short green grass, clover or moss patches,
  three kinds of mushrooms, small flowers, hanging vines.
* Deadwood and stone: fallen mossy trunks (one walkable as a bridge), stumps, exposed roots, branches, boulders and cliff pieces with baked detail, river
  pebbles, mossy and red sandstone variants.
* LOD: 2-3 mesh levels plus far impostors or billboard cards lit consistently. `visibility_range` fading does not exist in the Mobile renderer, so fade with
  dithered `discard` in the shader by distance. Foliage: alpha scissor with sharpened edges, `BACKLIGHT` translucency, wind (trunk sway, branch, leaf flutter)
  driven by the global `wind_*` uniforms, bending around `player_pos` and `grass_bender_0..3` (fill those four from the nearest nodes of group
  `grass_benders`, xyz position, w radius).
* Streaming: deterministic per cell scattering from the density maps on worker threads, MultiMesh per cell, species and LOD, density from
  `vegetation_amount`, grass radius from `grass_distance_m`, everything else scaled by `lod_scale` and `view_distance_m`. Trunks and boulders must be known to
  `obstacles_near()` even where nothing is rendered, and have static collision within about 120 m of the focus.

### D. Water
River and streams as meshes along the splines with flow direction, lakes, swamp, three-step waterfall with sheets, foam, mist and pool rings. Shader levels from
`water_level`: 0 cheap Fresnel and sky colour; 1 depth-tinted edges and foam; 2 refraction and better normals; 3 ray-marched screen space reflections. Rain rings,
caustics in the shallows, shoreline wetness. Water surfaces expose height through `water_height()`.

### E. Light, sky, weather, post
* `Climate` already simulates time and weather. The world turns it into: one shadowed sun/moon `DirectionalLight3D` (golden mornings and evenings, blue nights that stay
  readable), sky shader with sun disc, moon, stars, moving clouds tied to `clouds`, ambient and fog colours over the day, height fog pooling in valleys, forest
  interior darkening through the canopy map, light shafts under the canopy.
* Rain that looks wet: streaks, splashes, ripples, darker and shinier ground, drips; storm with lightning flashes (signal `Climate.lightning`) and delayed thunder through
  `Audio`; fog banks; wind gusts.
* Post stack for the Mobile renderer, each part obeying its setting: ambient occlusion plus contact shadow pass from depth (`graphics/ambient_occlusion` 0/1/2), sun shafts from
  depth (`sun_shafts`), bloom through Environment glow, colour grading over the day, DOF helper `WorldFx.set_focus(distance, amount)` for binoculars and menus
  (`depth_of_field`), camera motion blur as a screen shader (`motion_blur`), light vignette. Use native Environment features when running Forward+.
* Floating life: pollen and dust in sun beams, falling leaves, fireflies at night, butterflies, dragonflies over water, bird flocks, mist wisps. Also the `env_*` effects.

### F. Places
Main camp (canvas tents with guy ropes, crates, barrels, tables, maps, radio with antenna, lanterns, campfire with flicker and smoke, drying racks, watch tower, trader stall,
mission board, doctor's tent, fences, truck or wagon, string lights), four smaller camps each with its own look, overgrown ruins (terraces, arches, colonnade, statues, sunken court),
six caves you can enter, twelve nests with eggs, eight bone fields (ribcages, skulls, half-buried), lairs, docks and boardwalk in the swamp, rope or log bridges, viewpoints. Build
them from a prop kit in `scenes/environments/`. Every place is registered as a POI with id, kind, name, position, yaw, radius, territory and data
(`camp` data: `patrol_points`, `work_points`, `sit_points`, `trader_point`, `board_point`; `nest` data: `species`; `spawn_dinosaur` data: `species`). Main camp has the first `spawn_hunter`.
Put `Interactable` nodes on nests, mission boards, trader stalls, beds/campfires, feeding plants and lore stones with `payload = {"action": ..., "poi": ...}`; the lead wires them.

### G. Menu diorama
`scenes/environments/menu_diorama.tscn` (contract in ARCHITECTURE.md 5): the most beautiful 40 x 40 m of the whole game. Giant trunks left and right, ferns and mushrooms in the
foreground, a shallow pool with reflections, dawn light shafts through mist, a path for a walking dinosaur in the middle distance, room on the right third for a preview character.

### H. Graphics levels
LOW, MEDIUM, HIGH and ULTRA must differ visibly in side by side pictures and in the printed draw calls, primitives and memory. Respect the budgets in ARCHITECTURE.md 8.
Occluders for cliffs and big ruins where they pay off.

## Milestones
* **M1**: terrain with all territories, river, lakes, terrain material with the main ground sets, forest with at least 5 tree species and 6 undergrowth plants streamed by cells, sky, sun,
  day and night, basic weather, all `WorldBase` queries, all POI entries (simple dressing allowed), main camp with at least tents, crates, campfire and spawn. `world.tscn` loads and
  streams without errors while the focus moves 300 m.
* **M2**: everything above. **M3**: fixes, performance, variety, beauty.

## Verify
Keep a list of camera bookmarks for every territory (`tests/world/bookmarks.json`) at several times and weathers and re-shoot them as you improve. Look for: tiling, floating or sunken
objects, hard texture borders, black foliage, glowing foliage at night, popping, empty middle distance, uniform plant sizes, everything the same green.
