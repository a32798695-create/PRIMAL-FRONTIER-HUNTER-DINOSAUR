# Dinosaurs: handoff

## Status
* Pipeline (Python, no Blender): sculpt -> mesh -> UV -> bake (albedo, normal, ORM with alpha/albino masks) -> rig -> clips -> GLB + rig data + scene. Done.
* Runtime: body, hit zones, health, sedation, 24 abilities, wild brain (13 states), senses, steering, herds, population.
* Player dinosaur: movement, camera, attack with target assist, abilities, roar, jump, needs, activities at places, scent vision, growth, sleep from darts,
  death and waking up. Tested headless with velociraptor and tyrannosaurus_rex.
* Species with a finished model: see `assets/models/dinosaurs/*.glb`. Next ones follow the same pipeline.

## Public API
* `scenes/dinosaurs/<id>.tscn`, root `Dinosaur` (CharacterBody3D): `data`, `rig` (`DinoRig`: sizes, clip facts, zones), `health`, `max_health`,
  `variant`, `size_roll`, `body_scale`, `state_name()`, `set_preview(on)`, `play_action(name)` (also any clip: `idle_look`, `ability_1`, `attack_2`, `turn_left`...),
  `get_aabb_size()`, `apply_damage(info)`, `is_alive()` (sleeping counts as alive), `is_active()`, `get_faction()`, `get_visibility_factor()`,
  `get_body_radius()`, `sedation_ratio()`, `mouth_position()`, `head_position()`, `reset(variant, size_roll)`, `afflict(id, seconds, strength, source)`.
  Signals `damaged`, `downed`, `woke_up`, `action_landed`, `action_ended`. Child `Trophy` (`Interactable`) is enabled when the animal is down.
* `scenes/dinosaurs/dinosaur_population.tscn`: `spawn_group(species, position, count, options)`; options `fixed`, `radius`, `variant`, `size`, `yaw`, `ally_of`,
  `seconds`, `hostile_to`, `brave` (never runs away), `from` (they start there and trot to `position`); `nearest()`, `active()`, `count()`.
* `scenes/dinosaurs/player_dinosaur.tscn`, root `PlayerDinosaur` (extends `Dinosaur`, group `player`): `setup(species_id)` before `add_child`,
  `perform(kind, position, seconds, amount) -> bool`, `restore()`, `teleport(position, yaw)`, `respawn()`, `occupied()`, `controls_enabled`,
  `needs` (`DinoNeeds`: `hunger`, `thirst`, `energy` 0..1), `interaction.focus`, `scent.active`, `camera` (`DinoCamera`: `add_trauma()`, `snap()`).
  Needs: high values heal and give damage and speed, empty ones only make sluggish. Darts put it to sleep for 6.5 s, they never catch it.
* What wild animals think of the player's dinosaur: `AiBrain._attitude()` -> `ignore`, `watch`, `flee`, `defend`, `hunt`, from weight, diet, temperament,
  company and health. The own kind ignores it until it is attacked (a wild alpha defends its place).
* A beaten animal (below 30 % health, big ones 12 %) runs away at full speed: whoever wants to finish it has to sprint.
* Effects `scenes/fx/dino_{step_dust,step_mud,splash,shockwave,impact,roar,venom,dig}.tscn`, used through `Fx.spawn()`; the scale is the size of the animal's blow.
* Actors may implement `apply_status(id, seconds, strength, source)` (`stun`, `slow`, `panic`, `blind`, `weak`, `pinned`); people without it only take damage.

## Rebuild assets
    python3 tools/dinosaurs/sketch.py <species> --head --body      clay pictures of the sculpt
    python3 tools/dinosaurs/build.py <species> [--stages geo,tex,anim,glb] [--size 2048]
    python3 tools/dinosaurs/pose.py <species> walk run eat@three death@three:6      clips as pictures without the engine
    python3 tools/common/tex_import.py --hq assets/textures/dinosaurs && tools/common/import.sh
    python3 tools/dinosaurs/effects.py [scenes]      texture sheet of the effects, materials and scenes dino_*
One species = one file in `tools/dinosaurs/species/`. Always import after a build: the rig file names clips that an older imported model lacks.

## Tests
    tools/common/check.sh dinosaurs
    godot --headless --fixed-fps 30 --path . res://tests/dinosaurs/test_player.tscn [-- --species=velociraptor]     the player's animal, everything it can do
    godot --headless --fixed-fps 30 --path . res://tests/dinosaurs/test_fight.tscn [-- --species=... --trace]       every wild animal has to hit one who stands,
                                                                                                        walks away or circles; one pack call per fight
    godot --headless --fixed-fps 30 --path . res://tests/dinosaurs/test_balance.tscn [-- --species=...]             how long the real hunter survives when he
                                                    stands still; tuned by `people_damage` in data/dinosaurs/<id>.tres (share of a blow the hunter takes)
    tools/dinosaurs/film.sh <job.json> 480x270      small scenario, contact sheet and a log of states (format in tests/dinosaurs/film.gd); `"dinosaur": {...}`
                                                    plays the player's animal, `"game": true` in the real world with HUD and people
    tools/dinosaurs/shoot.sh <species> turn head far variants

## Contract with the places of the dinosaur mode (from the lead, `scenes/npc/dino_activities.tscn`)
* `player_dinosaur` finds the best `Interactable` (group `interactable`, `can_interact(self)`), emits `interaction_focus_changed` and `interaction_progress`
  like the hunter and calls `try_interact(self)` on the `interact` action.
* The place answers with `perform(kind, position, seconds, amount) -> bool`, kind `eat`, `drink`, `rest`, `mark`: turn to the position, play the clips, fill the
  need by `amount` evenly over the time, then `Events.dino_activity_done(kind, position)`. Moving, attacking or damage ends it early without the event; false
  when it cannot start.
* `restore()` and `teleport(position, yaw)`; death: `player_died`, 4 s, wake at the nearest own nest or `spawn_dinosaur`, `player_respawned`.
* Humans implement `apply_status` for stun, slow, panic, blind, pin.
