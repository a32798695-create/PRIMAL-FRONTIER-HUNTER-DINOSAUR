## Static description of one weapon. One .tres per weapon in res://data/weapons/.
class_name WeaponData
extends Resource

enum Category { RIFLE, SHOTGUN, TRANQUILIZER, EXPERIMENTAL }
enum FireMode { BOLT, LEVER, SEMI, PUMP, BREAK_ACTION, BURST, CHARGE }

@export var id: StringName
## Position in the store, 1..15.
@export var order: int = 0
@export var display_name: String = ""
@export_multiline var description: String = ""
@export var category: Category = Category.RIFLE
@export var fire_mode: FireMode = FireMode.BOLT

@export_group("Store")
@export var price: int = 0
@export var required_level: int = 1

@export_group("Ballistics")
## Damage of one projectile to an unarmoured body zone at close range.
@export var damage: float = 40.0
@export var pellets: int = 1
## Shots per second the action allows.
@export var fire_rate: float = 1.0
## 0..1, shown in the store. Spread values below are what the simulation uses.
@export_range(0.0, 1.0) var accuracy: float = 0.7
@export var spread_hip_deg: float = 2.5
@export var spread_aim_deg: float = 0.2
## Metres with full damage; damage falls to 45 % at max_range.
@export var effective_range: float = 120.0
@export var max_range: float = 300.0
@export var muzzle_velocity: float = 700.0
## 0..1, how much of a target's armour is ignored.
@export_range(0.0, 1.0) var penetration: float = 0.1
## Sedation units per hit; 0 for lethal weapons. Compared with DinosaurData.tranq_resistance.
@export var tranq_power: float = 0.0

@export_group("Handling")
@export var magazine_size: int = 5
@export var reserve_ammo: int = 40
@export var reload_time: float = 2.5
## True: rounds go in one by one and the reload can be interrupted.
@export var reload_per_round: bool = false
@export var raise_time: float = 0.55
@export var aim_time: float = 0.28
@export var aim_fov: float = 50.0
## True: a full-screen scope overlay is drawn while aiming.
@export var has_scope: bool = false
@export var scope_zoom: float = 1.0
@export var recoil_pitch_deg: float = 2.0
@export var recoil_yaw_deg: float = 0.6
@export var recoil_kick_back: float = 0.06
@export var sway_deg: float = 0.5
## Movement speed multiplier while carried.
@export var move_multiplier: float = 1.0
## Radius in metres in which animals hear the shot.
@export var noise_radius: float = 220.0

@export_group("Assets")
## res://scenes/weapons/<id>.tscn, root script WeaponModel. Visuals only, no logic.
@export_file("*.tscn") var scene_path: String = ""
@export_file("*.png", "*.webp", "*.svg") var icon_path: String = ""
## Sound ids are "<sound_prefix>.shot", ".reload", ".raise", ".empty", ".action".
@export var sound_prefix: String = ""


func damage_at(distance: float) -> float:
	if distance <= effective_range:
		return damage
	var t := clampf((distance - effective_range) / maxf(max_range - effective_range, 1.0), 0.0, 1.0)
	return damage * lerpf(1.0, 0.45, t)


func is_tranquilizer() -> bool:
	return tranq_power > 0.0
