## Temporary menu so that the skeleton runs; the UI specialist replaces it.
extends Control


func _ready() -> void:
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	add_child(box)
	for mode: StringName in [Game.MODE_HUNTER, Game.MODE_DINOSAUR]:
		var b := Button.new()
		b.text = str(mode).to_upper()
		b.pressed.connect(func() -> void: Router.start_game(mode))
		box.add_child(b)
