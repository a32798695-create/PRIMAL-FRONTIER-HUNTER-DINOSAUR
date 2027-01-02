## Setup for tools/common/shot.sh: a player dummy and the population in the test camp.
extends RefCounted


func setup(subject: Node3D, bench: Node) -> void:
	Game.mode = &"hunter"
	var dummy := Node3D.new()
	subject.add_child(dummy)
	dummy.global_position = Vector3(0, 0, 22)
	Game.register_player(dummy)
	Game.npcs = (load("res://scenes/npc/npc_population.tscn") as PackedScene).instantiate()
	subject.add_child(Game.npcs)
	for i in 40:
		await bench.get_tree().process_frame
