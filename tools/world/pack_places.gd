## Camps, ruins and other built places as Godot resources. godot --headless --path . --script res://tools/world/pack_places.gd [-- props]
## With "props" also every single prop (for the viewer and the menu diorama).
extends SceneTree

const Blob := preload("res://tools/world/mesh_blob.gd")
const SRC := "res://.scratch/"
const DST := "res://assets/models/environment/"


func _initialize() -> void:
	_meshes("places", "places", [])
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SRC + "places/all.json"))
	var out := PlaceSet.new()
	for id: String in j["places"]:
		var p: Dictionary = j["places"][id]
		for q: Dictionary in p["pieces"]:
			out.pieces.append({"mesh": String(q["mesh"]), "at": _v(q["at"]), "radius": float(q["size"]), "place": StringName(id)})
		for s: Array in p["solids"]:
			for i in 9:
				out.solids.append(float(s[i]) if i < s.size() else 0.0)
		for c: Array in p["blocks"]:
			out.circles.append(Vector3(c[0], c[1], c[2]))
		for l: Array in p["lights"]:
			out.lights.append({"at": Vector3(l[0], l[1], l[2]), "kind": StringName(l[3])})
		for u: Dictionary in p["use"]:
			out.uses.append({"action": StringName(u["action"]), "text": String(u["text"]), "position": _v(u["position"]), "yaw": float(u["yaw"]), "poi": StringName(u["poi"]), "extra": u.get("extra", {})})
	ResourceSaver.save(out, "res://data/world/places.res", ResourceSaver.FLAG_COMPRESS)
	print(out.pieces.size(), " pieces, ", out.solids.size() / 9, " solids, ", out.circles.size(), " circles")
	var single := OS.get_cmdline_user_args()
	if single.has("props"):
		_meshes("props", "props", [])
	quit()


func _meshes(src: String, dst: String, only: Array) -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SRC + src + "/all.json"))
	var raw := FileAccess.get_file_as_bytes(SRC + src + "/all.bin")
	var folder := DST + dst + "/"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var keep: Dictionary = {}
	var total := 0
	for e: Dictionary in j["meshes"]:
		if not only.is_empty() and not only.has(e["name"]):
			continue
		total += Blob.save(Blob.build(raw, e["parts"]), folder + e["name"] + ".res")
		keep[e["name"] + ".res"] = true
	for file in DirAccess.get_files_at(folder):
		if file.ends_with(".res") and not keep.has(file):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(folder + file))
	print(keep.size(), " meshes in ", dst, ", ", total / 1024, " KB")


func _v(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
