## What the body feels: where a blow came from, little health left, water over the eyes, the sense of smell, blacking out.
class_name HudBody
extends HudWidget

const SHADER := preload("res://assets/shaders/ui/vitals_overlay.gdshader")
const BLOW_TIME := 1.6
const CAUSES: Dictionary = {
	&"dinosaur": "Brought down by a dinosaur", &"fall": "A fall from too great a height", &"drown": "The water was deeper than it looked",
	&"hunter": "Brought down by hunters"}

var _veil: ColorRect
var _material: ShaderMaterial = ShaderMaterial.new()
## {bearing, strength, left}
var _blows: Array[Dictionary] = []
var _hurt: float = 0.0
var _low: float = 0.0
var _low_wanted: float = 0.0
var _water: float = 0.0
var _under: bool = false
var _water_wait: float = 0.0
var _scent: float = 0.0
var _scent_on: bool = false
var _dark: float = 0.0
var _dead: bool = false
var _cause: String = ""


func _ready() -> void:
	_material.shader = SHADER
	_material.set_shader_parameter(&"grain_texture", load("res://assets/ui/textures/grain.png"))
	_veil = ColorRect.new()
	_veil.material = _material
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.show_behind_parent = true
	_veil.hide()
	add_child(Ui.full_rect(_veil))
	resized.connect(func() -> void: _material.set_shader_parameter(&"aspect", size.x / maxf(size.y, 1.0)))
	Events.player_damaged.connect(_on_damaged)
	Events.player_health_changed.connect(func(current: float, maximum: float) -> void:
		_low_wanted = smoothstep(0.35, 0.08, current / maxf(maximum, 1.0)) if current > 0.0 else 0.0)
	Events.dino_sense_changed.connect(func(on: bool) -> void: _scent_on = on)
	Events.player_died.connect(func(_p: Node3D, cause: StringName) -> void:
		_dead = true
		_cause = CAUSES.get(cause, "Everything goes dark"))
	Events.player_respawned.connect(func(_p: Node3D) -> void: _dead = false)


func _on_damaged(amount: float, direction: Vector3) -> void:
	_hurt = clampf(_hurt + 0.25 + amount / 45.0, 0.0, 1.0)
	UiHaptics.heavy()
	if Vector2(direction.x, direction.z).length() < 0.01:
		return
	_blows.append({"bearing": atan2(direction.x, -direction.z), "strength": clampf(amount / 40.0, 0.35, 1.0), "left": 1.0})
	if _blows.size() > 6:
		_blows.pop_front()


func _process(delta: float) -> void:
	_hurt = maxf(_hurt - delta * 1.1, 0.0)
	_low = move_toward(_low, _low_wanted, delta)
	_scent = move_toward(_scent, 1.0 if _scent_on else 0.0, delta * 3.0)
	_dark = move_toward(_dark, 1.0 if _dead else 0.0, delta * (0.9 if _dead else 0.7))
	_water_wait -= delta
	if _water_wait <= 0.0:
		_water_wait = 0.1
		var c := camera()
		_under = c != null and WorldInfo.has_world() and WorldInfo.water_height(c.global_position.x, c.global_position.z) > c.global_position.y + 0.02
	_water = move_toward(_water, 1.0 if _under else 0.0, delta * 5.0)
	_veil.visible = maxf(maxf(maxf(_hurt, _low), maxf(_water, _scent)), _dark) > 0.004
	if _veil.visible:
		_material.set_shader_parameter(&"hurt", _hurt)
		_material.set_shader_parameter(&"low", _low)
		_material.set_shader_parameter(&"water", _water)
		_material.set_shader_parameter(&"scent", _scent)
		_material.set_shader_parameter(&"dark", ease(_dark, 0.6))
	for b: Dictionary in _blows:
		b["left"] = float(b["left"]) - delta / BLOW_TIME
	while not _blows.is_empty() and float(_blows[0]["left"]) <= 0.0:
		_blows.pop_front()
	queue_redraw()


func _draw() -> void:
	var c := size * 0.5
	var view := heading()
	for b: Dictionary in _blows:
		var left: float = b["left"]
		if left <= 0.0:
			continue
		var at := float(b["bearing"]) - view - PI * 0.5
		var half := 0.22 + 0.20 * float(b["strength"])
		var r := 236.0 + (1.0 - left) * 14.0
		var outer := PackedVector2Array()
		# A sickle: thick in the middle, sharp at both ends.
		for i in 21:
			var t := i / 20.0
			outer.append(c + Vector2.from_angle(at + lerpf(-half, half, t)) * (r + sin(t * PI) * (12.0 + 16.0 * float(b["strength"]))))
		for i in 21:
			outer.append(c + Vector2.from_angle(at + lerpf(half, -half, i / 20.0)) * r)
		draw_colored_polygon(outer, Color(Ui.RED_LIGHT, minf(left * 1.6, 0.9)))
	if _dark > 0.35:
		var a := smoothstep(0.35, 0.9, _dark)
		draw_string(Ui.font(&"display"), c + Vector2(-700, -10), tr("You lose consciousness").to_upper(), HORIZONTAL_ALIGNMENT_CENTER, 1400, 76, Color(Ui.PARCHMENT, a))
		draw_string(Ui.font(&"text"), c + Vector2(-700, 48), tr(_cause), HORIZONTAL_ALIGNMENT_CENTER, 1400, 30, Color(Ui.AMBER_LIGHT, a))
		var hint := "You wake up in the nearest camp. A small fee is kept from the coins of this trip." if Game.mode != Game.MODE_DINOSAUR else "You recover in your nest."
		draw_string(Ui.font(&"text"), c + Vector2(-700, 96), tr(hint), HORIZONTAL_ALIGNMENT_CENTER, 1400, 27, Color(Ui.PARCHMENT_DIM, a))
