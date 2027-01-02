## Weapon in hand: name, rounds in the magazine and in reserve, carrying slots, reload progress.
class_name HudWeapon
extends HudWidget

var _data: WeaponData
var _slot: int = 0
var _in_magazine: int = 0
var _reserve: int = 0
var _reload: float = -1.0
var _reload_time: float = 1.0
var _kick: float = 0.0


func _init() -> void:
	super()
	custom_minimum_size = Vector2(276, 98)


func _ready() -> void:
	set_process(false)
	Events.weapon_equipped.connect(func(data: WeaponData, slot: int) -> void:
		_data = data
		_slot = slot
		_reload = -1.0
		queue_redraw())
	Events.ammo_changed.connect(func(mag: int, reserve: int) -> void:
		if mag < _in_magazine:
			_kick = 1.0
			set_process(true)
		_in_magazine = mag
		_reserve = reserve
		queue_redraw())
	Events.reload_started.connect(func(duration: float) -> void:
		_reload = 0.0
		_reload_time = maxf(duration, 0.05)
		set_process(true))
	Events.reload_finished.connect(func() -> void:
		_reload = -1.0
		queue_redraw())
	Events.weapon_selected.connect(func(_s: int, _w: StringName) -> void: queue_redraw())


func _process(delta: float) -> void:
	_kick = maxf(_kick - delta * 6.0, 0.0)
	if _reload >= 0.0:
		_reload += delta / _reload_time
		if _reload > 1.0:
			_reload = -1.0
	if _kick <= 0.0 and _reload < 0.0:
		set_process(false)
	queue_redraw()


func _draw() -> void:
	if _data == null:
		return
	draw_plate(Rect2(0, 0, size.x, size.y), 0.0, 0.58)
	draw_rect(Rect2(size.x - 4, 0, 4, size.y), Color(Ui.AMBER, 0.9))
	var right := size.x - 18.0
	var f := Ui.font(&"label")
	var caption := tr(_data.display_name).to_upper()
	draw_text(f, Vector2(0, 26), caption, Ui.fit(f, caption, 22, right, 14), Ui.PARCHMENT_DIM, HORIZONTAL_ALIGNMENT_RIGHT, right)
	var n := Ui.font(&"number")
	var reserve := " / %d" % _reserve
	var small := n.get_string_size(reserve, HORIZONTAL_ALIGNMENT_LEFT, -1, 30).x
	draw_text(n, Vector2(0, 74), reserve, 30, Ui.PARCHMENT_DIM, HORIZONTAL_ALIGNMENT_RIGHT, right)
	var empty := _in_magazine == 0
	var low := _in_magazine <= maxi(1, int(_data.magazine_size * 0.25)) and _data.magazine_size > 2
	var color := Ui.RED_LIGHT if empty else (Ui.AMBER_LIGHT if low else Ui.PARCHMENT)
	draw_text(n, Vector2(0, 74 + _kick * 3.0), str(_in_magazine), 52, color, HORIZONTAL_ALIGNMENT_RIGHT, right - small)
	var icon := Ui.icon(&"ammo" if not _data.is_tranquilizer() else &"tranquilizer")
	if icon != null:
		draw_texture_rect(icon, Rect2(right - 190, 44, 30, 30), false, Color(Ui.AMBER, 0.9))
	# Slots: filled, active, empty.
	for i in Profile.WEAPON_SLOTS:
		var r := Rect2(right - 3 * 30 + i * 30 + 4, 86, 24, 5)
		var held := Profile.equipped_weapons[i] != &""
		draw_rect(r, Ui.AMBER if i == _slot else Color(Ui.PARCHMENT, 0.42 if held else 0.14))
	if _reload >= 0.0:
		var bar := Rect2(0, 84, right - 100, 7)
		UiKitDraw.gauge(self, bar, _reload, Ui.AMBER_LIGHT, Color(0, 0, 0, 0.5), 3.0)
