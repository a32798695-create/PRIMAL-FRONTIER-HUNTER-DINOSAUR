## Round minimap with territory name, markers, north and the player's cone of view. Tap opens the big map.
class_name HudMinimap
extends HudWidget

signal pressed()

const SHADER := preload("res://assets/shaders/ui/minimap.gdshader")
const DIAMETER := 232.0

var range_m: float = 120.0

var _map: ColorRect
var _overlay: Control
var _material: ShaderMaterial = ShaderMaterial.new()
var _territory: StringName = &""
var _texture_wait: float = 0.0
var _angle: float = 0.0


func _init() -> void:
	super()
	custom_minimum_size = Vector2(276, 276)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	range_m = UiState.minimap_range
	_material.shader = SHADER
	_material.set_shader_parameter(&"topo_texture", load("res://assets/ui/textures/topo.png"))
	_map = ColorRect.new()
	_map.material = _material
	_map.size = Vector2(DIAMETER, DIAMETER)
	_map.position = Vector2((276.0 - DIAMETER) * 0.5, 0)
	_map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_map)
	_overlay = Control.new()
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.draw.connect(_draw_overlay)
	add_child(Ui.full_rect(_overlay))
	Events.territory_entered.connect(func(id: StringName) -> void: _territory = id)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and not (event as InputEventMouseButton).pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		pressed.emit()
		accept_event()


func _process(delta: float) -> void:
	_texture_wait -= delta
	if _texture_wait <= 0.0:
		_texture_wait = 2.0
		var t := WorldInfo.map_texture()
		_material.set_shader_parameter(&"has_map", t != null)
		if t != null:
			_material.set_shader_parameter(&"map_texture", t)
			var r := WorldInfo.world_rect()
			_material.set_shader_parameter(&"world_rect", Vector4(r.position.x, r.position.y, r.size.x, r.size.y))
	_angle = heading()
	var p := Game.player_position()
	_material.set_shader_parameter(&"center", Vector2(p.x, p.z))
	_material.set_shader_parameter(&"angle", _angle)
	_material.set_shader_parameter(&"range_m", range_m)
	_overlay.queue_redraw()


func _draw_overlay() -> void:
	var c := Vector2(138.0, DIAMETER * 0.5)
	var r := DIAMETER * 0.5
	# Cone of view.
	var half := 0.55
	_overlay.draw_polygon(PackedVector2Array([c, c + Vector2.from_angle(-PI * 0.5 - half) * r * 0.62, c + Vector2.from_angle(-PI * 0.5) * r * 0.72, c + Vector2.from_angle(-PI * 0.5 + half) * r * 0.62]),
			PackedColorArray([Color(Ui.PARCHMENT, 0.26), Color(Ui.PARCHMENT, 0.0), Color(Ui.PARCHMENT, 0.0), Color(Ui.PARCHMENT, 0.0)]))
	var from := Game.player_position()
	for id: StringName in Game.markers:
		_marker(Game.markers[id], from, c, r)
	_overlay.draw_arc(c, r, 0.0, TAU, 96, Color(Ui.INK, 0.9), 7.0, true)
	_overlay.draw_arc(c, r, 0.0, TAU, 96, Color(Ui.PARCHMENT, 0.42), 2.0, true)
	# North walks around the rim.
	var n := c + Vector2.from_angle(-PI * 0.5 - _angle) * r
	_overlay.draw_circle(n, 15.0, Color(Ui.INK, 0.94), true, -1.0, true)
	_overlay.draw_string(Ui.font(&"display"), n + Vector2(-20, 8), tr("N"), HORIZONTAL_ALIGNMENT_CENTER, 40, 24, Ui.AMBER_LIGHT)
	var arrow := PackedVector2Array([c + Vector2(0, -15), c + Vector2(10, 11), c + Vector2(0, 5), c + Vector2(-10, 11)])
	_overlay.draw_colored_polygon(arrow, Ui.AMBER_LIGHT)
	_overlay.draw_polyline(PackedVector2Array([arrow[0], arrow[1], arrow[2], arrow[3], arrow[0]]), Color(Ui.INK, 0.9), 2.0, true)
	var territory := Db.territory(_territory)
	if territory != null:
		var f := Ui.font(&"label")
		var caption := tr(territory.display_name).to_upper()
		var fs := Ui.fit(f, caption, 23, 270.0, 15)
		_overlay.draw_string_outline(f, Vector2(0, 266), caption, HORIZONTAL_ALIGNMENT_CENTER, 276, fs, 6, Color(0, 0, 0, 0.55))
		_overlay.draw_string(f, Vector2(0, 266), caption, HORIZONTAL_ALIGNMENT_CENTER, 276, fs, Ui.PARCHMENT)


func _marker(m: Dictionary, from: Vector3, c: Vector2, r: float) -> void:
	var at := Game.marker_position(m)
	var d := Vector2(at.x - from.x, at.z - from.z).rotated(-_angle) / range_m * r
	var color: Color = m.get("color", Ui.AMBER)
	var radius := float(m.get("radius", 0.0)) / range_m * r
	if radius > 4.0 and d.length() - radius < r:
		# Search areas are clipped to the disc.
		var ring := PackedVector2Array()
		for i in 33:
			ring.append(c + (d + Vector2.from_angle(i * TAU / 32.0) * radius).limit_length(r - 3.0))
		_overlay.draw_colored_polygon(ring, Color(color, 0.14))
		_overlay.draw_polyline(ring, Color(color, 0.7), 2.0, true)
	var far := d.length() > r - 12.0
	# Distant animals and places do not crowd the rim; only objectives are kept there.
	if far and m.get("kind", &"") not in [&"objective", &"mission", &"waypoint"]:
		return
	var p := c + d.limit_length(r - 2.0)
	var s := 24.0 if not far else 20.0
	_overlay.draw_circle(p, s * 0.56, Color(Ui.INK, 0.78), true, -1.0, true)
	var t := Ui.icon(m.get("icon", &"objective"))
	if t != null:
		_overlay.draw_texture_rect(t, Rect2(p - Vector2.ONE * s * 0.5, Vector2.ONE * s), false, color)
