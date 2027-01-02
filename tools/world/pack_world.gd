## Turns the arrays written by the Python generators into Godot resources.
## godot --headless --path . --script res://tools/world/pack_world.gd
extends SceneTree

const PACK := "res://.scratch/world/pack/"


func _initialize() -> void:
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PACK + "meta.json"))
	var d := WorldData.new()
	for t: String in meta["territories"]:
		d.territory_ids.append(StringName(t))
	for s: String in meta["surfaces"]:
		d.surface_ids.append(StringName(s))
	d.height_bytes = _bytes("height")
	d.water_bytes = _bytes("water")
	d.territory_map = _bytes("territory")
	d.surface_map = _bytes("surface")
	d.cover_map = _bytes("cover")
	d.block_range = _bytes("blocks").to_float32_array()
	for k: String in meta["curves"]:
		var flat: Array = meta["curves"][k]
		var line := PackedVector3Array()
		for i in range(0, flat.size(), 3):
			line.append(Vector3(flat[i], flat[i + 1], flat[i + 2]))
		d.curves[StringName(k)] = line
	if FileAccess.file_exists(PACK + "pois.json"):
		for p: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(PACK + "pois.json")):
			d.pois.append(_poi(p))
	var err := ResourceSaver.save(d, "res://data/world/land.res", ResourceSaver.FLAG_COMPRESS)
	print("land.res: ", error_string(err), "  ", FileAccess.open("res://data/world/land.res", FileAccess.READ).get_length() / 1024, " KB, ", d.pois.size(), " places")
	_pack_plants()
	quit(0 if err == OK else 1)


func _bytes(name: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(PACK + name + ".bin")


func _poi(p: Dictionary) -> Dictionary:
	return {"id": StringName(p["id"]), "kind": StringName(p["kind"]), "name": p["name"], "position": _vector(p["position"]), "yaw": float(p["yaw"]),
		"radius": float(p["radius"]), "territory": StringName(p["territory"]), "data": _typed(p["data"])}


func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


## JSON knows neither StringName nor Vector3 nor whole numbers.
func _typed(v: Variant) -> Variant:
	if v is Dictionary:
		var d: Dictionary = {}
		for k: String in v:
			d[k] = int(v[k]) if k == "pair" else _typed(v[k])
		return d
	if v is String:
		return StringName(v)
	if v is Array and not (v as Array).is_empty():
		var a: Array = v
		if a[0] is float and a.size() == 3:
			return _vector(a)
		if a[0] is Array and (a[0] as Array).size() == 3:
			var points: Array[Vector3] = []
			for q: Array in a:
				points.append(_vector(q))
			return points
		if a[0] is Dictionary:
			var list: Array[Dictionary] = []
			for q: Dictionary in a:
				list.append(_typed(q))
			return list
	return v


func _pack_plants() -> void:
	var f := PlantField.new()
	f.trees = _bytes("trees")
	f.tree_cells = _bytes("trees_cells").to_int32_array()
	f.under = _bytes("under")
	f.under_cells = _bytes("under_cells").to_int32_array()
	f.trunks = _bytes("trunks").to_vector3_array()
	f.trunk_cells = _bytes("trunks_cells").to_int32_array()
	var path := "res://data/world/plant_field.res"
	var err := ResourceSaver.save(f, path, ResourceSaver.FLAG_COMPRESS)
	print("plant_field.res: ", error_string(err), "  ", FileAccess.open(path, FileAccess.READ).get_length() / 1024, " KB, ", f.trees.size() / 8, " trees, ", f.under.size() / 8, " small plants")
