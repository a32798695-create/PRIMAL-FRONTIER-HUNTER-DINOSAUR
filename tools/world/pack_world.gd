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
	quit(0 if err == OK else 1)


func _bytes(name: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(PACK + name + ".bin")


## JSON knows neither StringName nor Vector3.
func _poi(p: Dictionary) -> Dictionary:
	var pos: Array = p["position"]
	var data: Dictionary = {}
	for k: String in p["data"]:
		var v: Variant = p["data"][k]
		if v is Array and not (v as Array).is_empty() and (v as Array)[0] is Array:
			var pts := PackedVector3Array()
			for q: Array in v:
				pts.append(Vector3(q[0], q[1], q[2]))
			data[k] = pts
		elif v is Array and (v as Array).size() == 3 and (v as Array)[0] is float:
			data[k] = Vector3(v[0], v[1], v[2])
		elif v is String:
			data[k] = StringName(v)
		else:
			data[k] = v
	return {"id": StringName(p["id"]), "kind": StringName(p["kind"]), "name": p["name"], "position": Vector3(pos[0], pos[1], pos[2]), "yaw": float(p["yaw"]),
		"radius": float(p["radius"]), "territory": StringName(p["territory"]), "data": data}
