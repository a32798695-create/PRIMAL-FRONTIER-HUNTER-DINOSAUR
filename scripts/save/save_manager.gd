## Persistent storage. Systems register as providers and only deal with dictionaries. Autoload name: Save.
##
## A provider is any object with  save_state() -> Dictionary  and  load_state(data: Dictionary) -> void.
## Providers register in their _ready(); load_state is called immediately when data for the section exists.
##
## How a save survives accidents: the new file is written beside the old one, read back and compared, the old one is copied
## to the backup, and only then the new one takes its place in a single rename. At every moment at least one complete
## file is on the disk. SaveFile knows the format, the checksum and the migrations.
extends Node

signal saved()
## The newest file was damaged and an older one had to be used. Shown to the player once by the menu.
signal recovered_from_backup()

const SAVE_PATH := "user://save/profile.json"
const BACKUP_PATH := "user://save/profile.bak.json"
const TEMP_PATH := "user://save/profile.tmp.json"
const DAMAGED_PATH := "user://save/profile.damaged.json"
const VERSION := SaveFile.VERSION

## Seconds between a change and the write, so that a burst of changes costs one write.
const DELAY := 1.5
## Walked distance and play time change without anybody asking for a save.
const AUTOSAVE := 60.0

## True when this session started from the backup.
var recovered: bool = false
var last_error: String = ""

var _providers: Dictionary = {}
var _data: Dictionary = {}
var _dirty: bool = false
var _timer: float = 0.0
var _autosave: float = 0.0
var _task: int = -1
## Result of the background write: empty or an error text.
var _task_error: String = ""
var _task_running: bool = false


func _init() -> void:
	_data = _read()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	register(&"ui", UiState)
	if recovered:
		recovered_from_backup.emit.call_deferred()


func register(section: StringName, provider: Object) -> void:
	_providers[section] = provider
	var all: Dictionary = _data.get("sections", {})
	if all.has(str(section)) and all[str(section)] is Dictionary:
		provider.call(&"load_state", all[str(section)])


## Marks the profile dirty; the file is written within a couple of seconds.
func request_save() -> void:
	_dirty = true


## Writes immediately and returns when the file is on the disk.
func save_now() -> void:
	_finish_task()
	_collect()
	last_error = _write(SaveFile.encode(_data))
	_after_write()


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
	if _task_running and WorkerThreadPool.is_task_completed(_task):
		_finish_task()
	if Game.mode != &"" and not get_tree().paused:
		_autosave += delta
		if _autosave > AUTOSAVE:
			_dirty = true
	if _dirty:
		_timer += delta
		if _timer > DELAY and not _task_running:
			_save_in_background()


func _notification(what: int) -> void:
	match what:
		NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_GO_BACK_REQUEST:
			if not _providers.is_empty():
				save_now()
		NOTIFICATION_PREDELETE:
			_finish_task()


## Collecting needs the main thread, writing to flash memory can take long enough to drop a frame.
func _save_in_background() -> void:
	_collect()
	var text := SaveFile.encode(_data)
	_dirty = false
	_timer = 0.0
	_autosave = 0.0
	_task_running = true
	_task = WorkerThreadPool.add_task(func() -> void: _task_error = _write(text), false, "save profile")


func _finish_task() -> void:
	if not _task_running:
		return
	WorkerThreadPool.wait_for_task_completion(_task)
	_task_running = false
	last_error = _task_error
	_after_write()


func _after_write() -> void:
	_dirty = false
	_timer = 0.0
	_autosave = 0.0
	if last_error == "":
		saved.emit()
	else:
		push_error("Save: " + last_error)


func _collect() -> void:
	var sections: Dictionary = _data.get("sections", {})
	for s: StringName in _providers:
		var p: Object = _providers[s]
		if is_instance_valid(p):
			sections[str(s)] = p.call(&"save_state")
	_data = {"version": VERSION, "sections": sections}


## Returns an empty string or what went wrong. Runs on a worker thread, so it only touches files.
func _write(text: String) -> String:
	DirAccess.make_dir_recursive_absolute(SAVE_PATH.get_base_dir())
	var f := FileAccess.open(TEMP_PATH, FileAccess.WRITE)
	if f == null:
		return "cannot open %s (%s)" % [TEMP_PATH, error_string(FileAccess.get_open_error())]
	f.store_string(text)
	f.flush()
	var write_error := f.get_error()
	f.close()
	if write_error != OK or FileAccess.get_file_as_string(TEMP_PATH) != text:
		return "the file could not be written completely (%s)" % error_string(write_error)
	# Never let a damaged file replace a good backup.
	if FileAccess.file_exists(SAVE_PATH) and SaveFile.decode(FileAccess.get_file_as_string(SAVE_PATH)).get("intact", false):
		DirAccess.copy_absolute(SAVE_PATH, BACKUP_PATH)
	var err := DirAccess.rename_absolute(TEMP_PATH, SAVE_PATH)
	return "" if err == OK else "cannot replace %s (%s)" % [SAVE_PATH, error_string(err)]


## Newest intact file wins. A file that can be parsed but fails the checksum is only used when nothing better exists.
func _read() -> Dictionary:
	var fallback: Dictionary = {}
	var damaged := false
	for path: String in [SAVE_PATH, TEMP_PATH, BACKUP_PATH]:
		if not FileAccess.file_exists(path):
			continue
		var result := SaveFile.decode(FileAccess.get_file_as_string(path))
		if bool(result["intact"]):
			recovered = damaged
			return result["data"]
		if path == SAVE_PATH:
			damaged = true
			DirAccess.copy_absolute(SAVE_PATH, DAMAGED_PATH)
		if fallback.is_empty() and not (result["data"] as Dictionary).is_empty():
			fallback = result["data"]
	recovered = not fallback.is_empty()
	return fallback if not fallback.is_empty() else {"version": VERSION, "sections": {}}
