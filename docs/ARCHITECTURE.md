# Architecture and contracts

Read this completely before writing anything (specialists: also `docs/briefs/0_rules.md` and your own brief). The code in `scripts/core` is the exact truth for signatures; this file explains rules,
ownership, ids and budgets. `docs/DESIGN.md` is the game design, `docs/SPEC_RU.md` the client's text.

## 1. Who owns what

Only the owner edits a path. Need a change elsewhere? Ask the lead (SendMessage to `main`) or note it in your handoff file.

| Owner | Paths |
|---|---|
| Lead | `project.godot`, `export_presets.cfg`, `icon.png`, `scripts/core/**`, `scripts/npc/**`, `scripts/gameplay/**`, `scripts/fx/**`, `scenes/main/**`, `scenes/npc/**`, `scenes/fx/{world_fx,env_*}`, `assets/{shaders,textures,models}/fx/**`, `tools/fx/**`, `tests/{fx,flow,people}/**`, `assets/**/humans/**`, `tests/*.gd`, `tests/sandbox/**`, `tools/common/**`, `tools/humans/**`, `docs/**` except your handoff |
| 1 World | `scripts/world/**`, `scenes/world/**`, `scenes/environments/**`, `assets/{models,textures,materials,shaders}/environment/**`, `data/world/**`, `tools/world/**`, `tests/world/**` |
| 2 Dinosaurs | `scripts/dinosaurs/**`, `scripts/ai/**`, `scenes/dinosaurs/**`, `assets/{models,textures,materials,shaders,animations}/dinosaurs/**`, `data/dinosaurs/**`, `tools/dinosaurs/**`, `scenes/fx/dino_*`, `tests/dinosaurs/**` |
| 3 Hunter | `scripts/player/**`, `scripts/weapons/**`, `scripts/economy/**`, `scripts/progression/**`, `scenes/hunter/**`, `scenes/weapons/**`, `assets/{models,textures,materials,shaders,animations}/weapons/**`, `data/{weapons,missions,achievements,economy}/**`, `data/territories/**`, `tools/weapons/**`, `scenes/fx/hit_*`, `scenes/fx/muzzle_*`, `tests/hunter/**` |
| 4 UI and audio | `scripts/ui/**`, `scripts/audio/**`, `scripts/save/**`, `scripts/settings/**`, `scenes/menus/**`, `scenes/ui/**`, `assets/{icons,fonts,ui,audio}/**`, `assets/shaders/ui/**`, `data/{ui,audio}/**`, `tools/{audio,ui}/**`, `tests/ui/**` |

Each owner also writes `docs/handoff/<1_world|2_dinosaurs|3_hunter|4_ui_audio>.md`: public API, scenes and how to use them, how it was
tested, what is missing. Honest: unfinished things are listed as unfinished.

The autoload scripts that exist today in your area (`climate.gd`, `profile.gd`, `missions.gd`, `achievements.gd`, `player_input.gd`,
`save_manager.gd`, `settings.gd`, `audio_manager.gd`) are working base versions. Extend or rewrite the inside, **keep every public name,
signature and signal** that is there; add new ones freely.

## 2. Workflow

* You work in your own git worktree and branch. Always use absolute paths inside your worktree. Commit early and often with clear English
  messages, only your own paths (`git add <paths>`, never `git add -A`), including the `.uid` and `.import` files Godot creates next to your
  files. Never push, never touch other branches or worktrees, never rewrite history. End each commit message with the attribution lines that
  your session gives you.
* When the lead tells you that the integration branch moved, run `git merge --no-edit claude/determined-johnson-no8g07`.
* The machine has 4 cores, 15 GB RAM, no GPU, and five workers. Start every heavy command through `tools/common/heavy.sh` (Blender bakes,
  long numpy jobs; `shot.sh` and `import.sh` already do it). Keep single jobs under ~3 minutes, run longer ones in the background, limit
  Blender to `-t 3` / `scene.render.threads = 3`. Never kill processes that you did not start.
* Downloads: everything must be legal to ship. Self-made is best. CC0 is fine, record it in your handoff. No CC-BY-SA, no non-commercial,
  nothing ripped. Git LFS and most asset sites are not reachable.

### Tools

* Godot 4.8 stable: `godot` (on PATH). Class reference with full descriptions: `/home/user/godotengine/godot/doc/classes/*.xml` and
  `/home/user/godotengine/godot/modules/gdscript/doc_classes`. Renderer and 3D sources: `/home/user/godotengine/godot/servers/rendering`,
  `scene/3d`. 4.8 is newer than your memory: look things up before you rely on them.
* Blender 5.3 as a Python module: `python3 script.py` with `import bpy` (enable Cycles with
  `bpy.ops.preferences.addon_enable(module='cycles')`, then `scene.render.engine = 'CYCLES'`). Also numpy, scipy, scikit-image, numba,
  trimesh, xatlas, fast-simplification, opensimplex, soundfile, Pillow, ffmpeg.
* `tools/common/tex_import.py [--hq] <folder or files>` once for every new texture that is used in 3D, before importing: it switches on VRAM compression and
  mipmaps and marks `*_normal` maps (a headless import otherwise keeps them uncompressed: slow and huge on a phone). `--hq` only for heroes.
* `tools/common/import.sh` after adding assets, `tools/common/check.sh [filter]` must be clean before each commit,
  `tools/common/shot.sh shots.json [WxH]` renders any scene to PNG (read its header; then open the PNG with the Read tool and **look at
  it critically**). Numbers printed with each shot: draw calls, primitives, texture and buffer memory.
* `tests/sandbox/flat_world.tscn` is a flat lit field that satisfies the world API.
* `tests/run_all.sh [name filter]` runs every suite (two at a time, about a minute): `check`, `flow_hunt` and `flow_dino` (the whole loop of
  both modes played through real button presses, with a restart), `hunter`, `ui`, `camp`, `dino_mode`. Logs stay in a temp folder.
* `tools/common/import.sh` first copies finished results from the other checkouts (`share_imports.py`), so an import after a merge takes seconds.

### Definition of done for anything visual

You have rendered it, opened the picture and judged it against "would this pass in a commercial mobile game on a 2025 flagship?". If not,
iterate. Primitive shapes, flat colours, default materials or default Godot UI are never a final result.

## 3. Conventions

* 1 unit = 1 m. North = -Z, east = +X. Characters and weapons face **-Z** in their scene (in Blender: front = +Y, export "+Y up").
* GDScript: static types everywhere, tabs, `class_name` for reusable classes, files `snake_case.gd`, one responsibility per file, aim for
  less than ~400 lines. Comments say why, not what. No `print` in shipped code. Zero errors and warnings in the log.
* No node paths into other people's scenes. Talk through autoloads, `Events`, groups and the contracts below.
* User-visible text is English source text passed through `tr()` (Labels and Buttons translate themselves). No emoji.
* Load big assets by path when needed, never `preload` a species or weapon from a global script.
* Everything spawned at runtime is pooled or freed. Nothing grows without bound.

Physics layers: 1 world_static, 2 player, 3 dinosaurs, 4 hitbox, 5 npc, 6 interactable, 7 water, 8 projectile, 9 soft_vegetation,
10 camera_blocker, 11 trigger, 12 ragdoll_debris.
Groups: `player`, `dinosaurs`, `npcs`, `interactable`, `grass_benders`.

## 4. Autoloads

| Name | Owner | Purpose |
|---|---|---|
| Events | lead | signal bus, read `scripts/core/events.gd` for the whole list |
| Db | lead | `weapons`, `dinosaurs`, `territories`, `missions`, `achievements`; `Db.weapon(id)` etc. |
| Save | 4 | `register(section, provider)`, `request_save()`, `save_now()`, `reset_progress()` |
| Settings | 4 | `get_value(key)`, `set_value`, `apply_preset(level)`, `graphics(derived_key)`, signals `setting_changed`, `graphics_changed` |
| Climate | 1 | time of day, period, weather channels, wetness, wind, `sun_direction()`, `night_factor()`, signals |
| WorldInfo | lead | facade over the loaded world: `height`, `normal`, `territory`, `surface`, `water_depth`, `cover`, `obstacles_near`, `is_walkable`, `pois`, `random_point`... |
| Profile | 3 | coins, level, weapons, dinosaurs, stats, unlock; the only place where coins change |
| Missions, Achievements | 3 | offers, progress, payment |
| Audio | 4 | `play_ui`, `play_2d`, `play_3d`, `attach_3d`, `play_music` by id; unknown ids are silent, so call them from day one |
| PlayerInput | 3 | `move_vector()`, `consume_look(delta)`, `wants_sprint()`; buttons are InputMap actions |
| Fx | lead | `Fx.spawn(id, position, normal, scale)` plays `res://scenes/fx/<id>.tscn` from a pool |
| Game | lead | `mode`, `player`, `population`, `npcs`, `markers`, `session`, `set_marker()`, `dev_tools_enabled()` |
| Router | lead | `to_menu()`, `start_game(mode)`, curtain and loading screen |

Graphics settings: every quality number is in `Settings.TABLE`; renderers read `Settings.graphics(&"...")` and refresh on
`Settings.graphics_changed`. Toggles: `graphics/bloom`, `motion_blur`, `depth_of_field`, `sun_shafts`; `graphics/ambient_occlusion` is 0 off,
1 fast, 2 full. Engine-level switches (render scale, MSAA, mip bias, shadow atlas and filter, mesh LOD) are applied by Settings itself. A
setting that changes nothing visible is a bug.

## 5. Scene contracts

`scenes/main/game.tscn` (lead) assembles a session from these paths; each must work alone in the sandbox:

| Path | Owner | Contract |
|---|---|---|
| `scenes/world/world.tscn` | 1 | root extends `WorldBase`; `build(focus)` ends with `world_ready`; implements all queries; `set_focus_node()` |
| `scenes/environments/menu_diorama.tscn` | 1 | self-contained night/dawn forest clearing for the menu with own light, sky, fog, wind; `Marker3D` children `DinoSpot`, `DinoPathA`, `DinoPathB`, `HunterSpot`, `CamA`, `CamB`, `CamC`; no scripts that need a running game |
| `scenes/dinosaurs/<id>.tscn` | 2 | root `Dinosaur` (`scripts/dinosaurs/dinosaur.gd`), see below |
| `scenes/dinosaurs/player_dinosaur.tscn` | 2 | `setup(species_id)` before entering the tree; own camera; joins group `player` |
| `scenes/dinosaurs/dinosaur_population.tscn` | 2 | spawns and recycles animals around `Game.player`; API below |
| `scenes/hunter/hunter.tscn` | 3 | first-person hunter with own camera; joins group `player` |
| `scenes/hunter/touch_controls.tscn` | 3 | `CanvasLayer`, layouts for both modes, hidden when `PlayerInput.touch_active()` is false |
| `scenes/hunter/track_system.tscn` | 3 | draws and ages footprints from `Events.footprint_made`, tracks can be inspected |
| `scenes/weapons/<id>.tscn` | 3 | root `WeaponModel`, visuals only, see below |
| `scenes/ui/hud.tscn`, `scenes/ui/pause_menu.tscn` | 4 | `CanvasLayer`; adapt to `Game.mode` |
| `scenes/menus/main_menu.tscn`, `loading_screen.tscn` | 4 | loading screen implements `set_progress(ratio, label)`, `set_mode(mode)` |
| `scenes/npc/npc_population.tscn`, `scenes/npc/hunter_preview.tscn`, `scenes/npc/dino_activities.tscn` | lead | people; third-person hunter for menus; world activities of the dinosaur mode |

**Actors** (player, dinosaurs, NPCs) implement: `apply_damage(info: DamageInfo) -> void`, `is_alive() -> bool`,
`get_faction() -> StringName` (`&"human"`, `&"herbivore"`, `&"carnivore"`), `get_visibility_factor() -> float` (0 hidden .. 1.5 very visible),
`get_body_radius() -> float`. The hit volumes are `Hitbox` areas on bones; rays and melee sweeps call `hitbox.receive(info)`.

**Dinosaur** also has: `data: DinosaurData`, `health`, `variant: StringName` (`&""`, `&"alpha"`, `&"albino"`), `state_name() -> StringName`,
`set_preview(on: bool)` (no AI, physics or sound; plays idle, used by menus), `play_action(name: StringName)` (`idle`, `walk`, `run`, `eat`,
`drink`, `rest`, `alert`, `roar`, `attack`, `hurt`, `death`, `sleep`), `get_aabb_size() -> Vector3`. When put down it emits
`Events.dinosaur_downed(self, info)` and enables its child `Interactable` named `Trophy`; the hunter claims it, economy pays and emits
`trophy_claimed`.

**DinosaurPopulation**: `spawn_group(species: StringName, position: Vector3, count: int, options := {}) -> Array[Dinosaur]`,
`nearest(species: StringName, from: Vector3) -> Dictionary` (`{position, distance, dinosaur_or_null}`, includes herds that are only simulated),
`active() -> Array[Dinosaur]`, `count(species) -> int`.

**WeaponModel**: `play(action: StringName, speed := 1.0)` for `raise`, `lower`, `fire`, `reload`, `reload_start`, `reload_round`, `reload_end`,
`action` (bolt, pump, lever), `idle`, `inspect`; `Marker3D` children `Muzzle`, `Eject`, `GripR`, `GripL`, `Sight` (eye position when aiming).

**Humans** (lead): `res://assets/models/humans/fp_arms.glb`, first-person arms, bones `upperarm.L/R`, `forearm.L/R`, `hand.L/R`,
`thumb_01..03.L/R`, `index_01..03`, `middle_01..03`, `ring_01..03`, `pinky_01..03`, finger poses as animations `pose_relaxed`, `pose_grip`,
`pose_trigger`, `pose_forend`, `pose_pinch`, `pose_flat` (both hands in each; blend with `pose_flat` to open a grip for thicker handles).
Use the ready scene `res://assets/models/humans/fp_arms.tscn` (root = eye position, looks along -Z, 11.8 k triangles, materials
`res://assets/materials/humans/fp_hand.tres` and `fp_sleeve.tres`, shadows off). Bone axes: +Y runs along the bone, +Z is the back of the hand or
finger, so bending a finger is a negative rotation about its own X on both sides. The skeleton contains the modifier `ForearmTwist`, which passes half of the
wrist roll to `forearm_twist.*`: keep it the last child after your IK modifiers. Tested recipe: `TwoBoneIK3D` (upperarm, forearm, hand, target and
pole markers) followed by `CopyTransformModifier3D` that copies the rotation of the target marker to the hand (`REFERENCE_TYPE_NODE`, not relative).

**People** (lead): `res://assets/models/humans/{hunter,researcher,researcher_f,worker,trader,ranger}.tscn`, 16-23 k triangles, 56 bones, node path
`Rig/Skeleton3D`, `AnimationPlayer` child with 39 clips of `assets/animations/humans/people.res` (walk, run, sneak, idle, talk_a/b/c, sit_*, hammer, saw,
dig, chop, carry_*, rifle_*, fall, down, get_up ...). The bone `weapon` carries any weapon scene: `HandGun.give(person, scene)` puts its `GripR` marker
there; tools: `HandProp.attach(skeleton).show_for(&"saw")`. `scenes/npc/hunter_preview.tscn` (`HunterPreview`) is the hunter for menus: `set_weapon(id)`.
Living people are `Human` nodes (group `npcs`) driven by a `HumanBrain`: `CampBrain` or `PatrolBrain`. `NpcPopulation` creates them near the player.

**Camps**: POI kind `camp`. `data` (every place is `{position, yaw, ...}`, yaw 0 looks along -Z, positions on the ground):
`work_points` with `kind` hammer, saw, dig, chop, table, kneel, crate_from, crate_to, look, idle (two `idle` places 1.1 m apart facing each other share a
`pair` number and become a conversation); `sit_points` = middle of the seat, `height` of its top 0.40-0.50; `trader_point`, `board_point`;
`shelter_points` = tent entrances where people hide and sleep; `patrol_points` = closed walk around the camp. POI kind `patrol_route` with
`data.points` = long walk of a patrol between camps. `obstacles_near` has to contain tents, tables, crates and fences. Example: `tests/people/camp_world.gd`.

**Places that answer**: an `Interactable` with `payload.action` needs no script, `InteractionRouter` answers: `trade`, `board`, `sleep`, `supplies`
(ammunition), `nest` (+ `species`), `lore` (+ `text`), always with `poi`. In the dinosaur mode `DinoActivities` adds `DinoPlace` nodes for food, water, rest
and scent posts from the POIs `feed`, `drink`, `nest`, `lair`; they call `perform(kind, position, seconds, amount) -> bool` of the player's dinosaur, which
emits `dino_activity_done` when it has finished. `HuntPressure` sends hunting parties, `NestGuard` raids on the nest.

**Air and lens** (lead): `res://scenes/fx/world_fx.tscn` (`WorldFx`, `WorldFx.current`) works in every scene with a camera and a shadowed
`DirectionalLight3D`. It adds what the Mobile renderer lacks (`PostStack`: ambient occlusion, contact shadows, light shafts below the crowns,
motion blur, vignette), depth of field through `set_focus(distance, amount)`, rain with splashes, dust, falling leaves, insects, pterosaurs.
It reads Climate, Settings and the global `canopy_map`; scenes without the big world set `fixed_canopy`. Under presets: LOW has no screen
pass at all (fastest renderer path), rain and a few flyers stay.

**Statuses**: actors may implement `apply_status(id, seconds, strength, source)` for `stun`, `slow`, `panic`, `blind`, `pin`.

**Stimuli**: whoever makes noise emits `Events.noise_emitted(position, radius, source, kind)`. Dinosaurs emit `footprint_made`. Strong shocks
emit `camera_shake`.

## 6. Ids

* Weapons and dinosaurs: file names in `data/`. Territories: `docs/DESIGN.md`. Surfaces: grass, leaves, dirt, mud, sand, gravel, rock, water, wood.
* Sounds. UI `ui.hover click back open close tab slider error buy equip coin toast level_up mission_accept mission_complete achievement
  unlock_mode`. Weapons `weapon.<id>.shot|reload|insert|action|raise|empty`, `weapon.impact.<dirt|rock|wood|water|hide|leaves>`,
  `weapon.dart_hit`. Player `player.step.<surface>`, `player.land jump crouch hurt breath_run breath_hold heartbeat swim binoculars trophy
  flashlight`. Dinosaurs `dino.<id>.idle|alert|roar|attack|hurt|death|step`, `dino.common.bite stomp eat drink splash leap tail_hit venom
  charge_hit`. People `npc.step alert shout hurt greet`, `npc.shot`. Ambience `amb.forest_day forest_night river swamp wind grassland waterfall
  camp cave lake`, one-shots `amb.bird`, `amb.insect`, `amb.frog`, `amb.owl`, `amb.branch`. Weather `weather.rain_light rain_heavy thunder
  thunder_far gust`. Music `music.menu explore_day explore_night danger dinosaur unlock`.
* Effects (`scenes/fx/<id>.tscn`): owner 3 `muzzle_rifle muzzle_shotgun muzzle_dart muzzle_energy hit_dirt hit_rock hit_wood hit_leaves hit_water
  hit_hide hit_dart`; lead `env_splash_small env_splash_big env_leaves env_dust env_mud`; owner 2 `dino_step_dust dino_step_mud
  dino_roar dino_venom dino_shockwave dino_impact dino_dig`.
* Icons (`assets/icons/<name>.png`, white on transparent, 128 px, owner 4): fire aim reload swap sprint crouch stand jump interact binoculars
  flashlight map journal pause settings back close check lock coin xp level health stamina ammo rifle shotgun tranquilizer experimental track
  nest camp cave ruin water food rest trophy star skull_bone paw claw bite roar ability sense alert herd danger wind sun cloud rain fog storm
  moon morning compass_arrow objective trader mission daily contract expedition achievement collection market store dinosaur hunter exit play
  language sound music graphics controls info plus minus arrow_left arrow_right. Ability icons `ability_<ability_id>`. Weapons
  `assets/icons/weapons/<id>.png` and dinosaurs `assets/icons/dinosaurs/<id>.png` are renders of the real models (512x256 and 512x512).

## 7. Screen layout (reference 1920x1080, stretch expand, respect `DisplayServer.get_display_safe_area()`)

HUD (owner 4), anchored: top-left 24,24 to 560,260 coins, level, tracked mission; top-centre 620..1300 x 12..96 compass, toasts below to y 270;
top-right 1620,24 to 1896,300 minimap; 1500..1600 x 24..224 pause and map buttons; weapon and ammo panel 1620..1896 x 312..410; bottom-centre
660..1260 x 960..1060 health and stamina (needs and abilities in dinosaur mode); interaction prompt centred at y 700..780.
Touch controls (owner 3): joystick zone 0..700 x 420..1080; action buttons inside 1330..1900 x 430..1060; free right half turns the camera.
Nobody draws into the other's rectangles; on narrow screens scale, never overlap. Left-handed mode mirrors the touch zones.

## 8. Budgets

| What | Budget |
|---|---|
| Frame, LOW / MEDIUM / HIGH / ULTRA | 250 / 400 / 600 / 900 draw calls; 0.25 / 0.5 / 1.0 / 2.0 M triangles including shadows |
| Dinosaur | 9-22 k triangles LOD0, one or two materials, up to 64 bones, 4 influences; albedo 2048, normal 2048 (small species 1024), ORM 1024 |
| Weapon | 6-14 k triangles, one material set 2048 (or two 1024) |
| Tree | 2-6 k LOD0, ~1 k LOD1, impostor far; bushes under 800; texture atlases shared |
| Script time on a phone | AI 1.5 ms, world streaming 1 ms, everything else 1.5 ms per frame; spread work over frames, use WorkerThreadPool |
| Repository size | World 110 MB, Dinosaurs 110 MB, Weapons and hunter 60 MB, UI and audio 45 MB. Single file under 25 MB. Colour maps as WebP or JPEG quality 90+, normal maps WebP lossless or PNG, audio Ogg Vorbis |

Renderer: **Mobile** (Vulkan) on every platform. Not available there: SSAO, SSR, SSIL, SDFGI, volumetric fog, contact shadows, depth prepass,
`visibility_range` fading, `GeometryInstance3D.transparency`. Available: glow (HDR range is 0..2, keep `glow_hdr_threshold` below 1), DOF through
`CameraAttributesPractical`, MSAA, FXAA/SMAA, decals (8 per mesh), reflection probes, `hint_depth_texture` and `hint_screen_texture` (each costs a
resolve, use once per frame and only from MEDIUM/HIGH up). Missing effects are built by hand: full-screen quads that read depth for ambient
occlusion, contact shadows and sun shafts, ray-marched reflections in the water shader, height fog in `fog()`/materials, dithered LOD fades with
`discard`. When `RenderingServer.get_current_rendering_method()` is `forward_plus`, enable the native versions instead.

## 9. Milestones

* **M1, vertical slice**: the thinnest complete version of your area, good enough to play and already good-looking. Commit, then tell the lead in
  a short message. The lead integrates while you go on.
* **M2, full content**: everything in your brief.
* **M3, polish**: fixes from integration, performance, balance, details.

Do not wait for others: when something you need does not exist yet, use the contract and the sandbox. Report at each milestone: what works, how
you verified it, what is missing.
