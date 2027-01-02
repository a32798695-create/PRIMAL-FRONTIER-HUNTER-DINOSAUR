# Handoff 3 - Hunter, Weapons & Economy

## Status

| Area | State |
|---|---|
| Hunter controller, camera, vitals, exposure, interaction, flashlight, status effects | done, tested |
| Touch controls for both modes, several fingers, latching aim, sprint lock, gyro | done, tested; gyro needs a project setting, see *For the lead* |
| Weapon runtime: view model, arm solver, ballistics, tracers, darts, shells, effects, haptics | done, tested |
| Weapons finished (model, textures, hands, sounds hooks) | 3 of 15: basic_hunting_rifle, compact_shotgun, tranquilizer_rifle |
| Tracks: prints, ageing, reading, old trails to real herds, droppings, resting places, saplings | done, tested |
| Binoculars: 4x / 8x / 12x, naming animals, map markers | done, tested |
| Trophy payout, freshness, exploration bonuses, purchases, growth stages, dinosaur income | done, tested |
| Missions (134), achievements (71), daily tasks, expeditions | data and logic done, tested; rewards not yet tuned by simulation |
| Income simulation and tuning | not started |
| Other twelve weapons | not started; order = price |

Known faults: no first-person model for the binoculars (the weapon sinks, the HUD draws the optics). Inspect, raise and lower clips of the three weapons
have been built but not judged in pictures yet.

## For the lead

* Android export: VIBRATE permission, otherwise `Haptics` is silent. Gyro aiming needs `input_devices/sensors/enable_gyroscope = true` (off by default in 4.8).
* `Hunter.get_visibility_factor()` contains stance, movement, cover and lamp, not daylight or weather: animals have to add those.
* `heavy_shotgun` will reload with a drum (`reload_per_round = false`, about 3.2 s) once its model exists.

## How things work together

* `scripts/player/hunter.gd` runs everything in a fixed order. Physics tick: input -> motor -> vitals, exposure -> projectiles. Frame: camera -> lamp ->
  weapons -> binoculars -> interaction. Later parts may override what earlier ones want from the camera.
* `PlayerInput` is the only place where keys, mouse, pad and touch meet. Mouse buttons in the input map get the device number of real mice at start, because the
  engine also turns the first finger into a mouse and every touch would fire.
* `TouchControls` reads `TouchLayout` (agent ui) and sends input actions. Contexts: scope -> the jump button holds the breath; binoculars -> the aim button zooms.
* `Missions` (autoload) owns `MissionBoard` (offers), `MissionTracker` (what counts), `MissionPlaces` (where, markers, spawns targets), and as children `Trophies`,
  `Places`, `Chronicle`, `DinoIncome`. Nothing of it needs a node in a scene.
* `Trophies`: `Events.dinosaur_downed` -> marker and trophy; the child `Trophy` (Interactable) is claimed -> `HuntRewards.compute` -> coins, XP, statistics,
  `Events.trophy_claimed(species, summary)`. An animal is paid once, pooled animals start fresh when they leave the tree.
* `Freshness` lives in `Profile.freshness`; keys are species ids, `do.<activity>` and `prey.<species>` for the dinosaur mode. Only play time counts.
* Daily tasks: `MissionBoard.last_day` never goes back, so changing the clock brings nothing. `board.today` can be replaced in tests.
* `TrackSystem`: all prints are one MultiMesh. `add_print()`, `new_trail()`, `mark_trail()`, `nearest()`. `TrailMaker` lays old trails that lead to
  `Game.population.nearest()`; tracking missions come first.
* Status effects on the hunter: `apply_status(id, seconds, strength, source)` with slow, stun, pinned, panic, blind (limits in `HunterStatus.LIMIT`).

## Data

* `data/missions/*.tres` and `data/achievements/*.tres` are generated: edit `tools/weapons/economy/hunter_missions.py`, `dinosaur_missions.py`,
  `build_achievements.py`, then run `python3 tools/weapons/economy/build_missions.py [-v]` and `build_achievements.py`. Rewards follow from the species' value.
* `data/weapons/*.tres` and `data/territories/*.tres` are edited by hand.

## Weapons: conventions

* Gun space in Blender: metres, X right, Y to the muzzle, Z up, origin = trigger on the bore axis. In Godot: X right, Y up, -Z to the muzzle.
* `Sight` marker = eye position when aiming, its -Z runs along the sight line.
* `GripR` / `GripL` markers describe the hand, not the gun: origin in the middle of the palm grip, -Z = direction from wrist to knuckles,
  +Y = direction from the little finger to the index finger (thumb side). Palm normal is -X for the right hand and +X for the left hand.
* One atlas material per weapon: `assets/materials/weapons/<id>.tres` (ORMMaterial3D), textures `<id>_{albedo,normal,orm}.webp`. Lenses, glass and
  glowing parts have their own shared materials in the same folder.

## Rebuilding

* Weapon: `tools/common/heavy.sh python3 tools/weapons/build.py <id> [--draft] [--meta]` (`--meta` = only hands and animations), then `tools/common/import.sh`
  and `tools/weapons/scenes.sh <id>`. Quick shape picture without textures: `python3 tools/weapons/sketch.py <id> out left,q`.
* Small parts: `build.py props` (casing, shell, dart, cell), `build.py clues` (droppings, sapling). Footprints: `python3 tools/weapons/tracks/track_atlas.py [preview.png]`.
* Effects: `python3 tools/weapons/fx_textures.py`, then `godot --headless --path . res://tools/weapons/build_fx.tscn`.

## Checking

* `tests/hunter/run.sh [text]` runs the headless tests whose file or name contains the text. They fail on any script error.
* Playable test field with HUD and touch controls: `godot --path . res://tests/hunter/field.tscn -- touch=1 species=tyrannosaurus_rex distance=25 pose=aim`.
* Pictures: `tests/hunter/studio.tscn` (turntable), `hands.tscn` (weapon in the hands at any moment of an animation), `fx_gallery.tscn`, `field.tscn` (`start`,
  `pose`, `show_prints`) through `tools/common/shot.sh`.
