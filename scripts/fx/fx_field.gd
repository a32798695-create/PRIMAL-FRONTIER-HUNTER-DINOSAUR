## A mesh that is drawn many times around the camera. The shader gives every instance its own place, so there is no work per instance here.
class_name FxField
extends MultiMeshInstance3D

var material: ShaderMaterial
var _full: int = 0


static func make(shader: String, mesh_to_draw: Mesh, count: int, params: Dictionary = {}) -> FxField:
	var f := FxField.new()
	f.material = ShaderMaterial.new()
	f.material.shader = load("res://assets/shaders/fx/%s.gdshader" % shader)
	for k: StringName in params:
		f.material.set_shader_parameter(k, params[k])
	f.material_override = f.material
	f.multimesh = MultiMesh.new()
	f.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	f.multimesh.mesh = mesh_to_draw
	f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	f.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	f.ignore_occlusion_culling = true
	f.top_level = true
	f.resize(count)
	return f


## Number of instances for the chosen quality. Filling the buffer once is enough, the transforms never change.
func resize(count: int) -> void:
	if count == _full:
		return
	_full = count
	multimesh.instance_count = count
	var data := PackedFloat32Array()
	data.resize(count * 12)
	for i in count:
		data[i * 12] = 1.0
		data[i * 12 + 5] = 1.0
		data[i * 12 + 10] = 1.0
	if count > 0:
		multimesh.buffer = data


## Draws only a part of the instances, 0..1.
func show_share(share: float) -> void:
	visible = share > 0.004 and _full > 0
	if visible:
		multimesh.visible_instance_count = clampi(int(ceil(_full * share)), 1, _full)


static func quad() -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	return q
