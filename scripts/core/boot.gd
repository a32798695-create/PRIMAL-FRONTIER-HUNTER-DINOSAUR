## First scene of the game: warms up data and goes to the main menu.
extends Node


func _ready() -> void:
	# One frame so that the splash is replaced by the curtain and not by a grey window.
	await get_tree().process_frame
	Router.to_menu()
