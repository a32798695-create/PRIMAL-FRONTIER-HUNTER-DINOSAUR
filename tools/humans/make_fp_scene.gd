## Builds assets/models/humans/fp_arms.tscn from the GLB: shipped materials and forearm twist constraints.
## Run: godot --headless --path . --script tools/humans/make_fp_scene.gd
extends SceneTree


func _init() -> void:
	var root := (load("res://assets/models/humans/fp_arms.glb") as PackedScene).instantiate() as Node3D
	root.name = "FpArms"
	var skeleton := root.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var part := "hand" if mesh.name.begins_with("Hand") else "sleeve"
		mesh.set_surface_override_material(0, load("res://assets/materials/humans/fp_%s.tres" % part))
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var twist := CopyTransformModifier3D.new()
	twist.name = "ForearmTwist"
	skeleton.add_child(twist)
	twist.owner = root
	twist.setting_count = 2
	for i in 2:
		var side: String = ["L", "R"][i]
		twist.set_apply_bone_name(i, "forearm_twist." + side)
		twist.set_reference_bone_name(i, "hand." + side)
		twist.set_copy_flags(i, CopyTransformModifier3D.TRANSFORM_FLAG_ROTATION)
		twist.set_axis_flags(i, CopyTransformModifier3D.AXIS_FLAG_Y)
		twist.set_relative(i, true)
		twist.set_additive(i, false)
		twist.set_amount(i, 0.55)
	var packed := PackedScene.new()
	packed.pack(root)
	ResourceSaver.save(packed, "res://assets/models/humans/fp_arms.tscn")
	print("bones ", skeleton.get_bone_count(), " scale ", root.scale)
	quit()
