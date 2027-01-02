## Middle of the screen: crosshair that opens with the real spread, and the answer to a hit (zone and effect).
## The dinosaur gets a loose claw bracket instead of a gun sight.
class_name HudCrosshair
extends HudWidget

const HIT_TIME := 0.45
## zone -> word under the mark; body and limb hits need no word.
const ZONES: Dictionary = {&"head": "Head", &"heart": "Heart", &"armor": "Armour"}

var _spread: float = 1.2
var _gap: float = 14.0
var _aiming: bool = false
var _scoped: bool = false
var _binoculars: bool = false
var _ease: float = 1.0
var _focus: float = 0.0
var _has_focus: bool = false
var _hit: float = 0.0
var _hit_zone: StringName = &"body"
var _hit_down: bool = false
var _armed: bool = false


func _ready() -> void:
	Events.crosshair_spread_changed.connect(func(degrees: float) -> void: _spread = degrees)
	Events.aim_changed.connect(func(aiming: bool, scoped: bool) -> void:
		_aiming = aiming
		_scoped = scoped)
	Events.binoculars_changed.connect(func(active: bool, _zoom: float) -> void: _binoculars = active)
	Events.interaction_focus_changed.connect(func(target: Interactable) -> void: _has_focus = target != null)
	Events.weapon_equipped.connect(func(data: WeaponData, _slot: int) -> void: _armed = data != null)
	Events.hit_confirmed.connect(_on_hit)


func _on_hit(zone: StringName, downed: bool) -> void:
	_hit = 1.0
	_hit_zone = zone
	_hit_down = downed
	UiHaptics.tap()


func _process(delta: float) -> void:
	_hit = maxf(_hit - delta / (HIT_TIME * (2.2 if _hit_down else 1.0)), 0.0)
	var want := 0.0 if _aiming or _binoculars else 1.0
	_ease = move_toward(_ease, want, delta * 6.0)
	_focus = move_toward(_focus, 1.0 if _has_focus else 0.0, delta * 7.0)
	var c := camera()
	if c != null:
		var px := tan(deg_to_rad(maxf(_spread, 0.05))) / tan(deg_to_rad(c.fov) * 0.5) * size.y * 0.5
		_gap = lerpf(_gap, clampf(px, 5.0, 130.0), 1.0 - exp(-18.0 * delta))
	queue_redraw()


func _draw() -> void:
	var c := size * 0.5
	if _ease > 0.01:
		if Game.mode == Game.MODE_DINOSAUR:
			_draw_claws(c, _ease)
		elif _armed:
			_draw_strokes(c, _ease * (1.0 - _focus * 0.75))
		if _focus > 0.01 or not _armed:
			draw_arc(c, 7.0 + _focus * 4.0, 0.0, TAU, 28, Color(Ui.AMBER_LIGHT, 0.9 * _ease), 2.5, true)
	if _hit > 0.0:
		_draw_hit(c)


func _draw_strokes(c: Vector2, alpha: float) -> void:
	var light := Color(Ui.PARCHMENT, 0.92 * alpha)
	var dark := Color(0, 0, 0, 0.45 * alpha)
	var length := 13.0
	for i in 4:
		var d := Vector2.from_angle(i * PI * 0.5)
		var a := c + d * (_gap + 2.0)
		var b := c + d * (_gap + 2.0 + length)
		draw_line(a - d, b + d, dark, 5.0, true)
		draw_line(a, b, light, 2.5, true)
	draw_circle(c, 3.2, dark, true, -1.0, true)
	draw_circle(c, 1.9, light, true, -1.0, true)


## Two opposing claw strokes, thin at the tips.
func _draw_claws(c: Vector2, alpha: float) -> void:
	for side: float in [-1.0, 1.0]:
		for i in 3:
			var points := PackedVector2Array()
			var widths := 3.5 - i * 0.7
			for k in 7:
				var t := k / 6.0
				points.append(c + Vector2(side * (30.0 + i * 10.0 + sin(t * PI) * 7.0), lerpf(-20.0 + i * 5.0, 20.0 - i * 5.0, t)))
			draw_polyline(points, Color(0, 0, 0, 0.35 * alpha), widths + 2.5, true)
			draw_polyline(points, Color(Ui.PARCHMENT, (0.85 - i * 0.25) * alpha), widths, true)


func _draw_hit(c: Vector2) -> void:
	var t := 1.0 - _hit
	var out := ease(t, 0.25)
	var strong := _hit_zone == &"head" or _hit_zone == &"heart"
	var color := Ui.AMBER_LIGHT if strong else (Ui.TEAL_LIGHT if _hit_zone == &"armor" else Ui.PARCHMENT)
	if _hit_down:
		color = Ui.AMBER
	color.a = minf(_hit * 2.4, 1.0)
	var inner := 11.0 + out * (16.0 if _hit_down else 9.0)
	var length := (20.0 if strong or _hit_down else 13.0) * (1.0 - t * 0.4)
	for i in 4:
		var d := Vector2.from_angle(PI * 0.25 + i * PI * 0.5)
		draw_line(c + d * (inner - 1.5), c + d * (inner + length + 1.5), Color(0, 0, 0, 0.5 * color.a), 7.0, true)
		draw_line(c + d * inner, c + d * (inner + length), color, 4.0, true)
	if _hit_down:
		draw_arc(c, 34.0 + out * 30.0, 0.0, TAU, 64, Color(color, color.a * 0.8), 3.0, true)
	if ZONES.has(_hit_zone) and not _hit_down:
		draw_text(Ui.font(&"label"), c + Vector2(-120, 78), tr(ZONES[_hit_zone]).to_upper(), 22, color, HORIZONTAL_ALIGNMENT_CENTER, 240)
