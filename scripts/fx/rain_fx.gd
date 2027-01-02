## Rain: drops near the camera, a curtain in the distance, splashes on whatever is below the sky, drips under wet crowns.
## A roof or a cave over the camera keeps its surroundings dry.
class_name RainFx
extends Node3D

const DROPS: Array[int] = [420, 900, 1700, 2600]
const SPLASHES: Array[int] = [0, 90, 200, 320]
const VEILS: Array[int] = [1, 1, 2, 2]
const SPLASH_TIME := 0.26

## Metres around the camera that a roof keeps dry; 0 in the open.
var shelter: float = 0.0

var _drops: FxField
var _splashes: MultiMeshInstance3D
var _splash_material: ShaderMaterial
var _veils: Array[MeshInstance3D] = []
var _veil_materials: Array[ShaderMaterial] = []
var _travel := Vector3.ZERO
var _fallen: float = 0.0
var _clock: float = 0.0
var _next: int = 0
var _due: float = 0.0
var _look_up: float = 0.0
var _covered: bool = false
var _level: int = 2


func _ready() -> void:
	_drops = FxField.make("rain_drops", FxField.quad(), DROPS[2], {&"drop": load("res://assets/textures/fx/rain_drop.png")})
	add_child(_drops)
	_splash_material = ShaderMaterial.new()
	_splash_material.shader = load("res://assets/shaders/fx/rain_splash.gdshader")
	_splash_material.set_shader_parameter(&"splash", load("res://assets/textures/fx/splash.png"))
	_splashes = MultiMeshInstance3D.new()
	_splashes.material_override = _splash_material
	_splashes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_splashes.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	_splashes.top_level = true
	add_child(_splashes)
	for i in 2:
		var radius: float = [17.0, 38.0][i]
		var mesh := CylinderMesh.new()
		mesh.top_radius = radius
		mesh.bottom_radius = radius
		mesh.height = radius * 1.7
		mesh.radial_segments = 20
		mesh.rings = 1
		mesh.cap_top = false
		mesh.cap_bottom = false
		var m := ShaderMaterial.new()
		m.shader = load("res://assets/shaders/fx/rain_veil.gdshader")
		m.render_priority = -i
		m.set_shader_parameter(&"streaks", load("res://assets/textures/fx/rain_veil.png"))
		m.set_shader_parameter(&"tiles", [Vector2(11.0, 2.0), Vector2(15.0, 2.6)][i])
		m.set_shader_parameter(&"speed", 2.0 / mesh.height if i == 0 else 2.6 / mesh.height)
		var n := MeshInstance3D.new()
		n.mesh = mesh
		n.material_override = m
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.top_level = true
		add_child(n)
		_veils.append(n)
		_veil_materials.append(m)
	_show(false)


func apply_level(level: int) -> void:
	_level = clampi(level, 0, 3)
	_drops.resize(DROPS[_level])
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = FxField.quad()
	mm.instance_count = SPLASHES[_level]
	for i in mm.instance_count:
		mm.set_instance_custom_data(i, Color(-100.0, 0, 0, 0))
	_splashes.multimesh = mm
	_next = 0


func update(cam: Camera3D, delta: float) -> void:
	var rain := Climate.rain
	var drip := clampf(Climate.wetness * 1.2 - 0.25, 0.0, 1.0) * (1.0 - rain)
	if rain < 0.01 and drip < 0.05:
		if _drops.visible:
			_show(false)
			_travel = Vector3.ZERO
			_fallen = 0.0
		return
	_clock += delta
	_look_for_roof(cam, delta)
	var wind := Climate.wind_dir.normalized() * Climate.wind_strength
	var fall := Vector3(wind.x * 3.6, -9.2 - 1.6 * rain, wind.y * 3.6)
	_travel += fall * delta
	_fallen += -fall.y * delta
	_drops.visible = true
	_drops.show_share(maxf(0.25 + 0.75 * rain, drip * 0.5))
	var dm := _drops.material
	dm.set_shader_parameter(&"fall", fall)
	dm.set_shader_parameter(&"travel", _travel)
	dm.set_shader_parameter(&"amount", clampf(rain * 1.15, 0.0, 1.0))
	dm.set_shader_parameter(&"dripping", maxf(drip, rain * 0.5))
	dm.set_shader_parameter(&"dry_radius", shelter)
	var eye := cam.global_position
	for i in _veils.size():
		var n := _veils[i]
		n.visible = rain > 0.06 and i < VEILS[_level]
		if not n.visible:
			continue
		n.global_position = eye + Vector3.UP * (n.mesh as CylinderMesh).height * 0.12
		_veil_materials[i].set_shader_parameter(&"amount", rain * ([0.30, 0.34][i]) * (1.0 if shelter <= 0.0 else 0.8))
		_veil_materials[i].set_shader_parameter(&"fall", fall)
		_veil_materials[i].set_shader_parameter(&"fallen", _fallen)
	_splashes.visible = SPLASHES[_level] > 0
	if _splashes.visible:
		_splash_material.set_shader_parameter(&"now", _clock)
		_throw_splashes(cam, delta, maxf(rain, drip * 0.06))


func _throw_splashes(cam: Camera3D, delta: float, rain: float) -> void:
	var count: int = SPLASHES[_level]
	_due = minf(_due + delta * rain * count / SPLASH_TIME * 0.9, 14.0)
	if _due < 1.0:
		return
	var space := cam.get_world_3d().direct_space_state
	var ahead := -cam.global_basis.z
	var middle := cam.global_position + Vector3(ahead.x, 0.0, ahead.z).normalized() * 4.5
	var mm := _splashes.multimesh
	while _due >= 1.0:
		_due -= 1.0
		var a := randf() * TAU
		var r := sqrt(randf()) * 8.0
		var p := middle + Vector3(cos(a) * r, 0.0, sin(a) * r)
		# whatever is hit first from above gets the drop: a tent, a rock, the ground
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 9.0, p + Vector3.DOWN * 14.0, 1))
		if hit.is_empty():
			continue
		p = hit["position"]
		var water := WorldInfo.water_height(p.x, p.z) if WorldInfo.has_world() else -INF
		if water > p.y:
			p.y = water
		mm.set_instance_transform(_next, Transform3D(Basis.IDENTITY, p))
		mm.set_instance_custom_data(_next, Color(_clock + randf() * delta, randf_range(0.030, 0.062), randf_range(0.35, 0.75), 0.0))
		_next = (_next + 1) % count


func _look_for_roof(cam: Camera3D, delta: float) -> void:
	_look_up -= delta
	if _look_up <= 0.0:
		_look_up = 0.25
		var from := cam.global_position
		var hit := cam.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.UP * 40.0, 1))
		_covered = not hit.is_empty()
	shelter = move_toward(shelter, 3.2 if _covered else 0.0, delta * 4.0)


func _show(on: bool) -> void:
	_drops.visible = on
	_splashes.visible = on
	for n: MeshInstance3D in _veils:
		n.visible = on
