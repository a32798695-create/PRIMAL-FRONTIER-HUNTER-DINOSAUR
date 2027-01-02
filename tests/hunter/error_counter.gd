## Counts engine and script errors, so that a test which dies halfway cannot pass.
class_name ErrorCounter
extends Logger

var messages: PackedStringArray = []


func _log_error(_function: String, file: String, line: int, code: String, rationale: String, _editor_notify: bool, error_type: int,
		_script_backtraces: Array[ScriptBacktrace]) -> void:
	if error_type == ERROR_TYPE_WARNING:
		return
	messages.append("%s (%s:%d)" % [rationale if rationale != "" else code, file.get_file(), line])
