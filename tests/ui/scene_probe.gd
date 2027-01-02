## Opens one of the scenes that normally appear in the middle of a flow: loading screen, pause menu, unlocking sequence.
extends Node

var node: Node


func loading(mode: String, ratio: float, label: String) -> void:
	_replace("res://scenes/menus/loading_screen.tscn")
	node.call(&"set_mode", StringName(mode))
	node.call(&"set_progress", ratio, label)


func pause(mode: String) -> void:
	_backdrop()
	Game.begin(StringName(mode))
	Game.session["coins"] = 412
	Game.session["hunts"] = 3
	_replace("res://scenes/ui/pause_menu.tscn")
	node.call(&"open_menu")


func unlock() -> void:
	_replace("res://scenes/menus/unlock_sequence.tscn")
	node.call(&"play")


func call_node(method: String, args: Array = []) -> void:
	node.callv(StringName(method), args)


func _backdrop() -> void:
	var layer := CanvasLayer.new()
	layer.layer = -1
	add_child(layer)
	var back := ForestBackdrop.new()
	back.mood = &"jungle"
	back.brightness = 1.35
	layer.add_child(Ui.full_rect(back))


func _replace(path: String) -> void:
	if is_instance_valid(node):
		node.queue_free()
	node = (load(path) as PackedScene).instantiate()
	add_child(node)
