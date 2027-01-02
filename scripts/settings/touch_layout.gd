## Where the on-screen buttons are. Single source for the touch controls in the game, the preview in the settings and the
## layout editor. Positions are stored relative to the lower corners, so they fit every screen shape.
##
##   var all := TouchLayout.resolve(Game.mode, get_viewport().get_visible_rect().size, UiSafeArea.insets(get_viewport()))
##   all[&"fire"] -> {center: Vector2, radius: float, icon: StringName, action: StringName, context: bool}
##
## Reads controls/button_scale, controls/joystick_scale, controls/left_handed and the layout the player has made.
class_name TouchLayout
extends RefCounted

const STICK := &"stick"
## Reference space of the offsets below.
const REFERENCE := Vector2(1920, 1080)

## id -> [x from the right edge (the stick: from the left), y from the lower edge, radius, icon, input action]
const HUNTER: Dictionary = {
	&"stick": [250.0, 250.0, 132.0, &"", &""],
	&"fire": [232.0, 222.0, 94.0, &"fire", &"fire"],
	&"aim": [404.0, 322.0, 68.0, &"aim", &"aim"],
	&"jump": [84.0, 356.0, 58.0, &"jump", &"jump"],
	&"crouch": [84.0, 148.0, 54.0, &"crouch", &"crouch"],
	&"reload": [410.0, 148.0, 54.0, &"reload", &"reload"],
	&"swap": [244.0, 402.0, 54.0, &"swap", &"weapon_next"],
	&"interact": [546.0, 226.0, 62.0, &"interact", &"interact"],
	&"binoculars": [88.0, 496.0, 50.0, &"binoculars", &"binoculars"],
	&"flashlight": [222.0, 536.0, 46.0, &"flashlight", &"flashlight"],
}
const DINOSAUR: Dictionary = {
	&"stick": [250.0, 250.0, 132.0, &"", &""],
	&"attack": [232.0, 222.0, 94.0, &"bite", &"dino_attack"],
	&"ability_1": [404.0, 322.0, 70.0, &"ability", &"dino_ability_1"],
	&"ability_2": [246.0, 410.0, 64.0, &"ability", &"dino_ability_2"],
	&"roar": [84.0, 360.0, 60.0, &"roar", &"dino_roar"],
	&"sense": [88.0, 148.0, 54.0, &"sense", &"dino_sense"],
	&"interact": [420.0, 144.0, 58.0, &"food", &"interact"],
	&"jump": [88.0, 508.0, 50.0, &"jump", &"jump"],
}
## Only shown while there is something to do with them.
const CONTEXT: Array[StringName] = [&"interact"]
const MIN_SCALE := 0.7
const MAX_SCALE := 1.6


static func table(mode: StringName) -> Dictionary:
	return DINOSAUR if mode == &"dinosaur" else HUNTER


static func setting_key(mode: StringName) -> StringName:
	return &"controls/layout_dinosaur" if mode == &"dinosaur" else &"controls/layout_hunter"


## Final circles in interface units. custom replaces the stored layout (used by the editor).
static func resolve(mode: StringName, view: Vector2, insets: Vector4 = Vector4.ZERO, custom: Variant = null) -> Dictionary:
	var rows := table(mode)
	var changes: Dictionary = custom if custom is Dictionary else Settings.get_value(setting_key(mode))
	var mirrored := bool(Settings.get_value(&"controls/left_handed"))
	var button_scale := float(Settings.get_value(&"controls/button_scale"))
	var stick_scale := float(Settings.get_value(&"controls/joystick_scale"))
	# Low screens (wide phones keep 1080 units) never need it, but a split window could.
	var fit := minf(view.y / REFERENCE.y, 1.25)
	var out: Dictionary = {}
	for id: StringName in rows:
		var row: Array = rows[id]
		var change: Array = changes.get(str(id), [0.0, 0.0, 1.0])
		var radius := float(row[2]) * float(change[2]) * (stick_scale if id == STICK else button_scale) * fit
		var from_left := (id == STICK) != mirrored
		var x := (float(row[0]) + float(change[0])) * fit
		var center := Vector2(x + insets.x if from_left else view.x - insets.z - x, view.y - insets.w - (float(row[1]) + float(change[1])) * fit)
		center = center.clamp(Vector2(radius + 8.0, radius + 8.0), view - Vector2(radius + 8.0, radius + 8.0))
		out[id] = {"center": center, "radius": radius, "icon": row[3], "action": row[4], "context": id in CONTEXT}
	return out


## Offset for the stored layout that puts a control at `center`.
static func change_for(mode: StringName, id: StringName, center: Vector2, scale: float, view: Vector2, insets: Vector4 = Vector4.ZERO) -> Array:
	var row: Array = table(mode)[id]
	var fit := minf(view.y / REFERENCE.y, 1.25)
	var from_left := (id == STICK) != bool(Settings.get_value(&"controls/left_handed"))
	var x := (center.x - insets.x if from_left else view.x - insets.z - center.x) / fit
	var y := (view.y - insets.w - center.y) / fit
	return [snappedf(x - float(row[0]), 0.5), snappedf(y - float(row[1]), 0.5), snappedf(clampf(scale, MIN_SCALE, MAX_SCALE), 0.01)]
