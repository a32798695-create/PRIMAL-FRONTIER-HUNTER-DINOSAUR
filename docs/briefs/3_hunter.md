# Brief 3 - Hunter, Weapons & Economy Specialist

You own how the game feels in the hands and why people come back tomorrow.

Read first: `docs/SPEC_RU.md` (7, 8, 9, 10, 14, 19), `docs/DESIGN.md` (1, 3, 4, 6, 7), `docs/ARCHITECTURE.md` (all), everything in `scripts/core`, `scripts/progression`, `scripts/player`, `data/weapons/*.tres`, `data/territories/*.tres`.

## Deliverables

### A. Hunter controller (`scenes/hunter/hunter.tscn`)
* First-person `CharacterBody3D`: acceleration and friction that feel grounded, sprint with stamina, crouch with smooth height, short jump and step-up, slopes, wading and slow swimming, fall damage, surface-dependent steps (`WorldInfo.surface`, sounds `player.step.<surface>`, noise
  events whose radius depends on pace, stance, surface and rain). Camera: head bob, landing dip, strafe lean, breathing, recoil spring, shake from `Events.camera_shake`, sprint FOV, all scaled by `game/camera_shake` and `game/head_bob`. Smooth at any frame rate (interpolate between physics ticks).
* Health, regeneration after a pause, damage direction, low-health breathing and heartbeat, death and waking up in camp as in DESIGN.md 3 (emit the events, never lose owned items).
* Exposure meter (`player_exposure_changed`) from cover, stance, movement, light.
* Interaction: nearest `Interactable` in view, prompt events, hold progress. Flashlight or lantern for the night.
* Binoculars: zoom steps, slight sway, DOF through the world helper if present, tagging animals in view (marker, species, tier, distance, state, trophy estimate), `dinosaur_spotted`.
* Tracking (`track_system.tscn`): footprints from `footprint_made` drawn with one MultiMesh or a small pool of ground-aligned quads, species-specific print shapes, ageing by time and rain, visible best in mud and sand; inspecting a track shows species, age, direction and draws the trail of that animal for a while. Also
  droppings, resting places, broken ferns as clues where useful.

### B. Touch controls (`scenes/hunter/touch_controls.tscn`)
Left virtual joystick (floating or fixed, sprint when pushed past the rim; Godot 4.8 has a `VirtualJoystick` node, use it or your own), camera drag on the free right side with separate multi-touch indices, buttons for both modes: fire (drag on it also aims), aim, reload, weapon swap, crouch, jump, interact (appears with a target),
binoculars, flashlight; for the dinosaur: attack, two abilities with cooldown rings, roar, sense, interact, jump. Size, opacity, left-handed mirror from Settings; safe areas; layout rectangles from ARCHITECTURE.md 7; pressed states, icons from `assets/icons`; haptics (`Input.vibrate_handheld`). Simultaneous move, look and fire must
work. Optional gyro aim. Aim assist: light friction and bullet magnetism for touch only. Mouse and keyboard work at the same time in the editor.

### C. Fifteen weapons (`tools/weapons/` -> `assets/models/weapons/<id>.glb`, `scenes/weapons/<id>.tscn`)
* Fifteen separate hard-surface models built in Blender by script with real gun anatomy: receivers with proper profiles, octagonal or fluted barrels, crowned muzzles, bolts with handles that cycle, levers, pump fore-ends, break-action hinge, magazines, trigger guards, iron sights, scopes with rings and lenses, sling swivels, checkering, screws,
  recoil pads, engraving and gold inlay on the legendary rifle, glowing coils on the experimental one, CO2 cylinder and darts on the tranquilisers. Bevelled edges, weighted normals, UVs, separate moving parts with correct pivots.
* Textures: baked AO and curvature, walnut with real grain and oil sheen, blued and parkerised steel, worn edges, brass, polymer, canvas wraps, painted camo, lens coating. Each weapon has its own set and is recognisable by silhouette.
* View model: rendered with its own FOV and without clipping into walls (`BaseMaterial3D.use_fov_override`, `use_z_clip_scale` in 4.8, or the same in shader code), sway, inertia, aim alignment through the `Sight` marker, movement and breathing offsets.
* Animations for each weapon, hands included: raise, lower, fire, its own action cycle, its own reload (stripper clip, lever loading, shell by shell, break and two rounds, magazine swap, dart, energy cell), dry fire, idle fidget, inspect. Hands come from the lead as `fp_arms.glb`; drive them with IK to `GripR` and `GripL` and with finger poses. Nothing may pop.
* Shooting: real projectiles in short ray segments (travel time and drop matter for long shots), falloff, penetration, pellets, spread and bloom by stance and movement, recoil patterns, breath hold in scopes, tracer or vapour trail for the special ones, shells, muzzle effects `muzzle_*`, surface impacts `hit_*`, suppression of animals near the impact, noise events. Each weapon must feel
  different: kick, rhythm, sound, weight. Scope overlay with a proper reticle and lens edge.
* Loadout of three carried weapons, ammunition refill in camps for a small price or for free between sessions, decide and document.

### D. Economy and progression
* Trophy payout exactly as DESIGN.md 3 (`scripts/economy/hunt_rewards.gd`): deterministic, unit-tested, with a breakdown dictionary for the HUD trophy card. Freshness per species saved with the profile. Dinosaur mode rewards by the same principles.
* `Profile`, `Missions`, `Achievements` complete, saved, event-driven, robust against repeated events. Starting inventory: Basic Hunting Rifle, 0 coins.
* Missions in `data/missions/`: a story chain of at least 12 hunter missions that teaches and leads through the territories, at least 30 contracts, 15 daily templates, 8 expeditions with several stages; for the dinosaur mode a chain of at least 10 and 25 other missions whose verbs are different (eat, drink, mark, prey, repel_hunters, defend_nest, reach, roar, duel). Scaling
  by level, no impossible or duplicate offers, locations chosen with `WorldInfo.random_point`/`pois`, targets ensured through `Game.population.spawn_group`. Daily tasks change with the calendar day and cannot be farmed by changing the clock back.
* At least 40 achievements and long-term goals. Exploration bonuses for territories and points of interest. XP curve and price curve checked by a small simulation (`tools/weapons` or `tests/hunter`) that prints hours to each milestone for a weak, average and strong player; tune the data until the targets in DESIGN.md 6 hold. Write the numbers into your handoff.
* Nothing in the game may create unlimited easy coins.

## Milestones
* **M1**: hunter controller, touch controls for both modes, three finished weapons of different types (Basic Hunting Rifle, Compact Shotgun, Tranquilizer Rifle) with animations, shooting and hits on `Hitbox` targets, tracks, binoculars, interaction, trophy claim and payout, working purchases, about 10 hunter missions. Playable on the flat sandbox against a simple test target that you put into `tests/hunter/`.
* **M2**: all fifteen weapons, full economy, missions and achievements. **M3**: feel, balance, polish.

## Verify
Render every weapon as a turntable and from the eye position (hip, aim, mid-reload) and judge it. Headless tests for payout, purchases, unlock, missions, freshness, save round trip (`tests/hunter/`, run with `godot --headless`). Simulate touches with `InputEventScreenTouch/Drag` and prove that two or three fingers work together.
