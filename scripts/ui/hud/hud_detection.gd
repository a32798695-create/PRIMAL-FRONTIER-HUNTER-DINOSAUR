## Who notices the player: one mark per animal (or patrol) on a ring around the middle, at the side where it stands.
## It fills up with the animal's suspicion; teal = curious, amber = alarmed, red = it acts.
class_name HudDetection
extends HudWidget

const RADIUS := 300.0
const LEVEL_FILL: PackedFloat32Array = [0.0, 0.42, 0.78, 1.0]
const MAX_MARKS := 6

## instance id or position key -> {node, position, level, fill, alpha, icon, left}
var _marks: Dictionary = {}


func _ready() -> void:
	Events.dinosaur_alert_changed.connect(_on_alert)
	Events.npc_alarm.connect(_on_people)
	Events.dinosaur_downed.connect(func(d: Node3D, _i: DamageInfo) -> void: _marks.erase(d.get_instance_id()))


func _on_alert(dinosaur: Node3D, level: int) -> void:
	if dinosaur == null:
		return
	var id := dinosaur.get_instance_id()
	if not _marks.has(id):
		if level <= 0:
			return
		_marks[id] = {"node": dinosaur, "fill": 0.0, "alpha": 0.0, "icon": &"eye", "left": INF, "pop": 0.0}
	var m: Dictionary = _marks[id]
	if level > int(m.get("level", 0)):
		m["pop"] = 1.0
	m["level"] = level


func _on_people(at: Vector3, level: int) -> void:
	if Game.mode != Game.MODE_DINOSAUR:
		return
	# Patrols report places, not nodes; reports from the same spot are one mark.
	var id := "%d,%d" % [roundi(at.x / 25.0), roundi(at.z / 25.0)]
	var m: Dictionary = _marks.get_or_add(id, {"fill": 0.0, "alpha": 0.0, "icon": &"hunter_mode", "pop": 1.0})
	m["position"] = at
	m["level"] = clampi(level + 1, 1, 3)
	m["left"] = 6.0


func _process(delta: float) -> void:
	if _marks.is_empty():
		return
	for id: Variant in _marks.keys():
		var m: Dictionary = _marks[id]
		var node: Variant = m.get("node")
		var gone := m.has("node") and not is_instance_valid(node)
		if not gone and m.has("node"):
			m["position"] = (node as Node3D).global_position
		m["left"] = float(m.get("left", INF)) - delta
		var level: int = m.get("level", 0)
		if gone or float(m["left"]) <= 0.0:
			level = 0
		var fill := LEVEL_FILL[clampi(level, 0, 3)]
		# Animals may offer the exact value; the steps of the signal are the fallback.
		if not gone and level > 0 and m.has("node"):
			var exact: Variant = (node as Node3D).get(&"awareness")
			if exact is float:
				fill = clampf(exact, 0.05, 1.0)
		m["fill"] = lerpf(m["fill"], fill, 1.0 - exp(-7.0 * delta))
		m["alpha"] = move_toward(m["alpha"], 1.0 if level > 0 else 0.0, delta * 3.0)
		m["pop"] = maxf(float(m["pop"]) - delta * 3.0, 0.0)
		if level <= 0 and float(m["alpha"]) <= 0.0:
			_marks.erase(id)
	queue_redraw()


func _draw() -> void:
	var c := size * 0.5
	var from := Game.player_position()
	var view := heading()
	var list: Array = _marks.values()
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["fill"]) > float(b["fill"]))
	for i in mini(list.size(), MAX_MARKS):
		var m: Dictionary = list[i]
		var at: Vector3 = m.get("position", from)
		_draw_mark(c, bearing(from, at) - view - PI * 0.5, m)


func _draw_mark(c: Vector2, angle: float, m: Dictionary) -> void:
	var a: float = m["alpha"]
	var fill: float = m["fill"]
	var pop: float = m["pop"]
	var color := Ui.TEAL_LIGHT if fill < 0.55 else (Ui.AMBER_LIGHT if fill < 0.92 else Ui.RED_LIGHT)
	var r := RADIUS + pop * 10.0
	var half := 0.17
	draw_arc(c, r, angle - half, angle + half, 24, Color(0, 0, 0, 0.5 * a), 12.0, true)
	draw_arc(c, r, angle - half, angle + half, 24, Color(Ui.PARCHMENT, 0.22 * a), 6.0, true)
	draw_arc(c, r, angle - half * fill, angle + half * fill, 24, Color(color, a), 6.0 + pop * 3.0, true)
	var p := c + Vector2.from_angle(angle) * (r + 30.0)
	draw_circle(p, 19.0 + pop * 4.0, Color(Ui.INK, 0.62 * a), true, -1.0, true)
	var t := Ui.icon(m["icon"])
	if t != null:
		var s := 27.0 + pop * 6.0
		draw_texture_rect(t, Rect2(p - Vector2.ONE * s * 0.5, Vector2.ONE * s), false, Color(color, a))
