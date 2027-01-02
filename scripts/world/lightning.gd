## One stroke of lightning between the clouds and the ground: a jagged ribbon with branches that flickers and is gone.
class_name Lightning
extends MeshInstance3D

const TOP_M := 430.0
const LIFE_S := 0.42

var strength: float = 1.0
var _age: float = 0.0
var _mat := ShaderMaterial.new()


## ground: where it strikes; eye: the ribbon is turned to this point.
static func strike(parent: Node, ground: Vector3, eye: Vector3, power: float) -> Lightning:
	var l := Lightning.new()
	l.strength = power
	l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	l._mat.shader = load("res://assets/shaders/environment/lightning.gdshader")
	l.material_override = l._mat
	l._build(ground, eye)
	parent.add_child(l)
	return l


## 0..1 over the life of a stroke: a hard first flash, two weaker ones after it.
static func pulse(age: float) -> float:
	if age < 0.0 or age > LIFE_S:
		return 0.0
	var second := exp(-pow((age - 0.15) / 0.035, 2.0)) * 0.75
	var third := exp(-pow((age - 0.27) / 0.045, 2.0)) * 0.45
	return clampf(exp(-age * 17.0) + second + third, 0.0, 1.0)


func _process(delta: float) -> void:
	_age += delta
	if _age > LIFE_S:
		queue_free()
		return
	_mat.set_shader_parameter(&"power", pulse(_age) * strength)


func _build(ground: Vector3, eye: Vector3) -> void:
	var rng := RandomNumberGenerator.new()
	rng.randomize()
	var top := ground + Vector3(rng.randf_range(-90, 90), TOP_M, rng.randf_range(-90, 90))
	var main := _jag(top, ground, 6, 42.0, rng)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var far := eye.distance_to(ground)
	var wide := clampf(far * 0.011, 1.2, 9.0)
	_ribbon(st, main, eye, wide, 1.0, 1.0)
	for i in rng.randi_range(4, 7):
		var k := rng.randi_range(8, main.size() - 18)
		var way := (main[k + 1] - main[k]).normalized()
		way = (way + Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.5, 0.1), rng.randf_range(-1, 1)) * 0.9).normalized()
		var branch := _jag(main[k], main[k] + way * rng.randf_range(50.0, 150.0), 4, 16.0, rng)
		_ribbon(st, branch, eye, wide * 0.55, 0.55, 0.05)
	mesh = st.commit()


func _jag(a: Vector3, b: Vector3, depth: int, amount: float, rng: RandomNumberGenerator) -> PackedVector3Array:
	var pts := PackedVector3Array([a, b])
	for level in depth:
		var out := PackedVector3Array()
		for i in pts.size() - 1:
			out.append(pts[i])
			out.append((pts[i] + pts[i + 1]) * 0.5 + Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.4, 0.4), rng.randf_range(-1, 1)) * amount)
		out.append(pts[pts.size() - 1])
		pts = out
		amount *= 0.52
	return pts


func _ribbon(st: SurfaceTool, pts: PackedVector3Array, eye: Vector3, width: float, from: float, to: float) -> void:
	for i in pts.size() - 1:
		var side0 := (pts[i + 1] - pts[i]).cross(eye - pts[i]).normalized() * width * 0.5
		var t0 := float(i) / (pts.size() - 1)
		var t1 := float(i + 1) / (pts.size() - 1)
		var corners: Array[Array] = [[pts[i] - side0, 0.0, t0], [pts[i] + side0, 1.0, t0], [pts[i + 1] + side0, 1.0, t1], [pts[i] - side0, 0.0, t0], [pts[i + 1] + side0, 1.0, t1], [pts[i + 1] - side0, 0.0, t1]]
		for c: Array in corners:
			st.set_color(Color(1, 1, 1, lerpf(from, to, c[2])))
			st.set_uv(Vector2(c[1], c[2]))
			st.add_vertex(c[0])
