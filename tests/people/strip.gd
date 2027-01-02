## Film strip of an animation: several copies of one person, each a little later in the clip. For tools/common/shot.sh:
## "calls": [[".", "strip", ["hunter", "walk", 6, 90.0]]]
extends Node3D

const GAP := 1.15

var copies: Array[Node3D] = []


func _ready() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 35, 0)
	sun.light_energy = 1.5
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.42, 0.47, 0.50)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.62, 0.70, 0.80)
	env.environment.ambient_light_energy = 0.75
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	add_child(env)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(40, 40)
	ground.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.30, 0.31, 0.27)
	mat.roughness = 1.0
	ground.material_override = mat
	add_child(ground)


func strip(person: String, animation: String, count: int = 6, yaw: float = 90.0, weapon: String = "", from: float = 0.0, to: float = -1.0) -> void:
	for c in copies:
		c.queue_free()
	copies.clear()
	for i in count:
		var p := (load("res://assets/models/humans/%s.tscn" % person) as PackedScene).instantiate() as Node3D
		add_child(p)
		copies.append(p)
		p.position = Vector3((i - (count - 1) * 0.5) * GAP, 0, 0)
		p.rotation_degrees.y = yaw
		if weapon.begins_with("tool:"):
			HandProp.attach(p.get_node("Rig/Skeleton3D") as Skeleton3D).show_for(StringName(weapon.trim_prefix("tool:")))
		elif weapon != "":
			HandGun.give(p, load("res://scenes/weapons/%s.tscn" % weapon) as PackedScene)
		var player := p.get_node("AnimationPlayer") as AnimationPlayer
		player.play(animation)
		var length: float = player.get_animation(animation).length if to < 0.0 else to
		player.seek(from + (length - from) * i / float(count), true)
		player.pause()
