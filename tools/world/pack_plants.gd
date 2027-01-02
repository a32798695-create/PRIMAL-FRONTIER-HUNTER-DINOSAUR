## Turns the grown plants into compressed ArrayMesh files.
## godot --headless --path . --script res://tools/world/pack_plants.gd
extends SceneTree

const SRC := "res://.scratch/plants/"
const DST := "res://assets/models/environment/plants/"


func _initialize() -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SRC + "all.json"))
	var raw := FileAccess.get_file_as_bytes(SRC + "all.bin")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DST))
	var total := 0
	for e: Dictionary in j["meshes"]:
		var parts: Dictionary = e["parts"]
		var arrays: Array = []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = _slice(raw, parts["v"]).to_vector3_array()
		arrays[Mesh.ARRAY_NORMAL] = _slice(raw, parts["n"]).to_vector3_array()
		arrays[Mesh.ARRAY_TANGENT] = _slice(raw, parts["t"]).to_float32_array()
		arrays[Mesh.ARRAY_TEX_UV] = _slice(raw, parts["uv"]).to_vector2_array()
		arrays[Mesh.ARRAY_TEX_UV2] = _slice(raw, parts["l"]).to_vector2_array()
		arrays[Mesh.ARRAY_COLOR] = _slice(raw, parts["c"]).to_color_array()
		arrays[Mesh.ARRAY_INDEX] = _slice(raw, parts["i"]).to_int32_array()
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
		var path: String = DST + e["name"] + ".res"
		ResourceSaver.save(mesh, path, ResourceSaver.FLAG_COMPRESS)
		total += FileAccess.open(path, FileAccess.READ).get_length()
	print(j["meshes"].size(), " meshes, ", total / 1024, " KB")
	quit()


func _slice(raw: PackedByteArray, at: Array) -> PackedByteArray:
	return raw.slice(int(at[0]), int(at[0]) + int(at[1]))
