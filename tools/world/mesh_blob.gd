## Meshes that the Python tools wrote as one binary blob plus a JSON index. Shared by the pack_*.gd scripts.
extends RefCounted


static func build(raw: PackedByteArray, parts: Dictionary) -> ArrayMesh:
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
	return mesh


static func save(mesh: Mesh, path: String) -> int:
	ResourceSaver.save(mesh, path, ResourceSaver.FLAG_COMPRESS)
	return FileAccess.open(path, FileAccess.READ).get_length()


static func _slice(raw: PackedByteArray, at: Array) -> PackedByteArray:
	return raw.slice(int(at[0]), int(at[0]) + int(at[1]))
