## Creates scenes/weapons/<id>.tscn and assets/animations/weapons/<id>.res from the GLB and tools/weapons/out/<id>.json.
## Run through tools/weapons/scenes.sh [id...]
extends SceneTree

const OUT := "res://tools/weapons/out/"


func _init() -> void:
	var ids := OS.get_cmdline_user_args()
	if ids.is_empty():
		for f in DirAccess.get_files_at(ProjectSettings.globalize_path(OUT)):
			if f.ends_with(".json"):
				ids.append(f.get_basename())
	for id in ids:
		_build(id)
	quit()


func _build(id: String) -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ProjectSettings.globalize_path(OUT + id + ".json")))
	var root := Node3D.new()
	root.name = id.to_pascal_case()
	root.set_script(load("res://scripts/weapons/weapon_model.gd"))
	root.set("weapon_id", StringName(id))
	var view: Dictionary = d["view"]
	root.set("hip_position", _vec(view["hip_pos"]))
	root.set("hip_rotation", _vec(view["hip_rot"]))
	root.set("view_fov", float(view.get("fov", 52.0)))
	root.set("aim_view_fov", float(view.get("aim_fov", 38.0)))
	var hidden: Array[StringName] = []
	for p: String in d["parts"]:
		if d["parts"][p]["hidden"]:
			hidden.append(StringName(p))
	root.set("hidden_parts", hidden)
	var model := (load("res://assets/models/weapons/%s.glb" % id) as PackedScene).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE) as Node3D
	model.name = "Model"
	_add(root, model)
	for m: String in d["markers"]:
		var marker := Marker3D.new()
		marker.name = m
		marker.gizmo_extents = 0.02
		marker.transform = _xform(d["markers"][m])
		_add(root, marker)
	var pose := Node3D.new()
	pose.name = "ViewPose"
	_add(root, pose)
	for side: String in ["R", "L"]:
		var h := Node3D.new()
		h.name = "Hand" + side
		h.set_script(load("res://scripts/weapons/hand_target.gd"))
		h.transform = _xform(d["markers"]["Grip" + side])
		h.set("pose", StringName(str(d["hands"][side]["pose"])))
		h.set("spread", float(d["hands"][side]["spread"]))
		_add(root, h)
	var lib := AnimationLibrary.new()
	var bytes := 0
	for a: String in d["anims"]:
		var anim := _animation(d["anims"][a])
		lib.add_animation(StringName(a), anim)
		for t in anim.get_track_count():
			bytes += anim.track_get_key_count(t) * 16
	var lib_path := "res://assets/animations/weapons/%s.res" % id
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/animations/weapons"))
	ResourceSaver.save(lib, lib_path, ResourceSaver.FLAG_COMPRESS)
	lib = ResourceLoader.load(lib_path, "", ResourceLoader.CACHE_MODE_REPLACE) as AnimationLibrary
	var player := AnimationPlayer.new()
	player.name = "AnimationPlayer"
	player.add_animation_library(&"", lib)
	_add(root, player)
	var packed := PackedScene.new()
	packed.pack(root)
	var path := "res://scenes/weapons/%s.tscn" % id
	var err := ResourceSaver.save(packed, path)
	print("scene %s: %d animations, about %d KB, error %d" % [path, lib.get_animation_list().size(), bytes / 1024, err])
	root.free()


func _add(root: Node, n: Node) -> void:
	root.add_child(n)
	n.owner = root


func _animation(d: Dictionary) -> Animation:
	var a := Animation.new()
	a.length = d["len"]
	a.loop_mode = Animation.LOOP_LINEAR if d["loop"] else Animation.LOOP_NONE
	a.step = 1.0 / 60.0
	for path: String in d["tracks"]:
		var pos: Array = d["tracks"][path]["pos"]
		var t := a.add_track(Animation.TYPE_POSITION_3D)
		a.track_set_path(t, path)
		for k: Array in pos:
			a.position_track_insert_key(t, k[0], Vector3(k[1], k[2], k[3]))
		var rot: Array = d["tracks"][path]["rot"]
		t = a.add_track(Animation.TYPE_ROTATION_3D)
		a.track_set_path(t, path)
		for k: Array in rot:
			a.rotation_track_insert_key(t, k[0], Quaternion(k[1], k[2], k[3], k[4]).normalized())
	for part: String in d["show"]:
		var t := _discrete(a, "Model/%s:visible" % part)
		for k: Array in d["show"][part]:
			a.track_insert_key(t, k[0], bool(k[1]))
	for side: String in ["R", "L"]:
		var tp := _discrete(a, "Hand%s:pose" % side)
		var ts := _discrete(a, "Hand%s:spread" % side)
		for k: Array in d["pose"][side]:
			a.track_insert_key(tp, k[0], StringName(str(k[1])))
			a.track_insert_key(ts, k[0], float(k[2]))
	var sq := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(sq, "HandR:squeeze")
	a.value_track_set_update_mode(sq, Animation.UPDATE_CONTINUOUS)
	var keys: Array = d["squeeze"]
	if keys.is_empty():
		keys = [[0.0, 0.0]]
	for k: Array in keys:
		a.track_insert_key(sq, k[0], float(k[1]))
	if not (d["cues"] as Array).is_empty():
		var m := a.add_track(Animation.TYPE_METHOD)
		a.track_set_path(m, ".")
		for k: Array in d["cues"]:
			a.track_insert_key(m, k[0], {"method": &"_cue", "args": [StringName(str(k[1]))]})
	return a


func _discrete(a: Animation, path: String) -> int:
	var t := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(t, path)
	a.value_track_set_update_mode(t, Animation.UPDATE_DISCRETE)
	return t


func _vec(v: Array) -> Vector3:
	return Vector3(v[0], v[1], v[2])


func _xform(d: Dictionary) -> Transform3D:
	var q: Array = d["rot"]
	return Transform3D(Basis(Quaternion(q[0], q[1], q[2], q[3]).normalized()), _vec(d["pos"]))
