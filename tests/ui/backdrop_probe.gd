## Shows the painted forest in one of its moods, for screenshots.
extends Control

var _forest: ForestBackdrop


func _ready() -> void:
	Ui.full_rect(self)
	_forest = ForestBackdrop.new()
	add_child(_forest)


func set_mood(mood: StringName) -> void:
	_forest.mood = mood
