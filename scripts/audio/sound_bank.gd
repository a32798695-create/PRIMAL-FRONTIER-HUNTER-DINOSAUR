## Finds the recordings behind a sound id, loads them in the background and picks one that was not heard just before.
class_name SoundBank
extends RefCounted

const TABLE := "res://data/audio/sounds.tres"
const PARALLEL := 4


class Entry:
	extends RefCounted
	var id: StringName
	var files: PackedStringArray = []
	var streams: Array[AudioStream] = []
	var bus: StringName = &"SFX"
	var volume: float = 0.0
	var pitch: float = 0.0
	var loop: bool = false
	var size: float = 10.0
	var reach: float = 60.0
	var voices: int = 4
	var priority: int = 3
	var gap: float = 0.0
	var last_take: int = -1
	var last_time: int = -100000

	## A take, never the same twice in a row.
	func pick() -> AudioStream:
		var i := 0
		if files.size() > 1:
			i = randi() % files.size()
			if i == last_take:
				i = (i + 1 + randi() % (files.size() - 1)) % files.size()
		last_take = i
		return stream(i)

	func stream(i: int) -> AudioStream:
		if streams[i] == null:
			keep(i, ResourceLoader.load(files[i], "AudioStream") as AudioStream)
		return streams[i]

	func keep(i: int, s: AudioStream) -> void:
		if s is AudioStreamOggVorbis:
			(s as AudioStreamOggVorbis).loop = loop
		streams[i] = s


var entries: Dictionary[StringName, Entry] = {}
var _wanted: Array[Array] = []       # [Entry, take]
var _loading: Array[Array] = []


func _init() -> void:
	var table: SoundTable = load(TABLE) as SoundTable if ResourceLoader.exists(TABLE) else null
	if table == null:
		return
	for key: String in table.entries:
		var row: Dictionary = table.entries[key]
		var e := Entry.new()
		e.id = StringName(key)
		e.files = PackedStringArray(row["files"])
		e.streams.resize(e.files.size())
		e.bus = StringName(row["bus"] as String)
		e.volume = row["volume"]
		e.pitch = row["pitch"]
		e.loop = row["loop"]
		e.size = row["size"]
		e.reach = row["range"]
		e.voices = row["voices"]
		e.priority = row["priority"]
		e.gap = row["gap"]
		entries[e.id] = e


func find(id: StringName) -> Entry:
	return entries.get(id)


## Puts all sounds whose id begins with one of the prefixes on the loading list, the first prefix first.
func want(prefixes: PackedStringArray) -> void:
	for p: String in prefixes:
		for e: Entry in entries.values():
			if e.loop or e.bus == &"Music" or not String(e.id).begins_with(p):
				continue
			for i: int in e.files.size():
				if e.streams[i] == null:
					_wanted.append([e, i])


## Called every frame; costs nothing once everything is there.
func step() -> void:
	for i: int in range(_loading.size() - 1, -1, -1):
		var e: Entry = _loading[i][0]
		var take: int = _loading[i][1]
		match ResourceLoader.load_threaded_get_status(e.files[take]):
			ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				continue
			ResourceLoader.THREAD_LOAD_LOADED:
				var s := ResourceLoader.load_threaded_get(e.files[take]) as AudioStream
				if e.streams[take] == null:
					e.keep(take, s)
		_loading.remove_at(i)
	while _loading.size() < PARALLEL and not _wanted.is_empty():
		var w: Array = _wanted.pop_front()
		var e: Entry = w[0]
		if e.streams[w[1] as int] == null and ResourceLoader.load_threaded_request(e.files[w[1] as int], "AudioStream") == OK:
			_loading.append(w)


func is_idle() -> bool:
	return _wanted.is_empty() and _loading.is_empty()


## Waits for running loads, so that nothing is left behind when the game closes.
func finish() -> void:
	_wanted.clear()
	for l: Array in _loading:
		ResourceLoader.load_threaded_get((l[0] as Entry).files[l[1] as int])
	_loading.clear()
