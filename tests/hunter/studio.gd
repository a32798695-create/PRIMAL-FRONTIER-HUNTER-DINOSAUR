## Photo studio for weapons: neutral sky light, key, rim and fill. Used with tools/common/shot.sh to judge models.
extends Node3D

@export var turntable: Node3D

var _model: Node3D


func _ready() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var m := ProceduralSkyMaterial.new()
	# like a forest clearing: bright sky, pale horizon, dark warm ground
	m.sky_top_color = Color(0.30, 0.40, 0.52)
	m.sky_horizon_color = Color(0.62, 0.64, 0.62)
	m.sky_curve = 0.25
	m.ground_horizon_color = Color(0.36, 0.35, 0.30)
	m.ground_bottom_color = Color(0.17, 0.16, 0.12)
	m.ground_curve = 0.12
	sky.sky_material = m
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	we.environment = e
	add_child(we)
	_light(Vector3(-38, 40, 0), 2.2, Color(1.0, 0.95, 0.86), true)
	_light(Vector3(-18, -140, 0), 1.2, Color(0.75, 0.86, 1.0), false)
	_light(Vector3(30, 100, 0), 0.25, Color(1.0, 0.9, 0.8), false)


func _light(rot: Vector3, energy: float, color: Color, shadow: bool) -> void:
	var l := DirectionalLight3D.new()
	l.rotation_degrees = rot
	l.light_energy = energy
	l.light_color = color
	l.shadow_enabled = shadow
	l.directional_shadow_max_distance = 6.0
	l.shadow_bias = 0.02
	l.shadow_normal_bias = 0.4
	add_child(l)


## Shows a weapon scene or a bare model.
func show_model(path: String, yaw_deg: float = 0.0, pitch_deg: float = 0.0) -> void:
	if _model != null:
		_model.queue_free()
	_model = (load(path) as PackedScene).instantiate() as Node3D
	add_child(_model)
	_model.rotation_degrees = Vector3(pitch_deg, yaw_deg, 0)


func turn(yaw_deg: float, pitch_deg: float = 0.0) -> void:
	_model.rotation_degrees = Vector3(pitch_deg, yaw_deg, 0)


## Hides or shows a part, for looking inside.
func part_visible(part: String, on: bool) -> void:
	var n := _model.find_child(part, true, false) as Node3D
	if n != null:
		n.visible = on
