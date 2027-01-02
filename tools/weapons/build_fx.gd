## Writes scenes/fx/muzzle_*.tscn and hit_*.tscn.  godot --headless --path . res://tools/weapons/build_fx.tscn
## The effects are tables here because eleven hand-kept particle scenes drift apart; +Y is the surface normal or the shooting direction.
extends Node

const SHEET := "res://assets/textures/weapons/fx_sheet.webp"
const FLASH := "res://assets/textures/weapons/fx_flash.webp"
const MAT := "res://assets/materials/weapons/"

enum Row { SMOKE, DUST, ROCK, DIRT, WOOD, LEAF, WATER, SPECIAL }


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(MAT))
	_material("fx_lit", false)
	_material("fx_glow", true)
	_flash_material("fx_flash_front", FLASH, Vector2(4, 2), Color.WHITE, 4.0, true)
	_flash_material("fx_flash_side", FLASH, Vector2(4, 2), Color.WHITE, 3.2, false)
	_flash_material("fx_energy_front", FLASH, Vector2(4, 2), Color(0.10, 0.85, 0.80), 6.0, true)
	_flash_material("fx_energy_side", FLASH, Vector2(4, 2), Color(0.10, 0.85, 0.80), 4.0, false)
	_flash_material("fx_ring", SHEET, Vector2(8, 8), Color(0.75, 0.82, 0.85), 0.55, false)

	var r := _root("muzzle_rifle", 2.2, {"flash_time": 0.045, "light_time": 0.075, "light_energy": 7.0})
	_flashes(r, "fx_flash", 0.30, 0.34, 0.16)
	_light(r, Color(1.0, 0.76, 0.45), 9.0)
	_burst(r, "Smoke", Row.SMOKE, 6, 1.1, Color(0.80, 0.79, 0.77, 0.15), [0.6, 3.2], 10.0, [0.09, 0.17], 0.35, 2.6, 3.0)
	_burst(r, "Sparks", Row.SPECIAL, 7, 0.16, Color(1.0, 0.8, 0.5, 1.0), [6.0, 16.0], 16.0, [0.05, 0.11], 3.0, 1.0, 0.0, {"glow": true, "last": 2, "along": true})
	_save(r)

	r = _root("muzzle_shotgun", 2.6, {"flash_time": 0.055, "light_time": 0.09, "light_energy": 9.0})
	_flashes(r, "fx_flash", 0.46, 0.44, 0.26)
	_light(r, Color(1.0, 0.72, 0.40), 11.0)
	_burst(r, "Smoke", Row.SMOKE, 9, 1.4, Color(0.78, 0.77, 0.75, 0.19), [0.8, 4.8], 14.0, [0.12, 0.23], 0.3, 2.8, 3.4)
	_burst(r, "Sparks", Row.SPECIAL, 14, 0.20, Color(1.0, 0.75, 0.45, 1.0), [7.0, 20.0], 20.0, [0.06, 0.13], 3.0, 1.0, 0.0, {"glow": true, "last": 2, "along": true})
	_save(r)

	r = _root("muzzle_dart", 1.4, {"flash_time": 0.001, "light_time": 0.001})
	_burst(r, "Gas", Row.SMOKE, 9, 0.75, Color(0.94, 0.97, 1.0, 0.24), [1.0, 5.5], 9.0, [0.05, 0.11], 0.0, 3.2, 5.0)
	_save(r)

	r = _root("muzzle_energy", 1.6, {"flash_time": 0.10, "light_time": 0.16, "light_energy": 8.0})
	_flashes(r, "fx_energy", 0.34, 0.30, 0.12)
	_light(r, Color(0.30, 1.0, 0.92), 10.0)
	_burst(r, "Sparks", Row.SPECIAL, 16, 0.30, Color(0.35, 1.0, 0.95, 1.0), [2.0, 12.0], 30.0, [0.04, 0.10], 0.0, 1.0, 2.0, {"glow": true, "last": 2, "along": true})
	_burst(r, "Haze", Row.SMOKE, 4, 0.8, Color(0.55, 0.85, 0.85, 0.16), [0.4, 1.6], 14.0, [0.18, 0.28], 0.5, 2.2, 2.0)
	_save(r)

	r = _root("hit_dirt", 2.4, {})
	_burst(r, "Dust", Row.DUST, 9, 1.7, Color(0.50, 0.41, 0.31, 0.38), [0.8, 3.6], 20.0, [0.12, 0.25], 0.5, 2.7, 2.6)
	_burst(r, "Clods", Row.DIRT, 16, 0.95, Color(0.85, 0.80, 0.74, 1.0), [1.8, 5.6], 30.0, [0.04, 0.10], 9.8, 0.9, 0.2, {"solid": true})
	_save(r)

	r = _root("hit_rock", 2.2, {"flash_time": 0.03, "light_time": 0.001})
	_burst(r, "Dust", Row.DUST, 8, 1.5, Color(0.64, 0.62, 0.58, 0.34), [1.0, 4.0], 24.0, [0.09, 0.20], 0.3, 2.8, 2.8)
	_burst(r, "Chips", Row.ROCK, 16, 0.9, Color(0.95, 0.93, 0.90, 1.0), [2.4, 7.5], 42.0, [0.03, 0.075], 9.8, 0.9, 0.1, {"solid": true})
	_burst(r, "Sparks", Row.SPECIAL, 8, 0.22, Color(1.0, 0.82, 0.5, 1.0), [4.0, 11.0], 55.0, [0.03, 0.08], 6.0, 1.0, 0.0, {"glow": true, "last": 2, "along": true})
	_save(r)

	r = _root("hit_wood", 2.2, {})
	_burst(r, "Dust", Row.DUST, 5, 1.2, Color(0.60, 0.50, 0.38, 0.30), [0.6, 2.4], 26.0, [0.08, 0.16], 0.4, 2.6, 2.6)
	_burst(r, "Splinters", Row.WOOD, 15, 1.1, Color(1.0, 0.97, 0.92, 1.0), [2.0, 6.5], 40.0, [0.06, 0.15], 9.0, 0.95, 0.5, {"solid": true})
	_save(r)

	r = _root("hit_leaves", 3.0, {})
	_burst(r, "Leaves", Row.LEAF, 14, 2.2, Color(0.95, 0.97, 0.88, 1.0), [0.9, 3.8], 60.0, [0.06, 0.14], 2.2, 0.95, 1.6, {"solid": true})
	_burst(r, "Dust", Row.DUST, 3, 0.9, Color(0.45, 0.48, 0.34, 0.24), [0.4, 1.4], 40.0, [0.14, 0.24], 0.2, 2.2, 2.0)
	_save(r)

	r = _root("hit_water", 2.0, {"ring_size": 1.9, "ring_time": 1.1})
	_burst(r, "Sheet", Row.WATER, 5, 0.55, Color(0.90, 0.95, 0.97, 0.42), [1.6, 3.2], 7.0, [0.16, 0.34], 7.0, 1.9, 0.5, {"first": 4, "upright": true})
	_burst(r, "Drops", Row.WATER, 16, 0.95, Color(0.92, 0.97, 1.0, 0.85), [2.0, 5.2], 26.0, [0.10, 0.22], 9.8, 0.9, 0.1, {"last": 3})
	_ring(r)
	_save(r)

	r = _root("hit_hide", 1.6, {})
	_burst(r, "Dust", Row.DUST, 6, 0.95, Color(0.50, 0.40, 0.31, 0.36), [0.5, 2.2], 34.0, [0.08, 0.17], 0.5, 2.5, 2.8)
	_burst(r, "Hair", Row.SPECIAL, 9, 0.85, Color(1.0, 0.95, 0.9, 0.95), [0.9, 3.2], 50.0, [0.06, 0.13], 3.6, 1.1, 1.4, {"first": 5, "solid": true})
	_save(r)

	r = _root("hit_dart", 1.1, {})
	_burst(r, "Dust", Row.DUST, 4, 0.6, Color(0.56, 0.48, 0.38, 0.34), [0.3, 1.0], 36.0, [0.07, 0.14], 0.3, 2.2, 2.5)
	_burst(r, "Hair", Row.SPECIAL, 4, 0.6, Color(1.0, 0.95, 0.9, 0.9), [0.6, 1.8], 50.0, [0.04, 0.08], 3.0, 1.1, 1.4, {"first": 5, "solid": true})
	_save(r)
	get_tree().quit()


func _root(id: String, life: float, props: Dictionary) -> Node3D:
	var r := Node3D.new()
	r.name = id.to_pascal_case()
	r.set_script(load("res://scripts/weapons/fx_burst.gd"))
	for k: String in props:
		r.set(k, props[k])
	r.set_meta(&"lifetime", life)
	r.set_meta(&"id", id)
	return r


## velocity [min, max] in m/s, size [min, max] in metres, growth = final size factor.
func _burst(r: Node3D, title: String, row: Row, amount: int, life: float, color: Color, velocity: Array, cone: float, size: Array, gravity: float,
		growth: float, damping: float, o: Dictionary = {}) -> void:
	var p := CPUParticles3D.new()
	p.name = title
	p.amount = amount
	p.lifetime = life
	p.one_shot = true
	p.emitting = false
	p.explosiveness = 0.97
	p.local_coords = false
	p.direction = Vector3.UP
	p.spread = cone
	p.initial_velocity_min = velocity[0]
	p.initial_velocity_max = velocity[1]
	# warm air and fine dust rise a little, solid bits fall
	p.gravity = Vector3(0, -gravity if o.get("solid", false) or row == Row.WATER or o.get("glow", false) else gravity, 0)
	p.damping_min = damping * 0.8
	p.damping_max = damping * 1.3
	p.scale_amount_min = size[0]
	p.scale_amount_max = size[1]
	var c := Curve.new()
	c.add_point(Vector2(0.0, 0.45 if growth > 1.5 else 1.0), 0, 3.0 if growth > 1.5 else 0.0)
	c.add_point(Vector2(1.0, 1.0 if growth > 1.5 else growth))
	p.scale_amount_curve = c
	if growth > 1.5:
		p.scale_amount_min *= growth
		p.scale_amount_max *= growth
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.10, 1.0] if growth > 1.5 else [0.0, 0.75, 1.0])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0.65 if growth > 1.5 else 1.0), Color.WHITE, Color(1, 1, 1, 0)])
	p.color = color
	p.color_ramp = fade
	var v := Gradient.new()
	v.colors = PackedColorArray([Color(0.80, 0.80, 0.80), Color(1.1, 1.1, 1.1)])
	p.color_initial_ramp = v
	if not o.get("along", false) and not o.get("upright", false):
		p.angle_min = -180.0
		p.angle_max = 180.0
		p.angular_velocity_min = -260.0 if o.get("solid", false) else -24.0
		p.angular_velocity_max = -p.angular_velocity_min
	p.anim_offset_min = (row * 8 + int(o.get("first", 0)) + 0.02) / 64.0
	p.anim_offset_max = (row * 8 + int(o.get("last", 7)) + 0.98) / 64.0
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.02
	var q := QuadMesh.new()
	q.material = load(MAT + ("fx_glow.tres" if o.get("glow", false) else "fx_lit.tres"))
	if o.get("along", false):
		# sparks are drawn along their flight
		p.particle_flag_align_y = true
		p.mesh = _spark()
	else:
		p.mesh = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3(-4, -4, -4), Vector3(8, 8, 8))
	r.add_child(p)
	p.owner = r


## Two crossed quads along Y; the sheet cell lies sideways on them.
func _spark() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side: Vector3 in [Vector3(0.16, 0, 0), Vector3(0, 0, 0.16)]:
		for i: int in [0, 1, 2, 0, 2, 3]:
			var u: float = [0.0, 0.0, 1.0, 1.0][i]
			var v: float = [0.0, 1.0, 1.0, 0.0][i]
			st.set_normal(Vector3.UP)
			st.set_uv(Vector2(u, v))
			st.add_vertex(side * (v * 2.0 - 1.0) + Vector3(0, (u - 0.5) * 2.2, 0))
	st.set_material(load(MAT + "fx_glow_along.tres"))
	return st.commit()


func _flashes(r: Node3D, mat: String, front: float, length: float, width: float) -> void:
	var q := QuadMesh.new()
	q.size = Vector2(front, front)
	q.material = load(MAT + mat + "_front.tres")
	_mesh(r, "Front", q, Transform3D(Basis.IDENTITY, Vector3(0, 0.02, 0)))
	for i in 2:
		var s := QuadMesh.new()
		s.size = Vector2(length, width)
		s.material = load(MAT + mat + "_side.tres")
		var b := Basis(Vector3.UP, i * PI * 0.5) * Basis(Vector3(0, 0, 1), PI * 0.5)
		_mesh(r, "Side%d" % i, s, Transform3D(b, Vector3(0, length * 0.46, 0)))


func _ring(r: Node3D) -> void:
	var q := PlaneMesh.new()
	q.size = Vector2.ONE
	q.material = load(MAT + "fx_ring.tres")
	_mesh(r, "Ring", q, Transform3D(Basis.IDENTITY, Vector3(0, 0.02, 0)))
	(r.get_node("Ring") as MeshInstance3D).set_instance_shader_parameter(&"frame", 59.0)


func _mesh(r: Node3D, title: String, mesh: Mesh, at: Transform3D) -> void:
	var m := MeshInstance3D.new()
	m.name = title
	m.mesh = mesh
	m.transform = at
	m.visible = false
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	r.add_child(m)
	m.owner = r


func _light(r: Node3D, color: Color, reach: float) -> void:
	var l := OmniLight3D.new()
	l.name = "Light"
	l.light_color = color
	l.omni_range = reach
	l.omni_attenuation = 1.4
	l.light_specular = 0.3
	l.visible = false
	r.add_child(l)
	l.owner = r


func _material(id: String, glow: bool) -> void:
	for along: bool in ([false, true] if glow else [false]):
		var m := StandardMaterial3D.new()
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if glow else BaseMaterial3D.SHADING_MODE_PER_VERTEX
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if glow else BaseMaterial3D.BLEND_MODE_MIX
		m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT_WRAP
		m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		m.vertex_color_use_as_albedo = true
		m.albedo_texture = load(SHEET)
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		m.disable_receive_shadows = true
		if along:
			m.particles_anim_enabled = true
		else:
			m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
			m.billboard_keep_scale = true
		m.particles_anim_h_frames = 8
		m.particles_anim_v_frames = 8
		m.particles_anim_loop = false
		if glow:
			m.albedo_color = Color(3.0, 3.0, 3.0)
		ResourceSaver.save(m, MAT + id + ("_along" if along else "") + ".tres")


func _flash_material(id: String, sheet: String, cells: Vector2, tint: Color, strength: float, billboard: bool) -> void:
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/shaders/weapons/flash.gdshader")
	m.set_shader_parameter(&"sheet", load(sheet))
	m.set_shader_parameter(&"cells", cells)
	m.set_shader_parameter(&"tint", tint)
	m.set_shader_parameter(&"strength", strength)
	m.set_shader_parameter(&"billboard", billboard)
	ResourceSaver.save(m, MAT + id + ".tres")


func _save(r: Node3D) -> void:
	var ps := PackedScene.new()
	ps.pack(r)
	var path := "res://scenes/fx/%s.tscn" % r.get_meta(&"id")
	print(path, " ", ResourceSaver.save(ps, path))
	r.free()
