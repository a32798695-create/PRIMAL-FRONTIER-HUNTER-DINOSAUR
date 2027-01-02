## Test target with the actor contract of an animal: hitboxes, health, sedation, a clear answer to every hit. Not part of the game.
class_name TargetDummy
extends Node3D

signal hit(info: DamageInfo)

const ZONE_FACTOR := {&"head": 2.5, &"heart": 1.8, &"body": 1.0, &"limb": 0.6, &"armor": 0.3}

var health: float = 200.0
var max_health: float = 200.0
var sedation: float = 0.0
var resistance: float = 50.0
var species: StringName = &"gallimimus"
var last: DamageInfo
var hits: int = 0
## Metres per second to the right, turning round every 4 m.
var pace: float = 0.0

var _way: float = 0.0
var _label := Label3D.new()


func _ready() -> void:
	add_to_group(&"dinosaurs")
	_zone(&"body", Vector3(0, 1.05, 0), Vector3(1.5, 0.8, 0.5), Color(0.45, 0.36, 0.24))
	_zone(&"heart", Vector3(0.45, 1.0, 0.0), Vector3(0.24, 0.24, 0.56), Color(0.55, 0.16, 0.12))
	_zone(&"head", Vector3(1.05, 1.65, 0), Vector3(0.5, 0.34, 0.34), Color(0.5, 0.42, 0.28))
	_zone(&"limb", Vector3(-0.4, 0.33, 0), Vector3(0.18, 0.66, 0.34), Color(0.36, 0.3, 0.2))
	_zone(&"limb", Vector3(0.4, 0.33, 0), Vector3(0.18, 0.66, 0.34), Color(0.36, 0.3, 0.2))
	_label.position = Vector3(0, 2.3, 0)
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.fixed_size = true
	_label.pixel_size = 0.0012
	_label.no_depth_test = true
	add_child(_label)


func _physics_process(delta: float) -> void:
	if pace == 0.0:
		return
	_way += delta * pace
	position.x += delta * pace * (1.0 if fposmod(_way, 8.0) < 4.0 else -1.0)


func apply_damage(info: DamageInfo) -> void:
	last = info
	hits += 1
	hit.emit(info)
	if not is_alive():
		return
	if info.kind == DamageInfo.Kind.TRANQUILIZER:
		sedation += info.tranq_power
	health -= info.amount * float(ZONE_FACTOR.get(info.zone, 1.0))
	_label.text = "%s %.0f  |  %.0f m  |  %.0f / %.0f" % [info.zone, info.amount, info.distance, maxf(health, 0.0), max_health]
	if not is_alive():
		rotation_degrees.x = -88.0
		Events.dinosaur_downed.emit(self, info)


func is_alive() -> bool:
	return health > 0.0 and sedation < resistance


func get_faction() -> StringName:
	return &"animal"


func get_visibility_factor() -> float:
	return 1.0


func get_body_radius() -> float:
	return 0.8


func _zone(zone: StringName, at: Vector3, size: Vector3, color: Color) -> void:
	var h := Hitbox.new()
	h.zone = zone
	h.actor = self
	h.position = at
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	cs.shape = box
	h.add_child(cs)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.9
	bm.material = m
	mi.mesh = bm
	h.add_child(mi)
	add_child(h)
