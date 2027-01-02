## Places dinosaur models for pictures (used through "script" in the JSON of tools/common/shot.sh).
## Key "dinos" of the JSON: [{"id", "pos": [x,y,z], "yaw": deg, "clip": "walk", "t": seconds, "phase": 0..1, "alpha", "albino"}]
extends RefCounted


func setup(subject: Node, bench: Node) -> void:
	var cfg: Dictionary = bench.get(&"cfg")
	for d: Dictionary in cfg.get("dinos", []):
		place(subject, d)
	await bench.get_tree().process_frame


static func place(parent: Node, d: Dictionary) -> Node3D:
	var id: String = d["id"]
	var model := (load("res://assets/models/dinosaurs/%s.glb" % id) as PackedScene).instantiate() as Node3D
	parent.add_child(model)
	var p: Array = d.get("pos", [0, 0, 0])
	model.position = Vector3(p[0], p[1], p[2])
	model.rotation.y = deg_to_rad(float(d.get("yaw", 0.0)))
	var mesh := model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	mesh.set_surface_override_material(0, load("res://assets/materials/dinosaurs/%s.tres" % id) as Material)
	for i: int in range(1, mesh.mesh.get_surface_count()):
		mesh.set_surface_override_material(i, load("res://assets/materials/dinosaurs/%s_%d.tres" % [id, i]) as Material)
	for k: String in ["alpha", "albino"]:
		if d.has(k):
			mesh.set_instance_shader_parameter(StringName(k + "_mix"), float(d[k]))
	if d.has("clip"):
		var player := model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
		player.play(StringName(str(d["clip"])))
		var t: float = float(d["t"]) if d.has("t") else float(d.get("phase", 0.0)) * player.current_animation_length
		player.seek(t, true)
		player.pause()
	return model
