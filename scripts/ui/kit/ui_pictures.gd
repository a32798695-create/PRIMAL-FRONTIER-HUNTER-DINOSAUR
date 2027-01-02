## Rendered pictures of weapons and animals, with the matching line icon as long as a picture does not exist.
class_name UiPictures
extends RefCounted

const WEAPON_DIR := "res://assets/icons/weapons/"
const DINOSAUR_DIR := "res://assets/icons/dinosaurs/"

static var _cache: Dictionary = {}


static func weapon(data: WeaponData) -> Texture2D:
	return _picture(WEAPON_DIR + str(data.id) + ".png")


static func dinosaur(data: DinosaurData) -> Texture2D:
	return _picture(DINOSAUR_DIR + str(data.id) + ".png")


static func weapon_icon(data: WeaponData) -> StringName:
	return [&"rifle", &"shotgun", &"tranquilizer", &"experimental"][data.category]


## Head of the species as a line icon.
static func dinosaur_icon(data: DinosaurData) -> StringName:
	return &"dinosaur" if data.is_predator() else &"herd"


static func draw_weapon(c: CanvasItem, data: WeaponData, rect: Rect2, tint: Color = Color.WHITE) -> void:
	var t := weapon(data)
	if t != null:
		_draw_fitted(c, t, rect, Color(1, 1, 1, tint.a))
	else:
		_draw_fitted(c, Ui.icon(weapon_icon(data)), rect, tint)


static func draw_dinosaur(c: CanvasItem, data: DinosaurData, rect: Rect2, tint: Color = Color.WHITE) -> void:
	var t := dinosaur(data)
	if t != null:
		_draw_fitted(c, t, rect, tint)
	else:
		_draw_fitted(c, Ui.icon(dinosaur_icon(data)), rect, tint)


static func _draw_fitted(c: CanvasItem, t: Texture2D, rect: Rect2, tint: Color) -> void:
	if t == null:
		return
	var s := t.get_size() * minf(rect.size.x / t.get_width(), rect.size.y / t.get_height())
	c.draw_texture_rect(t, Rect2(rect.get_center() - s * 0.5, s), false, tint)


static func _picture(path: String) -> Texture2D:
	if not _cache.has(path):
		_cache[path] = load(path) if ResourceLoader.exists(path) else null
	return _cache[path]
