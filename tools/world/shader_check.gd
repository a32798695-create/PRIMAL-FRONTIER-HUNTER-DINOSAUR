## Compiles every shader of the environment with the real renderer (headless runs never do): tools/world/shader_check.sh
extends Node3D

const DIR := "res://assets/shaders/environment/"


func _ready() -> void:
	var cam := Camera3D.new()
	cam.position = Vector3(0, 0, 6)
	add_child(cam)
	var n := 0
	for file: String in ResourceLoader.list_directory(DIR):
		if not file.ends_with(".gdshader"):
			continue
		var s: Shader = load(DIR + file)
		if s.get_mode() != Shader.MODE_SPATIAL:
			continue
		print("shader ", file)
		var m := ShaderMaterial.new()
		m.shader = s
		var q := MeshInstance3D.new()
		q.mesh = QuadMesh.new()
		q.material_override = m
		q.position = Vector3(n % 6 - 3.0, n / 6 - 2.0, 0.0)
		add_child(q)
		n += 1
	for i in 2:
		await RenderingServer.frame_post_draw
	print("shaders compiled: ", n)
	get_tree().quit()
