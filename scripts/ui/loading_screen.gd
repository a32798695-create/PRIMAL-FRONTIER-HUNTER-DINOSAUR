## Curtain between menu and game: a walk through the painted forest, tracks that fill with the real progress, and advice.
## The Router calls set_mode() and set_progress().
class_name LoadingScreen
extends Control

const PRINTS := 17
const TIP_SECONDS := 7.0
const TIPS: Dictionary = {
	&"hunter": [
		"Scent travels with the wind. The feather on the small map shows where it blows; come from the other side.",
		"A crouching hunter in ferns is hard to see. The eye beside your health shows how well you are hidden.",
		"Deep fresh tracks belong to a heavy or a wounded animal. Mud keeps them longest.",
		"A shot to the heart or head pays more, and the herd has less time to be alarmed.",
		"Every hunt of the same species pays a little less. Other species bring the value back.",
		"Herds drink in the morning and in the evening. Find the gravel bars of the river before they do.",
		"Sleeping animals count as research trophies and pay extra. The tranquilizer rifle is almost silent.",
		"Armour stops light bullets. Aim behind the shoulder, or bring more penetration.",
		"Rain hides your footsteps and washes old tracks away.",
		"Hold your breath while looking through a scope and the sight comes to rest.",
		"Without a licence a territory pays only 40 % of a trophy. Levels bring licences.",
		"Birds fall silent before something large arrives.",
	],
	&"dinosaur": [
		"A roar is not only noise. It marks territory, scatters patrols and calls rivals.",
		"Hunger, thirst and rest decide how strong you are. Nobody hunts well on an empty stomach.",
		"The sense of smell shows trails, food and enemies through leaves.",
		"Hunters fear what they cannot see. Attack from the ferns and they shoot late.",
		"Every dinosaur grows through five stages. Old friends stay worth playing.",
		"Water hides your scent and feeds you, if you can swim.",
		"Big animals break small trees. Small animals pass between them.",
		"Your nest heals you. Rivals know where it is.",
	],
}

var _backdrop: ForestBackdrop
var _trail: Control
var _label: Label
var _percent: Label
var _caption: Label
var _title: Label
var _tip: Label
var _tips: Array = []
var _tip_index: int = 0
var _tip_wait: float = TIP_SECONDS
var _ratio: float = 0.0
var _shown: float = 0.0
var _mode: StringName = &"hunter"


func _init() -> void:
	theme = load("res://assets/ui/theme.tres")
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_backdrop = ForestBackdrop.new()
	_backdrop.walk_speed = 0.05
	add_child(Ui.full_rect(_backdrop))
	var shade := TextureRect.new()
	var g := Gradient.new()
	g.colors = [Color(Ui.INK, 0.25), Color(Ui.INK, 0.0), Color(Ui.INK, 0.92)]
	g.offsets = [0.0, 0.35, 0.92]
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill_to = Vector2(0, 1)
	shade.texture = t
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	add_child(Ui.full_rect(shade))
	var safe := UiSafeArea.make(Vector4(84, 64, 84, 56))
	add_child(safe)
	var column := Ui.vbox(6)
	safe.add_child(column)
	_caption = Ui.label("", &"Caption", Ui.AMBER)
	_title = Ui.label("", &"Hero")
	column.add_child(_caption)
	column.add_child(_title)
	column.add_child(Ui.spacer())
	var tip_row := Ui.hbox(18)
	tip_row.add_child(Ui.icon_rect(&"info", 38, Ui.AMBER))
	_tip = Ui.paragraph("", &"Body")
	_tip.custom_minimum_size = Vector2(1180, 76)
	_tip.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_tip.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	tip_row.add_child(_tip)
	column.add_child(tip_row)
	_trail = Control.new()
	_trail.custom_minimum_size = Vector2(0, 112)
	_trail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_trail.draw.connect(_draw_trail)
	column.add_child(_trail)
	var foot := Ui.hbox(20)
	_label = Ui.label("", &"Caption")
	foot.add_child(_label)
	foot.add_child(Ui.spacer())
	_percent = Ui.label("0 %", &"NumberSmall", Ui.AMBER_LIGHT)
	foot.add_child(_percent)
	column.add_child(foot)
	set_mode(_mode)


func set_mode(mode: StringName) -> void:
	_mode = mode if TIPS.has(mode) else &"hunter"
	if _backdrop == null:
		return
	_backdrop.mood = &"ember" if _mode == &"dinosaur" else &"dawn"
	_caption.text = "Hunter mode" if _mode == &"hunter" else "Dinosaur mode"
	_title.text = "Into the forest" if _mode == &"hunter" else "The forest wakes"
	_tips = (TIPS[_mode] as Array).duplicate()
	_tips.shuffle()
	_tip.text = _tips[0]


func set_progress(ratio: float, label: String) -> void:
	_ratio = maxf(_ratio, clampf(ratio, 0.0, 1.0))
	if label != "" and _label != null:
		_label.text = label


func _process(delta: float) -> void:
	# The bar never jumps: a long loading step is followed at a walking pace.
	_shown = move_toward(_shown, _ratio, delta * maxf(0.35, (_ratio - _shown) * 2.5))
	_percent.text = "%d %%" % roundi(_shown * 100.0)
	_tip_wait -= delta
	if _tip_wait <= 0.0:
		_tip_wait = TIP_SECONDS
		_next_tip()
	_trail.queue_redraw()


func _next_tip() -> void:
	_tip_index = (_tip_index + 1) % _tips.size()
	var tw := create_tween()
	tw.tween_property(_tip, "modulate:a", 0.0, 0.2)
	tw.tween_callback(func() -> void: _tip.text = _tips[_tip_index])
	tw.tween_property(_tip, "modulate:a", 1.0, 0.3)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_accept") or (event is InputEventScreenTouch and event.is_pressed()):
		_tip_wait = minf(_tip_wait, 0.0)


func _draw_trail() -> void:
	var print_icon := Ui.icon(&"track")
	var w := _trail.size.x
	var line := PackedVector2Array()
	for i in 49:
		var t := i / 48.0
		line.append(Vector2(t * w, _path(t)))
	_trail.draw_polyline(line, Color(Ui.PARCHMENT, 0.10), 1.5, true)
	for i in PRINTS:
		var t := (i + 0.5) / PRINTS
		var p := Vector2(t * w, _path(t) + (13.0 if i % 2 == 0 else -13.0))
		var lit := clampf(_shown * PRINTS - i, 0.0, 1.0)
		var s := 46.0 * (1.0 + 0.22 * sin(lit * PI))
		var ahead := _path(t + 0.02) - _path(t)
		_trail.draw_set_transform(p, PI * 0.5 + atan2(ahead, w * 0.02) + (0.16 if i % 2 == 0 else -0.16))
		_trail.draw_texture_rect(print_icon, Rect2(Vector2(-s, -s) * 0.5, Vector2(s, s)), false, Color(Ui.PARCHMENT, 0.16).lerp(Ui.AMBER_LIGHT, lit))
	_trail.draw_set_transform(Vector2.ZERO)


func _path(t: float) -> float:
	return 58.0 + sin(t * 5.2 + 0.6) * 15.0
