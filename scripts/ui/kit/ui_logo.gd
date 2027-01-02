## Title picture whose letters, not its soft shadow, fill the given width.
class_name UiLogo
extends Control

const PICTURE := preload("res://assets/ui/logo.png")
## Part of the picture that holds the letters, see tools/ui/build_logo.py.
const LETTERS := Rect2(0.0556, 0.0686, 0.8889, 0.8729)

@export var letter_width: float = 560.0


static func make(width: float) -> UiLogo:
	var l := UiLogo.new()
	l.letter_width = width
	return l


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _get_minimum_size() -> Vector2:
	var s := PICTURE.get_size() * (letter_width / (PICTURE.get_width() * LETTERS.size.x))
	return Vector2(letter_width, s.y * LETTERS.size.y)


func _draw() -> void:
	var s := PICTURE.get_size() * (letter_width / (PICTURE.get_width() * LETTERS.size.x))
	draw_texture_rect(PICTURE, Rect2(Vector2((size.x - letter_width) * 0.5, 0) - s * LETTERS.position, s), false)
