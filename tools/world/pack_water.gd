## Water surfaces from gen_water.py -> assets/models/environment/water/*.res
## godot --headless --path . --script res://tools/world/pack_water.gd
extends SceneTree

const SRC := "res://.scratch/world/pack/"
const DST := "res://assets/models/environment/water/"


func _initialize() -> void:
	var list: Array = JSON.parse_string(FileAccess.get_file_as_string(SRC + "water.json"))
	var raw := FileAccess.get_file_as_bytes(SRC + "water.bin")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DST))
	for e: Dictionary in list:
		var parts: Dictionary = e["parts"]
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = _slice(raw, parts["v"]).to_vector3_array()
		a[Mesh.ARRAY_TEX_UV2] = _slice(raw, parts["f"]).to_vector2_array()
		if parts.has("uv"):
			a[Mesh.ARRAY_TEX_UV] = _slice(raw, parts["uv"]).to_vector2_array()
		a[Mesh.ARRAY_COLOR] = _slice(raw, parts["c"]).to_color_array()
		a[Mesh.ARRAY_INDEX] = _slice(raw, parts["i"]).to_int32_array()
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		ResourceSaver.save(mesh, DST + e["name"] + ".res", ResourceSaver.FLAG_COMPRESS)
	print(list.size(), " water meshes")
	quit()


func _slice(raw: PackedByteArray, at: Array) -> PackedByteArray:
	return raw.slice(int(at[0]), int(at[0]) + int(at[1]))
