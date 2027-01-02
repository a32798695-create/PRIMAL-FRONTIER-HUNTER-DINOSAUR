## Turns the grown plants into compressed ArrayMesh files.
## godot --headless --path . --script res://tools/world/pack_plants.gd
extends SceneTree

const Blob := preload("res://tools/world/mesh_blob.gd")
const SRC := "res://.scratch/plants/"
const DST := "res://assets/models/environment/plants/"


func _initialize() -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SRC + "all.json"))
	var raw := FileAccess.get_file_as_bytes(SRC + "all.bin")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DST))
	var total := 0
	for e: Dictionary in j["meshes"]:
		total += Blob.save(Blob.build(raw, e["parts"]), DST + e["name"] + ".res")
	print(j["meshes"].size(), " meshes, ", total / 1024, " KB")
	quit()

