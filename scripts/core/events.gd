## Global signal bus. Systems never hold references to each other; they talk through here.
## Every signal is documented with who emits it. Autoload name: Events.
extends Node

# --- Session -------------------------------------------------------------------------------------
## Game scene: a mode (&"hunter" / &"dinosaur") is fully loaded and playable.
signal game_started(mode: StringName)
## Game scene: the session is being torn down (back to menu).
signal game_ended(mode: StringName)
signal player_spawned(player: Node3D)
## cause: &"dinosaur", &"fall", &"drown", &"hunter"
signal player_died(player: Node3D, cause: StringName)
signal player_respawned(player: Node3D)

# --- Player state, read by the HUD ----------------------------------------------------------------
signal player_health_changed(current: float, maximum: float)
signal player_stamina_changed(current: float, maximum: float)
## direction: world-space vector pointing from the player TOWARDS the source of the damage.
signal player_damaged(amount: float, direction: Vector3)
signal stance_changed(crouched: bool)
## 0 = fully hidden, 1 = in plain sight. Emitted by the hunter controller a few times per second.
signal player_exposure_changed(exposure: float)

# --- Weapons (scripts/weapons) --------------------------------------------------------------------
signal weapon_equipped(data: WeaponData, slot: int)
signal ammo_changed(in_magazine: int, reserve: int)
signal weapon_fired(data: WeaponData, origin: Vector3)
signal reload_started(duration: float)
signal reload_finished()
## scoped is true only when a scope overlay must be drawn.
signal aim_changed(aiming: bool, scoped: bool)
## Spread in degrees, used for the crosshair gap.
signal crosshair_spread_changed(degrees: float)
## zone: &"head", &"heart", &"body", &"limb", &"armor"
signal hit_confirmed(zone: StringName, downed: bool)
signal binoculars_changed(active: bool, zoom: float)

# --- Interaction ----------------------------------------------------------------------------------
## The interactable the player currently looks at, or null.
signal interaction_focus_changed(target: Interactable)
## 0..1 while a hold-to-interact is in progress, 0 when it ends.
signal interaction_progress(ratio: float)
## Something was used; InteractionRouter answers payload.action.
signal interaction_done(target: Interactable, by: Node3D)

# --- Dinosaur mode --------------------------------------------------------------------------------
## All values 0..1.
signal dino_needs_changed(hunger: float, thirst: float, energy: float)
## slot: 0 attack, 1 ability 1, 2 ability 2, 3 roar
signal ability_cooldown(slot: int, remaining: float, total: float)
signal dino_sense_changed(active: bool)

# --- World and AI stimuli -------------------------------------------------------------------------
## Anything audible to animals and people. kind: &"gunshot", &"footstep", &"roar", &"impact", &"voice", &"bush"
signal noise_emitted(position: Vector3, radius: float, source: Node, kind: StringName)
## Emitted by dinosaurs on ground contact of a foot (throttled by distance). size in metres.
signal footprint_made(position: Vector3, yaw: float, species_id: StringName, size: float, source: Node)
signal dinosaur_spotted(species_id: StringName, dinosaur: Node3D)
## level: 0 calm, 1 curious, 2 alarmed, 3 attacking or fleeing because of the player.
signal dinosaur_alert_changed(dinosaur: Node3D, level: int)
## A dinosaur was put down (info.kind tells killed from tranquilised).
signal dinosaur_downed(dinosaur: Node3D, info: DamageInfo)
## The player claimed a downed dinosaur. summary is produced by scripts/economy/hunt_rewards.gd
signal trophy_claimed(species_id: StringName, summary: Dictionary)
signal track_inspected(species_id: StringName, position: Vector3)
signal nest_inspected(poi_id: StringName)
signal territory_entered(territory_id: StringName)
signal poi_discovered(poi_id: StringName, kind: StringName)
## People noticed danger at a position. level 1 uneasy, 2 alarm.
signal npc_alarm(position: Vector3, level: int)
signal npc_defeated(npc: Node3D, by: Node)
## Dinosaur mode world interactions. kind: &"eat", &"drink", &"rest", &"mark", &"nest_defended"
signal dino_activity_done(kind: StringName, position: Vector3)

# --- Economy and progression (Profile, Missions, Achievements) ------------------------------------
signal coins_changed(total: int, delta: int, reason: StringName)
signal xp_changed(level: int, xp_in_level: int, xp_needed: int)
signal level_up(level: int)
signal weapon_purchased(weapon_id: StringName)
signal weapon_selected(slot: int, weapon_id: StringName)
signal dinosaur_purchased(dinosaur_id: StringName)
signal dinosaur_selected(dinosaur_id: StringName)
## Fires once, when the player unlocks DINOSAUR MODE in the menu.
signal dinosaur_mode_unlocked()
signal mission_accepted(mission: MissionInstance)
signal mission_progressed(mission: MissionInstance)
signal mission_completed(mission: MissionInstance)
signal mission_failed(mission: MissionInstance)
signal mission_list_changed()
signal achievement_unlocked(achievement_id: StringName)
signal profile_loaded()

# --- Presentation ---------------------------------------------------------------------------------
## kind: &"info", &"reward", &"warning", &"discovery", &"level"
signal toast(text: String, kind: StringName, icon: StringName)
## Any strong shock. Cameras attenuate it by distance to origin.
signal camera_shake(strength: float, duration: float, origin: Vector3)
## Game.markers changed (see Game.set_marker).
signal markers_changed()
signal hud_visibility_requested(visible: bool)
