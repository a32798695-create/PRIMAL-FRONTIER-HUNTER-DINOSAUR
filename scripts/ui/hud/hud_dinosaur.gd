## Lower edge of the DINOSAUR HUD: life, hunger, thirst and energy on torn hide, abilities with their cooldowns on the
## right when no touch buttons show them, and the life of the animal or person in front.
class_name HudDinosaur
extends HudWidget

const NEEDS: Array = [[&"food", "Hunger"], [&"water", "Thirst"], [&"rest", "Energy"]]
const SLOT_ACTIONS: Array[StringName] = [&"dino_attack", &"dino_ability_1", &"dino_ability_2", &"dino_roar"]
const TARGET_RANGE := 34.0

var _life: float = 1.0
var _life_ghost: float = 1.0
var _life_text: String = ""
var _stamina: float = 1.0
var _needs: PackedFloat32Array = [1.0, 1.0, 1.0]
var _needs_shown: PackedFloat32Array = [1.0, 1.0, 1.0]
## slot -> [remaining, total]
var _cooldowns: Array = [[0.0, 1.0], [0.0, 1.0], [0.0, 1.0], [0.0, 1.0]]
var _ready_flash: PackedFloat32Array = [0.0, 0.0, 0.0, 0.0]
var _icons: Array[StringName] = [&"bite", &"ability", &"ability", &"roar"]
var _target: Node3D
var _target_life: float = 1.0
var _target_ghost: float = 1.0
var _target_alpha: float = 0.0
var _wait: float = 0.0


func _ready() -> void:
	Events.player_health_changed.connect(func(current: float, maximum: float) -> void:
		_life = clampf(current / maxf(maximum, 1.0), 0.0, 1.0)
		_life_text = Ui.number(ceili(current)))
	Events.player_stamina_changed.connect(func(current: float, maximum: float) -> void: _stamina = clampf(current / maxf(maximum, 1.0), 0.0, 1.0))
	Events.dino_needs_changed.connect(func(hunger: float, thirst: float, energy: float) -> void: _needs = [hunger, thirst, energy])
	Events.ability_cooldown.connect(_on_cooldown)
	Events.hit_confirmed.connect(func(_z: StringName, _d: bool) -> void: _wait = 0.0)
	var data := Db.dinosaur(Profile.selected_dinosaur)
	if data == null:
		data = Db.dinosaur(Profile.STARTER_DINOSAUR)
	if data != null:
		_icons[1] = StringName("ability_" + data.ability_1)
		_icons[2] = StringName("ability_" + data.ability_2)


func _on_cooldown(slot: int, remaining: float, total: float) -> void:
	if slot >= 0 and slot < 4:
		_cooldowns[slot] = [remaining, maxf(total, 0.01)]


func _process(delta: float) -> void:
	_life_ghost = maxf(move_toward(_life_ghost, _life, delta * 0.4), _life)
	for i in 3:
		_needs_shown[i] = lerpf(_needs_shown[i], _needs[i], 1.0 - exp(-4.0 * delta))
	for i in 4:
		var c: Array = _cooldowns[i]
		if float(c[0]) > 0.0:
			c[0] = float(c[0]) - delta
			if float(c[0]) <= 0.0:
				c[0] = 0.0
				if float(c[1]) > 1.5:
					_ready_flash[i] = 1.0
		_ready_flash[i] = maxf(_ready_flash[i] - delta * 1.8, 0.0)
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.2
		_find_target()
	if is_instance_valid(_target):
		_target_life = _life_of(_target)
	_target_ghost = maxf(move_toward(_target_ghost, _target_life, delta * 0.5), _target_life)
	_target_alpha = move_toward(_target_alpha, 1.0 if is_instance_valid(_target) else 0.0, delta * 4.0)
	queue_redraw()


func _life_of(node: Node3D) -> float:
	var health: Variant = node.get(&"health")
	var maximum: Variant = node.get(&"max_health")
	var data := node.get(&"data") as DinosaurData
	if maximum == null and data != null:
		maximum = data.max_health
	if health == null or maximum == null:
		return 1.0
	return clampf(float(health) / maxf(float(maximum), 1.0), 0.0, 1.0)


## The living thing nearest to the middle of the view, close enough to matter.
func _find_target() -> void:
	var c := camera()
	if c == null or not Game.has_player():
		_target = null
		return
	var from := Game.player_position()
	var forward := -c.global_basis.z
	forward.y = 0.0
	forward = forward.normalized()
	var best: Node3D = null
	var best_score := 0.62
	for group: StringName in [&"dinosaurs", &"npcs"]:
		for node in get_tree().get_nodes_in_group(group):
			var n := node as Node3D
			if n == null or n == Game.player or (n.has_method(&"is_alive") and not bool(n.call(&"is_alive"))):
				continue
			var to := n.global_position - from
			to.y = 0.0
			var d := to.length()
			if d > TARGET_RANGE or d < 0.1:
				continue
			var score := forward.dot(to / d) - d / TARGET_RANGE * 0.25
			if score > best_score:
				best_score = score
				best = n
	if best != _target:
		_target = best
		if best != null:
			_target_life = _life_of(best)
			_target_ghost = _target_life


func _draw() -> void:
	_draw_body(Vector2(size.x * 0.5, size.y - 118.0))
	if not Game.is_touch():
		_draw_abilities()
	if _target_alpha > 0.0 and is_instance_valid(_target):
		_draw_target(Vector2(size.x * 0.5, 132.0))


func _draw_body(at: Vector2) -> void:
	var w := 640.0
	var r := Rect2(at.x - w * 0.5, at.y, w, 102)
	UiKitDraw.torn_plate(self, r, 31, Color(0.075, 0.055, 0.04, 0.78), Color(0.03, 0.025, 0.02, 0.86), Color(Ui.AMBER, 0.28), 1.5, 7.0)
	var low := _life < 0.3
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() * 0.008) if low else 0.0
	var life_color := (Ui.RED_LIGHT if low else Color(0.80, 0.42, 0.24)).lerp(Color.WHITE, pulse * 0.35)
	var bar := Rect2(r.position.x + 64, r.position.y + 17, w - 164, 20)
	draw_texture_rect(Ui.icon(&"health"), Rect2(r.position.x + 24, r.position.y + 12, 30, 30), false, life_color)
	_claw_bar(bar, _life_ghost, Color(Ui.PARCHMENT, 0.5), 5)
	_claw_bar(bar, _life, life_color, 5, false)
	draw_text(Ui.font(&"number"), Vector2(bar.end.x + 14, bar.end.y + 1), _life_text, 28, Ui.PARCHMENT)
	# Needs: three short marks; what is missing glows.
	var step := (w - 48.0) / 4.0
	for i in 4:
		var x := r.position.x + 26 + i * step
		var value := _needs_shown[i] if i < 3 else _stamina
		var urgent := value < 0.25
		var color := Ui.RED_LIGHT if urgent else (Ui.AMBER if value < 0.5 else Ui.PARCHMENT)
		if urgent:
			color = color.lerp(Color.WHITE, 0.25 + 0.25 * sin(Time.get_ticks_msec() * 0.006 + i))
		draw_texture_rect(Ui.icon(NEEDS[i][0] if i < 3 else &"stamina"), Rect2(x, r.position.y + 53, 30, 30), false, color)
		_claw_bar(Rect2(x + 38, r.position.y + 63, step - 60, 11), value, color, 11 + i)


## Gauge with a ragged upper edge, like a scratch in hide.
func _claw_bar(r: Rect2, ratio: float, color: Color, seed_value: int, back: bool = true) -> void:
	if back:
		_scratch(r, 1.0, Color(0, 0, 0, 0.5), seed_value)
	_scratch(r, ratio, color, seed_value)


func _scratch(r: Rect2, ratio: float, color: Color, seed_value: int) -> void:
	if ratio <= 0.004:
		return
	var w := r.size.x * clampf(ratio, 0.0, 1.0)
	var count := maxi(int(w / 14.0), 1)
	var points := PackedVector2Array()
	for i in count + 1:
		var x := minf(i * 14.0, w) if i < count else w
		var n := fposmod(sin(float(i * 37 + seed_value * 91)) * 43758.5453, 1.0)
		points.append(r.position + Vector2(x + r.size.y * 0.35, n * r.size.y * 0.30 + (r.size.y * 0.12 if i % 2 == 0 else 0.0)))
	for i in range(count, -1, -1):
		var x := minf(i * 14.0, w) if i < count else w
		var n := fposmod(sin(float(i * 53 + seed_value * 17)) * 24634.6345, 1.0)
		points.append(r.position + Vector2(x, r.size.y - n * r.size.y * 0.22))
	draw_colored_polygon(points, color)


func _draw_abilities() -> void:
	var base := Vector2(size.x - 92.0, size.y - 104.0)
	for i in 4:
		var c := base - Vector2((3 - i) * 118.0, 0)
		var cooling: float = _cooldowns[i][0]
		var ratio := clampf(cooling / float(_cooldowns[i][1]), 0.0, 1.0)
		var r := 46.0 + _ready_flash[i] * 5.0
		UiKitDraw.torn_plate(self, Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0), 60 + i, Color(0.085, 0.06, 0.04, 0.84), Color(0.03, 0.025, 0.02, 0.9), Color(Ui.AMBER, 0.35 + _ready_flash[i] * 0.6), 2.0, 6.0)
		var t := Ui.icon(_icons[i])
		if t != null:
			draw_texture_rect(t, Rect2(c - Vector2(29, 29), Vector2(58, 58)), false, Color(Ui.AMBER_LIGHT if cooling <= 0.0 else Ui.PARCHMENT, 1.0 if cooling <= 0.0 else 0.28))
		if cooling > 0.0:
			draw_arc(c, 40.0, -PI * 0.5, -PI * 0.5 + TAU * (1.0 - ratio), 48, Ui.AMBER, 5.0, true)
			if cooling >= 1.0:
				draw_text(Ui.font(&"number"), c + Vector2(-40, 12), str(ceili(cooling)), 34, Ui.PARCHMENT, HORIZONTAL_ALIGNMENT_CENTER, 80)
		var hint := UiInput.hint(SLOT_ACTIONS[i])
		if hint != "":
			draw_text(Ui.font(&"label"), c + Vector2(-50, 76), hint, 22, Ui.PARCHMENT_DIM, HORIZONTAL_ALIGNMENT_CENTER, 100)


func _draw_target(at: Vector2) -> void:
	var a := _target_alpha
	var data := _target.get(&"data") as DinosaurData
	var caption := tr(data.display_name) if data != null else tr("Hunter")
	var r := Rect2(at.x - 210, at.y, 420, 64)
	UiKitDraw.torn_plate(self, r, 77, Color(0.075, 0.05, 0.04, 0.68 * a), Color(0.03, 0.02, 0.02, 0.76 * a), Color(Ui.RED_LIGHT, 0.3 * a), 1.5, 6.0)
	draw_text(Ui.font(&"label"), Vector2(r.position.x, r.position.y + 29), caption.to_upper(), 24, Color(Ui.PARCHMENT, a), HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
	var bar := Rect2(r.position.x + 36, r.position.y + 40, r.size.x - 72, 12)
	_claw_bar(bar, _target_ghost, Color(Ui.PARCHMENT, 0.5 * a), 23)
	_claw_bar(bar, _target_life, Color(Ui.RED_LIGHT, a), 23, false)
