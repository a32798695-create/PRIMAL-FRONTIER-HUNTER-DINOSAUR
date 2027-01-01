## Persistent storage. Systems register as providers and only deal with dictionaries. Autoload name: Save.
##
## A provider is any object with  save_state() -> Dictionary  and  load_state(data: Dictionary) -> void.
## Providers register in their _ready(); load_state is called immediately when data for the section exists.
extends Node

signal saved()

const SAVE_PATH := "user://save/profile.json"
const BACKUP_PATH := "user://save/profile.bak.json"
const VERSION := 1

var _providers: Dictionary = {}
var _data: Dictionary = {}
var _dirty: bool = false
var _timer: float = 0.0


func _init() -> void:
	_data = _read()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func register(section: StringName, provider: Object) -> void:
	_providers[section] = provider
	var all: Dictionary = _data.get("sections", {})
	if all.has(str(section)):
		provider.call(&"load_state", all[str(section)])


## Marks the profile dirty; the file is written within a couple of seconds.
func request_save() -> void:
	_dirty = true


func save_now() -> void:
	var sections: Dictionary = _data.get("sections", {})
	for s: StringName in _providers:
		var p: Object = _providers[s]
		if is_instance_valid(p):
			sections[str(s)] = p.call(&"save_state")
	_data = {"version": VERSION, "sections": sections}
	_write()
	_dirty = false
	_timer = 0.0
	saved.emit()


func has_save() -> bool:
	return not (_data.get("sections", {}) as Dictionary).is_empty()


## Wipes progress (not settings) and reloads defaults in every provider.
func reset_progress() -> void:
	var sections: Dictionary = _data.get("sections", {})
	for s: String in sections.keys():
		if s != "settings":
			sections.erase(s)
	for s: StringName in _providers:
		if s != &"settings":
			(_providers[s] as Object).call(&"load_state", {})
	save_now()


func _process(delta: float) -> void:
	if _dirty:
		_timer += delta
		if _timer > 1.5:
			save_now()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if not _providers.is_empty():
			save_now()


func _read() -> Dictionary:
	for path: String in [SAVE_PATH, BACKUP_PATH]:
		if not FileAccess.file_exists(path):
			continue
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		if parsed is Dictionary and (parsed as Dictionary).has("sections"):
			return parsed
	return {"version": VERSION, "sections": {}}


func _write() -> void:
	DirAccess.make_dir_recursive_absolute("user://save")
	var tmp := SAVE_PATH + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("Save: cannot write %s" % tmp)
		return
	f.store_string(JSON.stringify(_data, "\t"))
	f.close()
	if FileAccess.file_exists(SAVE_PATH):
		DirAccess.copy_absolute(SAVE_PATH, BACKUP_PATH)
	DirAccess.rename_absolute(tmp, SAVE_PATH)
