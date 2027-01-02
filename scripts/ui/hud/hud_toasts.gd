## Short messages under the compass. At most three at a time, the rest waits; equal texts are not repeated.
class_name HudToasts
extends HudWidget

const MAX_VISIBLE := 3
const ROW := 54.0
const COLORS: Dictionary = {&"info": Ui.TEAL_LIGHT, &"reward": Ui.AMBER_LIGHT, &"warning": Ui.RED_LIGHT, &"discovery": Ui.TEAL_LIGHT, &"level": Ui.AMBER_LIGHT}
const ICONS: Dictionary = {&"info": &"info", &"reward": &"coin", &"warning": &"warning", &"discovery": &"territory", &"level": &"level"}

## {text, kind, icon, age, life, y}
var _rows: Array[Dictionary] = []
var _waiting: Array[Dictionary] = []


func _init() -> void:
	super()
	custom_minimum_size = Vector2(680, 166)


func _ready() -> void:
	set_process(false)
	Events.toast.connect(push)


func push(text: String, kind: StringName = &"info", icon: StringName = &"") -> void:
	if text == "":
		return
	for list: Array[Dictionary] in [_rows, _waiting]:
		for r: Dictionary in list:
			if r["text"] == text:
				r["age"] = minf(r["age"], 0.3)
				return
	_waiting.append({"text": text, "kind": kind, "icon": icon if icon != &"" else ICONS.get(kind, &"info"), "age": 0.0, "life": 2.6 + text.length() * 0.035, "y": 0.0})
	if _waiting.size() > 8:
		_waiting.pop_front()
	set_process(true)


func _process(delta: float) -> void:
	while _rows.size() < MAX_VISIBLE and not _waiting.is_empty():
		var r: Dictionary = _waiting.pop_front()
		r["y"] = _rows.size() * ROW
		_rows.append(r)
		if r["kind"] != &"reward":
			Audio.play_ui(&"ui.toast")
	for i in range(_rows.size() - 1, -1, -1):
		var r := _rows[i]
		r["age"] = float(r["age"]) + delta
		if float(r["age"]) > float(r["life"]):
			_rows.remove_at(i)
	for i in _rows.size():
		_rows[i]["y"] = lerpf(_rows[i]["y"], i * ROW, 1.0 - exp(-12.0 * delta))
	if _rows.is_empty() and _waiting.is_empty():
		set_process(false)
	queue_redraw()


func _draw() -> void:
	var f := Ui.font(&"text_strong")
	for r: Dictionary in _rows:
		var age: float = r["age"]
		var into := clampf(age / 0.22, 0.0, 1.0)
		var alpha := into * clampf((float(r["life"]) - age) / 0.35, 0.0, 1.0)
		var y := float(r["y"]) + (1.0 - ease(into, 0.3)) * -16.0
		var text := tr(r["text"])
		var fs := Ui.fit(f, text, 26, 580.0, 17)
		var w := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var color: Color = COLORS.get(r["kind"], Ui.TEAL_LIGHT)
		var x := (size.x - w - 46.0) * 0.5
		var mid := size.x * 0.5
		var half := w * 0.5 + 110.0
		var band := Color(Ui.INK, 0.66 * alpha)
		var none := Color(Ui.INK, 0.0)
		draw_polygon(PackedVector2Array([Vector2(mid - half, y), Vector2(mid, y), Vector2(mid + half, y), Vector2(mid + half, y + 46), Vector2(mid, y + 46), Vector2(mid - half, y + 46)]),
				PackedColorArray([none, band, none, none, band, none]))
		draw_polyline_colors(PackedVector2Array([Vector2(mid - half * 0.8, y + 46), Vector2(mid, y + 46), Vector2(mid + half * 0.8, y + 46)]), PackedColorArray([Color(color, 0), Color(color, 0.7 * alpha), Color(color, 0)]), 2.0)
		var t := Ui.icon(r["icon"])
		if t != null:
			draw_texture_rect(t, Rect2(x, y + 8, 30, 30), false, Color(color, alpha))
		draw_text(f, Vector2(x + 44, y + 32), text, fs, Color(Ui.PARCHMENT, alpha))
