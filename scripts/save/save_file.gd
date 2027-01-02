## Text format of the save: one line with version and checksum, then the sections as JSON.
class_name SaveFile
extends RefCounted

## Raise it when a section changes its meaning and add a step to _migrate().
const VERSION := 1
const MAGIC := "PRIMAL-FRONTIER-SAVE"


static func encode(data: Dictionary) -> String:
	var body := JSON.stringify(data, "\t", true, true)
	return "%s %d %s\n%s" % [MAGIC, int(data.get("version", VERSION)), body.sha256_text(), body]


## {data: Dictionary (empty when unreadable), intact: bool}
static func decode(text: String) -> Dictionary:
	if not text.begins_with(MAGIC):
		# Plain JSON from before the checksum existed.
		var old := _parse(text)
		return {"data": _migrate(old), "intact": not old.is_empty()}
	var end := text.find("\n")
	var head := text.left(end).split(" ")
	var body := text.substr(end + 1)
	var data := _parse(body)
	return {"data": _migrate(data), "intact": not data.is_empty() and head.size() == 3 and head[2] == body.sha256_text()}


static func _parse(text: String) -> Dictionary:
	var json := JSON.new()
	if text.strip_edges() == "" or json.parse(text) != OK or not json.data is Dictionary:
		return {}
	var data: Dictionary = json.data
	return data if data.get("sections") is Dictionary else {}


## Brings older saves up to date, one version at a time.
static func _migrate(data: Dictionary) -> Dictionary:
	if data.is_empty():
		return data
	var version := int(data.get("version", 1))
	while version < VERSION:
		match version:
			_:
				pass
		version += 1
	data["version"] = maxi(version, int(data.get("version", 1)))
	return data
