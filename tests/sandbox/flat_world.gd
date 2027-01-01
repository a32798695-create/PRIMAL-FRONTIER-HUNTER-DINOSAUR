## A lit, flat 512 m field for testing characters without the real world.
class_name FlatWorld
extends WorldBase


func _ready() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var mat := ProceduralSkyMaterial.new()
	mat.sky_top_color = Color(0.28, 0.45, 0.68)
	mat.sky_horizon_color = Color(0.72, 0.76, 0.76)
	mat.ground_horizon_color = Color(0.5, 0.5, 0.45)
	sky.sky_material = mat
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 35, 0)
	sun.light_energy = 1.6
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 80.0
	add_child(sun)
	var body := StaticBody3D.new()
	body.collision_layer = 1
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(512, 2, 512)
	cs.shape = box
	cs.position.y = -1.0
	body.add_child(cs)
	add_child(body)
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(512, 512)
	mi.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.23, 0.27, 0.15)
	gm.roughness = 0.95
	mi.material_override = gm
	add_child(mi)


func pois(kind: StringName = &"") -> Array[Dictionary]:
	var all: Array[Dictionary] = [
		{"id": &"flat_spawn", "kind": &"spawn_hunter", "name": "Spawn", "position": Vector3.ZERO, "yaw": 0.0, "radius": 5.0,
			"territory": &"river_valley", "data": {}},
		{"id": &"flat_spawn_dino", "kind": &"spawn_dinosaur", "name": "Spawn", "position": Vector3.ZERO, "yaw": 0.0, "radius": 5.0,
			"territory": &"river_valley", "data": {}},
	]
	if kind == &"":
		return all
	return all.filter(func(p: Dictionary) -> bool: return p["kind"] == kind)
