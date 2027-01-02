## Cave vaults and the hills above them as meshes and collision. godot --headless --path . --script res://tools/world/pack_caves.gd
extends SceneTree

const Blob := preload("res://tools/world/mesh_blob.gd")
const SRC := "res://.scratch/caves/"
const DST := "res://assets/models/environment/caves/"


func _initialize() -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SRC + "all.json"))
	var raw := FileAccess.get_file_as_bytes(SRC + "all.bin")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DST))
	var total := 0
	var index: Dictionary = {}
	for e: Dictionary in j["meshes"]:
		var mesh := Blob.build(raw, e["parts"])
		total += Blob.save(mesh, DST + e["name"] + ".res")
		var shape := mesh.create_trimesh_shape()
		shape.backface_collision = true
		ResourceSaver.save(shape, DST + e["name"] + "_solid.res", ResourceSaver.FLAG_COMPRESS)
	for id: String in j["caves"]:
		var c: Dictionary = j["caves"][id]
		index[StringName(id)] = {"at": Vector3(c["at"][0], c["at"][1], c["at"][2]), "radius": float(c["radius"]), "deep": Vector3(c["deep"][0], c["deep"][1], c["deep"][2])}
	var out := PlaceSet.new()
	for id: StringName in index:
		out.pieces.append({"mesh": String(id), "at": index[id]["at"], "radius": index[id]["radius"], "deep": index[id]["deep"]})
	ResourceSaver.save(out, "res://data/world/caves.res", ResourceSaver.FLAG_COMPRESS)
	print(index.size(), " caves, ", total / 1024, " KB")
	quit()
