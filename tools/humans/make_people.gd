## Builds what the GLB files of the people need to become game scenes:
##   assets/animations/humans/people.res      AnimationLibrary shared by everybody
##   assets/materials/humans/<name>.tres      atlas material
##   assets/models/humans/<name>.tscn         model with material, twist bones, motion scale and AnimationPlayer
## Run: godot --headless --path . --script tools/humans/make_people.gd [-- name ...]
extends SceneTree

const LIB := "res://assets/animations/humans/people.res"
const SKELETON := "Rig/Skeleton3D"


func _init() -> void:
	var names := OS.get_cmdline_user_args()
	if FileAccess.file_exists("res://.scratch/people_anims.json"):
		_library()
	for f in DirAccess.get_files_at("res://.scratch"):
		if f.begins_with("person_") and f.ends_with(".json"):
			var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://.scratch/" + f))
			if names.is_empty() or String(meta["name"]) in names:
				_person(meta)
	if names.is_empty() or "camp_tools" in names:
		_material("camp_tools")
	quit()


func _library() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://.scratch/people_anims.json"))
	var lib := AnimationLibrary.new()
	for id: String in data:
		var d: Dictionary = data[id]
		var a := Animation.new()
		var fps: float = d["fps"]
		var n: int = d["frames"]
		a.length = (n - 1) / fps
		a.loop_mode = Animation.LOOP_LINEAR if d["loop"] else Animation.LOOP_NONE
		for bone: String in d["bones"]:
			var t := a.add_track(Animation.TYPE_ROTATION_3D)
			a.track_set_path(t, NodePath(SKELETON + ":" + bone))
			var keys: Array = d["bones"][bone]
			for k in keys.size():
				var q: Array = keys[k]
				a.rotation_track_insert_key(t, k / fps, Quaternion(q[0], q[1], q[2], q[3]).normalized())
		var h := a.add_track(Animation.TYPE_POSITION_3D)
		a.track_set_path(h, NodePath(SKELETON + ":hips"))
		for k in n:
			var p: Array = d["hips"][k]
			a.position_track_insert_key(h, k / fps, Vector3(p[0], p[1], p[2]))
		var w := a.add_track(Animation.TYPE_POSITION_3D)
		a.track_set_path(w, NodePath(SKELETON + ":weapon"))
		var spots: Array = d["weapon"]
		for k in spots.size():
			a.position_track_insert_key(w, k / fps, Vector3(spots[k][0], spots[k][1], spots[k][2]))
		a.optimize(0.006, 0.006, 4)
		a.set_meta(&"speed", float(d["speed"]))
		for e: String in d.get("events", {}):
			a.set_meta(StringName(e), d["events"][e])
		lib.add_animation(StringName(id), a)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(LIB.get_base_dir()))
	ResourceSaver.save(lib, LIB, ResourceSaver.FLAG_COMPRESS)
	print("animations: ", lib.get_animation_list().size(), ", ", FileAccess.get_file_as_bytes(LIB).size() / 1024, " KB")


func _person(meta: Dictionary) -> void:
	var id: String = meta["name"]
	_material(id)
	var mat_path := "res://assets/materials/humans/%s.tres" % id
	var root := (load("res://assets/models/humans/%s.glb" % id) as PackedScene).instantiate() as Node3D
	root.name = id.to_pascal_case()
	var skeleton := root.get_node(SKELETON) as Skeleton3D
	skeleton.motion_scale = meta["motion_scale"]
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		mesh.set_surface_override_material(0, load(mat_path))
	var player := AnimationPlayer.new()
	player.name = "AnimationPlayer"
	root.add_child(player)
	player.owner = root
	player.add_animation_library(&"", load(LIB))
	root.set_meta(&"height", float(meta["height"]))
	root.set_meta(&"eye_height", float(meta["eye"]))
	var packed := PackedScene.new()
	packed.pack(root)
	ResourceSaver.save(packed, "res://assets/models/humans/%s.tscn" % id)
	print(id, ": bones ", skeleton.get_bone_count(), ", motion scale ", skeleton.motion_scale)
	root.free()


func _material(id: String) -> void:
	var mat := ORMMaterial3D.new()
	var tex := "res://assets/textures/humans/%s_%%s.webp" % id
	mat.albedo_texture = load(tex % "albedo")
	mat.normal_enabled = true
	mat.normal_texture = load(tex % "normal")
	mat.orm_texture = load(tex % "orm")
	mat.ao_light_affect = 0.35
	ResourceSaver.save(mat, "res://assets/materials/humans/%s.tres" % id)
