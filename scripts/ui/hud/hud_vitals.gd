## Health and stamina of the hunter and how well he can be seen. Full bars step back so that the forest stays free.
class_name HudVitals
extends HudWidget

var _health: float = 1.0
var _health_text: String = ""
## Trails behind the health so that the size of a hit can be read.
var _ghost: float = 1.0
var _stamina: float = 1.0
var _exposure: float = 0.0
var _shown_exposure: float = 0.0
var _crouched: bool = false
var _calm: float = 0.0
var _flash: float = 0.0


func _init() -> void:
	super()
	custom_minimum_size = Vector2(600, 100)


func _ready() -> void:
	Events.player_health_changed.connect(func(current: float, maximum: float) -> void:
		var ratio := clampf(current / maxf(maximum, 1.0), 0.0, 1.0)
		if ratio < _health:
			_flash = 1.0
		_health = ratio
		_health_text = str(ceili(current)))
	Events.player_stamina_changed.connect(func(current: float, maximum: float) -> void: _stamina = clampf(current / maxf(maximum, 1.0), 0.0, 1.0))
	Events.player_exposure_changed.connect(func(e: float) -> void: _exposure = clampf(e, 0.0, 1.0))
	Events.stance_changed.connect(func(c: bool) -> void: _crouched = c)


func _process(delta: float) -> void:
	_ghost = maxf(move_toward(_ghost, _health, delta * 0.45), _health)
	_flash = maxf(_flash - delta * 2.5, 0.0)
	_shown_exposure = lerpf(_shown_exposure, _exposure, 1.0 - exp(-6.0 * delta))
	var quiet := _health > 0.995 and _stamina > 0.995
	_calm = move_toward(_calm, 1.0 if quiet else 0.0, delta * (0.5 if quiet else 4.0))
	queue_redraw()


func _draw() -> void:
	var alpha := 1.0 - _calm * 0.55
	var left := 108.0
	var w := size.x - left - 62.0
	var low := _health < 0.3
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.008) if low else 0.0
	_draw_eye(Vector2(46, 50), 1.0 - _calm * 0.25)
	var icon := Ui.icon(&"health")
	draw_texture_rect(icon, Rect2(left - 4, 30, 28, 28), false, Color(Ui.RED_LIGHT if low else Ui.PARCHMENT, alpha))
	var bar := Rect2(left + 34, 36, w - 34, 16)
	UiKitDraw.gauge(self, bar.grow(2.0), 1.0, Color(0, 0, 0, 0.42 * alpha), Color.TRANSPARENT, 8.0)
	UiKitDraw.gauge(self, bar, _ghost, Color(Ui.RED, 0.75 * alpha), Color(Ui.PARCHMENT, 0.13 * alpha), 7.0)
	var body := (Ui.RED_LIGHT if low else Ui.PARCHMENT).lerp(Color.WHITE, maxf(_flash, pulse * 0.5))
	UiKitDraw.gauge(self, bar, _health, Color(body, alpha), Color.TRANSPARENT, 7.0)
	draw_text(Ui.font(&"number"), Vector2(bar.end.x + 12, 54), _health_text, 27, Color(body, alpha))
	var thin := Rect2(left + 34, 62, w - 34, 7)
	var tired := _stamina < 0.2
	UiKitDraw.gauge(self, thin, _stamina, Color(Ui.RED_LIGHT if tired else Ui.AMBER, alpha), Color(0, 0, 0, 0.4 * alpha), 3.0)
	if _stamina < 0.995:
		draw_texture_rect(Ui.icon(&"stamina"), Rect2(left, 56, 20, 20), false, Color(Ui.AMBER, alpha))


## Eye that opens with the exposure: closed in cover, wide open in plain sight.
func _draw_eye(c: Vector2, alpha: float) -> void:
	var open := _shown_exposure
	var color := Ui.TEAL_LIGHT.lerp(Ui.AMBER_LIGHT, smoothstep(0.25, 0.6, open)).lerp(Ui.RED_LIGHT, smoothstep(0.7, 1.0, open))
	draw_circle(c, 40, Color(Ui.INK, 0.45 * alpha), true, -1.0, true)
	draw_arc(c, 38, 0.0, TAU, 64, Color(Ui.PARCHMENT, 0.20 * alpha), 2.0, true)
	draw_arc(c, 38, -PI * 0.5, -PI * 0.5 + TAU * open, 64, Color(color, alpha), 4.0, true)
	var lift := lerpf(1.5, 12.0, open)
	var upper := PackedVector2Array()
	var lower := PackedVector2Array()
	for i in 17:
		var t := i / 16.0
		var x := lerpf(-21.0, 21.0, t)
		var y := sin(t * PI) * lift
		upper.append(c + Vector2(x, -y))
		lower.append(c + Vector2(x, y * 0.85))
	draw_polyline(upper, Color(color, alpha), 3.0, true)
	draw_polyline(lower, Color(color, alpha), 3.0, true)
	if open > 0.12:
		draw_circle(c, minf(lift * 0.78, 7.5), Color(color, alpha), true, -1.0, true)
	if _crouched:
		draw_texture_rect(Ui.icon(&"crouch"), Rect2(c + Vector2(18, 14), Vector2(26, 26)), false, Color(Ui.PARCHMENT, 0.85 * alpha))
