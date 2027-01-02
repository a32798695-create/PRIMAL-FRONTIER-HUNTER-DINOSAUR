# Dinosaurs: handoff

## Status
* Pipeline (Python, no Blender): sculpt -> mesh -> UV -> bake (albedo, normal, ORM with alpha/albino masks) -> rig -> clips -> GLB + rig data + scene. Done.
* Runtime: body, hit zones, health, sedation, 24 abilities, wild brain (13 states), senses, steering, herds, population. Running on the flat world.
* Species with a finished model: see `assets/models/dinosaurs/*.glb`. Next ones follow the same pipeline.

## Public API
* `scenes/dinosaurs/<id>.tscn`, root `Dinosaur` (CharacterBody3D): `data`, `rig` (`DinoRig`: sizes, clip facts, zones), `health`, `max_health`,
  `variant`, `size_roll`, `body_scale`, `state_name()`, `set_preview(on)`, `play_action(name)` (also any clip: `idle_look`, `ability_1`, `attack_2`, `turn_left`...),
  `get_aabb_size()`, `apply_damage(info)`, `is_alive()` (sleeping counts as alive), `is_active()`, `get_faction()`, `get_visibility_factor()`,
  `get_body_radius()`, `sedation_ratio()`, `mouth_position()`, `head_position()`, `reset(variant, size_roll)`, `afflict(id, seconds, strength, source)`.
  Signals `damaged`, `downed`, `woke_up`, `action_landed`, `action_ended`. Child `Trophy` (`Interactable`) is enabled when the animal is down.
* `scenes/dinosaurs/dinosaur_population.tscn`: `spawn_group(species, position, count, options)`; options `fixed`, `radius`, `variant`, `size`, `yaw`, `ally_of`,
  `seconds`, `hostile_to`; `nearest()`, `active()`, `count()`.
* Actors may implement `apply_status(id, seconds, strength, source)` (`stun`, `slow`, `panic`, `blind`, `weak`, `pinned`); people without it only take damage.

## Rebuild assets
    python3 tools/dinosaurs/sketch.py <species> --head --body      clay pictures of the sculpt
    python3 tools/dinosaurs/build.py <species> [--stages geo,tex,anim,glb] [--size 2048]
    python3 tools/dinosaurs/pose.py <species> walk run eat@three death@three:6      clips as pictures without the engine
    python3 tools/common/tex_import.py --hq assets/textures/dinosaurs && tools/common/import.sh
One species = one file in `tools/dinosaurs/species/`.

## Tests
    tools/common/check.sh dinosaurs
    tools/dinosaurs/film.sh <job.json> 480x270      small scenario on the flat world, contact sheet and a log of states (format in tests/dinosaurs/film.gd)
    tools/dinosaurs/shoot.sh <species> turn head far variants

## Contract with the places of the dinosaur mode (from the lead, `scenes/npc/dino_activities.tscn`)
* `player_dinosaur` finds the best `Interactable` (group `interactable`, `can_interact(self)`), emits `interaction_focus_changed` and `interaction_progress`
  like the hunter and calls `try_interact(self)` on the `interact` action.
* The place answers with `perform(kind, position, seconds, amount) -> bool`, kind `eat`, `drink`, `rest`, `mark`: turn to the position, play the clips, fill the
  need by `amount` evenly over the time, then `Events.dino_activity_done(kind, position)`. Moving, attacking or damage ends it early without the event; false
  when it cannot start.
* `restore()` and `teleport(position, yaw)`; death: `player_died`, 4 s, wake at the nearest own nest or `spawn_dinosaur`, `player_respawned`.
* Humans implement `apply_status` for stun, slow, panic, blind, pin.
