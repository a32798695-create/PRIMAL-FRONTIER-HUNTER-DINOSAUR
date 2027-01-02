## DINOSAUR MODE opens: darkness, steps that come closer, an eye, a roar, claws through the picture, the title, and then the
## first dinosaur steps out of its silhouette. Usage: add to the tree, `await play()`, the node frees itself.
class_name UnlockSequence
extends CanvasLayer

signal finished()

const EYE := preload("res://assets/shaders/ui/reptile_eye.gdshader")
const WIPE := preload("res://assets/shaders/ui/claw_wipe.gdshader")
const GIANT := "dino.tyrannosaurus_rex."

## Tests and screenshots may run it faster.
var speed: float = 1.0

var _root: Control
var _stage: Control
var _ember: ForestBackdrop
var _eye: ColorRect
var _eye_material: ShaderMaterial = ShaderMaterial.new()
var _wipe: ColorRect
var _wipe_material: ShaderMaterial = ShaderMaterial.new()
var _dust: Control
var _line: Label
var _title: Control
var _reveal: Control
var _skip: UiButton
var _tween: Tween
var _shake: float = 0.0
var _time: float = 0.0
## Falling dust: position, size, speed.
var _grains: PackedVector4Array = []
var _dust_alpha: float = 0.0
var _title_t: float = 0.0
var _skipped: bool = false
var _revealed: bool = false


func _ready() -> void:
	layer = 90
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = Control.new()
	_root.theme = load("res://assets/ui/theme.tres")
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.modulate.a = 0.0
	add_child(Ui.full_rect(_root))
	var black := ColorRect.new()
	black.color = Color(0.008, 0.009, 0.008)
	_root.add_child(Ui.full_rect(black))
	# Larger than the screen so that the shaking never shows an edge.
	_stage = Control.new()
	_stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(Ui.full_rect(_stage))
	_stage.offset_left = -60
	_stage.offset_top = -60
	_stage.offset_right = 60
	_stage.offset_bottom = 60
	_ember = ForestBackdrop.new()
	_ember.mood = &"ember"
	_ember.walk_speed = 0.03
	_ember.hide()
	_stage.add_child(Ui.full_rect(_ember))
	var grain: Texture2D = load("res://assets/ui/textures/grain.png")
	_wipe = _shader_rect(WIPE, _wipe_material)
	_wipe_material.set_shader_parameter(&"grain_texture", grain)
	_eye = _shader_rect(EYE, _eye_material)
	_eye_material.set_shader_parameter(&"open", 0.0)
	_eye_material.set_shader_parameter(&"light", 0.0)
	_dust = Control.new()
	_dust.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dust.draw.connect(_draw_dust)
	_stage.add_child(Ui.full_rect(_dust))
	_line = Ui.label("", &"Subheading", Ui.PARCHMENT_DIM)
	_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_line.set_anchors_and_offsets_preset(Control.PRESET_HCENTER_WIDE)
	_line.modulate.a = 0.0
	_root.add_child(_line)
	_title = Control.new()
	_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_title.draw.connect(_draw_title)
	_root.add_child(Ui.full_rect(_title))
	_skip = UiButton.make("Skip", UiButton.Kind.GHOST, &"play", _on_skip)
	_skip.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_skip.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_skip.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_skip.offset_right = -56
	_skip.offset_bottom = -44
	_skip.modulate.a = 0.0
	_root.add_child(_skip)


func _shader_rect(shader: Shader, material: ShaderMaterial) -> ColorRect:
	material.shader = shader
	var r := ColorRect.new()
	r.material = material
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stage.add_child(Ui.full_rect(r))
	r.resized.connect(func() -> void: material.set_shader_parameter(&"aspect", r.size.x / maxf(r.size.y, 1.0)))
	return r


## Runs the whole scene and returns when the player leaves it. The mode is unlocked at the roar, never by looking away.
func play() -> void:
	Audio.play_music(&"", 1.2)
	_tween = create_tween()
	_tween.set_speed_scale(speed)
	_tween.tween_property(_root, "modulate:a", 1.0, 0.8).set_trans(Tween.TRANS_SINE)
	_tween.tween_callback(Audio.play_2d.bind(&"player.heartbeat", -8.0))
	_say("They were here long before us.", 0.5, 1.9)
	_step(0.35, -14.0)
	_tween.tween_interval(1.25)
	_step(0.6, -8.0)
	_tween.tween_callback(Audio.play_2d.bind(&"player.heartbeat", -4.0))
	_tween.tween_property(_skip, "modulate:a", 0.75, 0.3)
	_tween.tween_interval(0.95)
	_step(1.0, -2.0)
	_tween.tween_interval(1.5)
	# The eye: a slit of light, then it looks around and finds us.
	_tween.tween_callback(Audio.play_2d.bind(StringName(GIANT + "idle"), -6.0, 0.85))
	_tween.tween_method(_eye_set.bind(&"light"), 0.0, 0.75, 0.9)
	_tween.parallel().tween_method(_eye_set.bind(&"open"), 0.0, 0.34, 0.7).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tween.tween_interval(0.25)
	_tween.tween_method(_eye_set.bind(&"open"), 0.34, 0.0, 0.14)
	_tween.tween_method(_eye_set.bind(&"open"), 0.0, 1.0, 0.34).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tween.parallel().tween_method(_eye_set.bind(&"pupil"), 0.24, 0.20, 0.3)
	_tween.tween_method(_look, Vector2(0, 0), Vector2(0.9, 0.1), 0.22).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
	_tween.tween_interval(0.5)
	_tween.tween_method(_look, Vector2(0.9, 0.1), Vector2(-0.15, 0.05), 0.16).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
	_tween.tween_method(_eye_set.bind(&"pupil"), 0.20, 0.045, 0.28).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tween.parallel().tween_method(_eye_set.bind(&"light"), 0.75, 1.25, 0.28)
	_tween.tween_interval(0.75)
	# Roar and blow.
	_tween.tween_callback(_roar)
	_tween.tween_method(_eye_set.bind(&"zoom"), 1.0, 3.2, 0.42).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_IN)
	_tween.parallel().tween_method(_eye_set.bind(&"light"), 1.25, 0.0, 0.16).set_delay(0.28)
	_tween.tween_callback(_eye.hide)
	_tween.tween_callback(_ember.show)
	_tween.tween_method(_wipe_set.bind(&"progress"), 0.0, 1.0, 0.30).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_tween.tween_interval(0.35)
	_tween.tween_method(_wipe_set.bind(&"widen"), 0.0, 1.0, 0.75).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	_tween.tween_callback(_wipe.hide)
	_tween.parallel().tween_property(self, "_title_t", 1.0, 0.45).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
	_tween.parallel().tween_callback(func() -> void:
		_shake = maxf(_shake, 0.7)
		UiHaptics.heavy())
	_tween.tween_interval(2.7)
	_tween.tween_property(self, "_title_t", 2.0, 0.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	_tween.tween_callback(_show_first)
	await finished


func _say(text: String, delay: float, stay: float) -> void:
	_tween.tween_callback(func() -> void:
		_line.text = text
		var tw := create_tween()
		tw.tween_property(_line, "modulate:a", 1.0, 0.7).set_delay(delay)
		tw.tween_property(_line, "modulate:a", 0.0, 0.7).set_delay(stay))


func _step(strength: float, volume: float) -> void:
	_tween.tween_callback(func() -> void:
		Audio.play_2d(StringName(GIANT + "step"), volume)
		UiHaptics.heavy() if strength > 0.7 else UiHaptics.success()
		_shake = maxf(_shake, strength)
		_dust_alpha = strength
		for i in int(90 * strength):
			_grains.append(Vector4(randf() * 2200.0, randf_range(-260.0, 30.0), randf_range(1.5, 5.5), randf_range(120.0, 420.0))))


func _roar() -> void:
	if not Profile.dinosaur_mode_unlocked:
		Profile.unlock_dinosaur_mode()
	Audio.play_2d(StringName(GIANT + "roar"), 2.0)
	Audio.play_ui(&"ui.unlock_mode")
	Audio.play_music(&"music.unlock", 0.1)
	UiHaptics.heavy()
	_shake = 1.6


func _eye_set(value: float, parameter: StringName) -> void:
	_eye_material.set_shader_parameter(parameter, value)


func _look(value: Vector2) -> void:
	_eye_material.set_shader_parameter(&"look", value)


func _wipe_set(value: float, parameter: StringName) -> void:
	_wipe_material.set_shader_parameter(parameter, value)


func _process(delta: float) -> void:
	_time += delta
	_shake = maxf(_shake - delta * (1.5 if _shake > 0.5 else 0.9), 0.0)
	var power := _shake * _shake * 34.0 * float(Settings.get_value(&"game/camera_shake"))
	var off := Vector2(sin(_time * 61.0) + sin(_time * 37.0 + 1.0), cos(_time * 53.0) + sin(_time * 71.0 + 2.0)) * 0.5 * power
	_stage.offset_transform_enabled = true
	_stage.offset_transform_position = off.limit_length(56.0)
	_dust_alpha = maxf(_dust_alpha - delta * 0.28, 0.0)
	if not _grains.is_empty():
		for i in range(_grains.size() - 1, -1, -1):
			var g := _grains[i]
			g.y += g.w * delta
			if g.y > 1500.0:
				_grains.remove_at(i)
			else:
				_grains[i] = g
		_dust.queue_redraw()
	_title.queue_redraw()


func _draw_dust() -> void:
	for g in _grains:
		var a := clampf(_dust_alpha, 0.0, 1.0) * 0.55
		_dust.draw_line(Vector2(g.x, g.y - g.w * 0.05), Vector2(g.x + sin(g.w) * 3.0, g.y), Color(0.55, 0.47, 0.36, a), g.z, true)


func _draw_title() -> void:
	if _title_t <= 0.0 or _title_t >= 2.0:
		return
	var into := minf(_title_t, 1.0)
	var out := maxf(_title_t - 1.0, 0.0)
	var a := minf(into * 1.6, 1.0) * (1.0 - out)
	var c := _title.size * 0.5
	var scale_now := lerpf(1.55, 1.0, into) + out * 0.06 + sin(_time * 0.8) * 0.004
	_title.draw_set_transform(c, 0.0, Vector2.ONE * scale_now)
	var f := Ui.font(&"display")
	var text := Ui.tr_static("Dinosaur mode").to_upper()
	var fs := Ui.fit(f, text, 190, 1500.0, 90)
	var w := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	UiKitDraw.torn_plate(_title, Rect2(-w * 0.5 - 90, -152, w + 180, 268), 404, Color(0.05, 0.03, 0.02, 0.80 * a), Color(0.02, 0.012, 0.01, 0.90 * a), Color(Ui.AMBER, 0.75 * a), 3.0, 16.0)
	_title.draw_string(f, Vector2(-w * 0.5, fs * 0.17), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(Ui.AMBER_LIGHT, a))
	_title.draw_string(Ui.font(&"label"), Vector2(-700, 88), Ui.tr_static("Unlocked").to_upper(), HORIZONTAL_ALIGNMENT_CENTER, 1400, 38, Color(Ui.PARCHMENT, a * clampf(into * 3.0 - 2.0, 0.0, 1.0)))
	_title.draw_set_transform(Vector2.ZERO)


func _on_skip() -> void:
	if _skipped or _revealed:
		return
	_skipped = true
	if not Profile.dinosaur_mode_unlocked:
		Profile.unlock_dinosaur_mode()
		Audio.play_ui(&"ui.unlock_mode")
	_tween.kill()
	_eye.hide()
	_wipe.hide()
	_ember.show()
	_line.hide()
	_root.modulate.a = 1.0
	_title_t = 2.0
	_show_first()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"pause"):
		get_viewport().set_input_as_handled()
		if _revealed:
			_finish()
		elif _skip.modulate.a > 0.5:
			_on_skip()


## The gift: first a black shape against the fire, then light falls on it.
func _show_first() -> void:
	if _revealed:
		return
	_revealed = true
	UiAnim.fade(_skip, 0.0, 0.2).tween_callback(_skip.hide)
	var data := Db.dinosaur(Profile.STARTER_DINOSAUR)
	var shade := TextureRect.new()
	var g := Gradient.new()
	g.colors = [Color(Ui.INK, 0.15), Color(Ui.INK, 0.45), Color(Ui.INK, 0.94)]
	g.offsets = [0.0, 0.42, 0.72]
	var t := GradientTexture2D.new()
	t.gradient = g
	shade.texture = t
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	_root.add_child(Ui.full_rect(shade))
	UiAnim.enter(shade, Vector2.ZERO, 0.0, 0.5)
	_reveal = UiSafeArea.make(Vector4(110, 70, 110, 70))
	_root.add_child(_reveal)
	var row := Ui.hbox(50)
	_reveal.add_child(row)
	var view := UiPreview3D.new()
	view.stage = UiPreview3D.Stage.ANIMAL
	view.pool_color = Color(0.75, 0.34, 0.12, 0.5)
	view.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(view)
	view.show_dinosaur(data, true)
	var panel := Ui.vbox(12)
	panel.custom_minimum_size.x = 700.0
	panel.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(panel)
	panel.add_child(Ui.label("Your first dinosaur", &"Subheading", Ui.AMBER))
	panel.add_child(Ui.label(data.display_name, &"Hero"))
	var latin := Ui.label(data.latin_name, &"Small")
	latin.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	panel.add_child(latin)
	panel.add_child(UiRule.make(false, Ui.AMBER))
	panel.add_child(Ui.paragraph(data.description, &"Body"))
	for id: StringName in [data.ability_1, data.ability_2]:
		var line := Ui.hbox(18)
		line.add_child(Ui.icon_rect(StringName("ability_" + id), 58, Ui.AMBER_LIGHT))
		var texts := Ui.vbox(-2)
		texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		texts.add_child(Ui.label(UiText.ability_name(id), &"BodyStrong"))
		texts.add_child(Ui.paragraph(UiText.ability_text(id), &"Small"))
		line.add_child(texts)
		panel.add_child(line)
	panel.add_child(Ui.spacer(Vector2(0, 14), false))
	var go := UiButton.make("To the dinosaurs", UiButton.Kind.PRIMARY, &"dinosaur", _finish)
	go.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	panel.add_child(go)
	UiAnim.cascade(panel, Vector2(60, 0), 0.07, 0.5)
	await get_tree().create_timer(1.1).timeout
	if not is_inside_tree():
		return
	_shake = maxf(_shake, 0.35)
	Audio.play_2d(&"dino.velociraptor.roar")
	view.show_dinosaur(data, false)
	view.with_model(func(model: Node3D) -> void:
		if model.has_method(&"play_action"):
			model.call(&"play_action", &"roar"))
	go.grab_focus(not UiInput.wants_focus())


func _finish() -> void:
	if _reveal != null:
		UiAnim.fade(_root, 0.0, 0.35).tween_callback(queue_free)
	finished.emit()
