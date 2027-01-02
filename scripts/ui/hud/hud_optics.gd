## View through binoculars and scopes: blacked-out rim, reticle, range finder and the names of the animals in view.
class_name HudOptics
extends HudWidget

const SHADER := preload("res://assets/shaders/ui/optics.gdshader")
const MAX_RANGE := 900.0
const TAG_RANGE := 420.0
const RAY_MASK := 1 | 1 << 2 | 1 << 4

var _mask: ColorRect
var _material: ShaderMaterial = ShaderMaterial.new()
var _binoculars: bool = false
var _scoped: bool = false
var _zoom: float = 1.0
var _settle: float = 0.0
var _range: float = -1.0
var _wait: float = 0.0
var _aim_name: String = ""
var _weapon: WeaponData
var _stamina: float = 1.0
var _last_view: Vector2 = Vector2.ZERO
var _sway: Vector2 = Vector2.ZERO
## Animals that the player has identified in this session.
var _known: Dictionary = {}


func _ready() -> void:
	_material.shader = SHADER
	_material.set_shader_parameter(&"grain_texture", load("res://assets/ui/textures/grain.png"))
	_mask = ColorRect.new()
	_mask.material = _material
	_mask.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mask.show_behind_parent = true
	add_child(Ui.full_rect(_mask))
	hide()
	set_process(false)
	Events.binoculars_changed.connect(func(active: bool, zoom: float) -> void:
		_binoculars = active
		_zoom = zoom
		_start())
	Events.aim_changed.connect(func(_aiming: bool, scoped: bool) -> void:
		_scoped = scoped
		_start())
	Events.weapon_equipped.connect(func(data: WeaponData, _slot: int) -> void: _weapon = data)
	Events.player_stamina_changed.connect(func(now: float, maximum: float) -> void: _stamina = now / maxf(maximum, 1.0))
	Events.dinosaur_spotted.connect(func(_id: StringName, d: Node3D) -> void:
		if d != null:
			_known[d.get_instance_id()] = true)


func active() -> bool:
	return _binoculars or _scoped


func _start() -> void:
	if active() and not visible:
		_settle = 0.0
		_last_view = Vector2.ZERO
		show()
	_wait = 0.0
	set_process(true)


func _process(delta: float) -> void:
	_settle = move_toward(_settle, 1.0 if active() else 0.0, delta * (5.0 if active() else 9.0))
	if _settle <= 0.0 and not active():
		hide()
		set_process(false)
		return
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.15
		_measure()
	var c := camera()
	if c != null:
		var view := Vector2(c.global_rotation.y, c.global_rotation.x)
		if _last_view != Vector2.ZERO:
			var turn := Vector2(wrapf(view.x - _last_view.x, -PI, PI), view.y - _last_view.y)
			_sway = (_sway + turn * 1.6).limit_length(0.12)
		_last_view = view
		_sway = _sway.lerp(Vector2.ZERO, 1.0 - exp(-7.0 * delta))
	_material.set_shader_parameter(&"aspect", size.x / maxf(size.y, 1.0))
	_material.set_shader_parameter(&"settle", ease(_settle, 0.5))
	_material.set_shader_parameter(&"sway", _sway)
	_material.set_shader_parameter(&"radius", 0.43 if _binoculars else 0.455)
	_material.set_shader_parameter(&"offset", 0.27 if _binoculars else 0.0)
	queue_redraw()


## Distance along the view: animals, rocks and trees by ray, the ground beyond the collision by walking over the height map.
func _measure() -> void:
	_range = -1.0
	_aim_name = ""
	var c := camera()
	if c == null or not active():
		return
	var from := c.global_position
	var dir := -c.global_basis.z
	var query := PhysicsRayQueryParameters3D.create(from, from + dir * MAX_RANGE, RAY_MASK)
	if Game.has_player() and Game.player is CollisionObject3D:
		query.exclude = [(Game.player as CollisionObject3D).get_rid()]
	var hit := c.get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		_range = from.distance_to(hit["position"])
	if WorldInfo.has_world() and dir.y < 0.25:
		var step := 6.0
		var d := step
		while d < (MAX_RANGE if _range < 0.0 else _range):
			var p := from + dir * d
			if p.y < WorldInfo.height(p.x, p.z):
				_range = d - step * 0.5
				break
			d += step
			step = minf(step * 1.06, 18.0)


func _draw() -> void:
	var a := smoothstep(0.55, 1.0, _settle)
	if a <= 0.0:
		return
	var c := size * 0.5
	_draw_tags(c, a)
	if _binoculars:
		_draw_binoculars(c, a)
	elif _scoped:
		_draw_scope(c, a)


func _draw_binoculars(c: Vector2, a: float) -> void:
	var line := Color(Ui.PARCHMENT, 0.75 * a)
	draw_line(c + Vector2(-46, 0), c + Vector2(-14, 0), line, 2.0, true)
	draw_line(c + Vector2(14, 0), c + Vector2(46, 0), line, 2.0, true)
	draw_line(c + Vector2(0, 14), c + Vector2(0, 40), line, 2.0, true)
	draw_circle(c, 2.0, Ui.AMBER_LIGHT, true, -1.0, true)
	# Scale for heights, as in real field glasses.
	for i in range(-5, 6):
		if i != 0:
			draw_line(c + Vector2(i * 34.0, 92), c + Vector2(i * 34.0, 102 if i % 5 != 0 else 110), Color(Ui.PARCHMENT, 0.4 * a), 1.5, true)
	_draw_data(c + Vector2(0, size.y * 0.30), a)


func _draw_scope(c: Vector2, a: float) -> void:
	var r := size.y * 0.455
	var ink := Color(0.02, 0.022, 0.02, 0.92 * a)
	for d: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.DOWN, Vector2.UP]:
		draw_line(c + d * 9.0, c + d * r * 0.52, ink, 1.6, true)
		if d != Vector2.UP:
			draw_line(c + d * r * 0.52, c + d * r, ink, 7.0, true)
		for i in range(1, 6):
			draw_circle(c + d * r * 0.085 * i, 2.6, ink, true, -1.0, true)
	draw_circle(c, 2.3, Color(Ui.RED_LIGHT, a), true, -1.0, true)
	_draw_data(c + Vector2(0, size.y * 0.27), a)
	# Breath that is left for holding still.
	if Input.is_action_pressed(&"sprint"):
		UiKitDraw.gauge(self, Rect2(c.x - 110, c.y + size.y * 0.36, 220, 8), _stamina, Ui.AMBER_LIGHT if _stamina > 0.25 else Ui.RED_LIGHT, Color(Ui.PARCHMENT, 0.2 * a), 3.0)


func _draw_data(at: Vector2, a: float) -> void:
	var n := Ui.font(&"number")
	var text := Ui.distance(_range) if _range > 0.0 else tr("out of range")
	draw_text(n, at + Vector2(-200, 0), text, 38, Color(Ui.AMBER_LIGHT, a), HORIZONTAL_ALIGNMENT_CENTER, 400)
	var zoom := _zoom if _binoculars else (_weapon.scope_zoom if _weapon != null else 1.0)
	draw_text(Ui.font(&"label"), at + Vector2(-200, 34), "x %s" % ("%.1f" % zoom).trim_suffix(".0"), 24, Color(Ui.PARCHMENT_DIM, a), HORIZONTAL_ALIGNMENT_CENTER, 400)


## Corner brackets with name and distance around animals inside the picture.
func _draw_tags(c: Vector2, a: float) -> void:
	var cam := camera()
	if cam == null:
		return
	var reach := size.y * (0.43 if _binoculars else 0.44)
	var offset := size.y * (0.27 if _binoculars else 0.0)
	for node in get_tree().get_nodes_in_group(&"dinosaurs"):
		var d := node as Node3D
		if d == null or cam.is_position_behind(d.global_position):
			continue
		var far := cam.global_position.distance_to(d.global_position)
		var data := d.get(&"data") as DinosaurData
		if far > TAG_RANGE or data == null or not (_known.has(d.get_instance_id()) or _binoculars):
			continue
		var low := cam.unproject_position(d.global_position)
		var high := cam.unproject_position(d.global_position + Vector3.UP * data.height_m)
		var middle := (low + high) * 0.5
		var inside := minf(middle.distance_to(c + Vector2(offset, 0)), middle.distance_to(c - Vector2(offset, 0)))
		if inside > reach * 0.92:
			continue
		var h := maxf(absf(low.y - high.y), 26.0)
		var w := maxf(h * clampf(data.length_m / data.height_m * 0.8, 0.8, 2.4), 30.0)
		_bracket(Rect2(middle - Vector2(w, h) * 0.5, Vector2(w, h)).grow(8.0), Color(Ui.TEAL_LIGHT, 0.85 * a))
		var known := _known.has(d.get_instance_id()) or data.id in Profile.discovered_species
		var caption := tr(data.display_name) if known else tr("Unknown animal")
		draw_text(Ui.font(&"label"), Vector2(middle.x - 200, middle.y - h * 0.5 - 20.0), caption.to_upper(), 23, Color(Ui.TEAL_LIGHT, a), HORIZONTAL_ALIGNMENT_CENTER, 400)


func _bracket(r: Rect2, color: Color) -> void:
	var l := minf(minf(r.size.x, r.size.y) * 0.3, 20.0)
	for corner: Array in [[r.position, Vector2(1, 1)], [Vector2(r.end.x, r.position.y), Vector2(-1, 1)], [r.end, Vector2(-1, -1)], [Vector2(r.position.x, r.end.y), Vector2(1, -1)]]:
		var p: Vector2 = corner[0]
		var s: Vector2 = corner[1]
		draw_polyline(PackedVector2Array([p + Vector2(0, l * s.y), p, p + Vector2(l * s.x, 0)]), color, 2.5, true)
