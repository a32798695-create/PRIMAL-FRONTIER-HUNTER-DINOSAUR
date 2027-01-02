## Setup for tools/common/shot.sh: shows things of the air that are hard to find in the big world: flyers and insects close to the camera.
## The camera should stand at 0 1.5 6 and look at 0 1.5 0.
extends RefCounted


func setup(subject: Node, bench: Node) -> void:
	subject.add_child((load("res://scenes/fx/world_fx.tscn") as PackedScene).instantiate())
	await bench.get_tree().process_frame
	var bird := MultiMeshInstance3D.new()
	bird.multimesh = _sheet(load("res://assets/models/fx/pterosaur.obj"), 4)
	bird.material_override = (WorldFx.current.flyers._birds as MultiMeshInstance3D).material_override
	subject.add_child(bird)
	for i in 4:
		bird.multimesh.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3([0.0, 0.9, 0.3, -0.5][i], [0.4, 0.0, 2.4, 3.9][i], 0)), Vector3(-7.2 + i * 4.8, 4.4 - (i % 2) * 0.8, -6)))
		bird.multimesh.set_instance_custom_data(i, Color([0.0, 1.2, 3.4, 5.0][i], [0.0, 1.0, 1.0, 0.6][i], 0.16, 0.5))
	var bug := MultiMeshInstance3D.new()
	bug.multimesh = _sheet(InsectsFx._insect_mesh(), 6)
	bug.material_override = (WorldFx.current.insects._day as MultiMeshInstance3D).material_override
	subject.add_child(bug)
	for i in 6:
		bug.multimesh.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(0.9, 0.5 * i, 0)), Vector3(-1.1 + i * 0.44, 1.35, 4)))
		bug.multimesh.set_instance_custom_data(i, Color([0.2, 0.7, -0.4, 0.25, 1.2, 0.1][i], [0, 1, 2, 3, 0, 3][i], 0.2, 1.0))


static func _sheet(mesh: Mesh, count: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = count
	return mm
