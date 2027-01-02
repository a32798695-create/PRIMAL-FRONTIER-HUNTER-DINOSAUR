## Loads scenes in the background for the interface. Scripts of a scene are compiled on the main thread first: a scene whose
## scripts refer to each other by class name can fail to parse when a worker thread meets them for the first time.
class_name UiLoader
extends RefCounted

static var _seen: Dictionary[String, bool] = {}


static func request(path: String) -> bool:
	if not ResourceLoader.exists(path):
		return false
	_scripts_of(path, 0)
	return ResourceLoader.load_threaded_request(path) == OK


static func _scripts_of(path: String, depth: int) -> void:
	if _seen.has(path) or depth > 4:
		return
	_seen[path] = true
	for d: String in ResourceLoader.get_dependencies(path):
		var file := d.get_slice("::", d.get_slice_count("::") - 1)
		if file.ends_with(".gd"):
			load(file)
		elif file.ends_with(".tres") or file.ends_with(".tscn"):
			_scripts_of(file, depth + 1)
