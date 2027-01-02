## Meshes, materials and distances of all plants. One entry per variant, in the order of data/world/plants.json.
class_name PlantLibrary
extends RefCounted

const INFO := "res://data/world/plants.json"
const MESHES := "res://assets/models/environment/plants/%s_%d.res"
const TEX := "res://assets/textures/environment/plants/"
const SHADERS := "res://assets/shaders/environment/%s.gdshader"
enum Role { TREE, SMALL, UNDER }
## Metres at lod_scale 1 for a tree of 22 m: where the close mesh ends, where the middle mesh ends.
const NEAR_M := 19.0
const MIDDLE_M := 74.0
const SMALL_NEAR_M := 11.0
const SMALL_MIDDLE_M := 46.0
const SMALL_VANISH_M := 210.0
const UNDER_NEAR_M := 12.0
const UNDER_M := 44.0
## How much further than others an undergrowth plant is drawn.
const UNDER_REACH: Dictionary[StringName, float] = {&"flowers": 0.75, &"clover": 0.55, &"reeds": 1.9, &"bush": 1.7, &"tall_grass": 1.15, &"bracken": 1.25, &"horsetail": 1.1}


class Kind:
	extends RefCounted
	var id: StringName
	var species: StringName
	var role: Role
	var height: float
	var radius: float
	var crown: float
	var near_end: float
	var middle_end: float
	var vanish: float
	var meshes: Array[Mesh] = []
	var materials: Array[ShaderMaterial] = []


var kinds: Array[Kind] = []
var impostor: ShaderMaterial = ShaderMaterial.new()
var _info: Array = []


func setup() -> void:
	_info = (load(INFO) as JSON).data
	var albedo: Texture2DArray = load(TEX + "plants_albedo.webp")
	var shape: Texture2DArray = load(TEX + "plants_shape.webp")
	var shared: Dictionary[StringName, Array] = {}
	for e: Dictionary in _info:
		var k := Kind.new()
		k.id = e["id"]
		k.species = e["species"]
		k.role = {"tree": Role.TREE, "small": Role.SMALL, "under": Role.UNDER}[e["role"]]
		k.height = e["height"]
		k.radius = e["radius"]
		k.crown = e["crown"]
		for lod in 2:
			k.meshes.append(load(MESHES % [k.id, lod]))
		if not shared.has(k.species):
			var mats: Array[ShaderMaterial] = []
			var names: Array[String] = ["plant_small", "plant_small"] if k.role == Role.UNDER else ["plant_close", "plant_middle"]
			for n: String in names:
				var m := ShaderMaterial.new()
				m.shader = load(SHADERS % n)
				m.set_shader_parameter(&"plants_albedo", albedo)
				m.set_shader_parameter(&"plants_shape", shape)
				mats.append(m)
			shared[k.species] = mats
		k.materials.assign(shared[k.species])
		kinds.append(k)
	impostor.shader = load(SHADERS % "impostor")
	impostor.set_shader_parameter(&"impostor_albedo", load(TEX + "impostor_albedo.webp"))
	impostor.set_shader_parameter(&"impostor_normal", load(TEX + "impostor_normal.webp"))
	apply_graphics()


func apply_graphics() -> void:
	var scale: float = Settings.graphics(&"lod_scale")
	var view := float(Settings.graphics(&"view_distance_m"))
	var shadow := float(Settings.graphics(&"shadow_distance_m"))
	var size := PackedVector4Array()
	var rect := PackedVector4Array()
	var reach := PackedVector4Array()
	for i in kinds.size():
		var k := kinds[i]
		match k.role:
			Role.TREE:
				var tall := clampf(pow(k.height / 22.0, 0.6), 0.75, 1.75) * scale
				k.near_end = NEAR_M * tall
				k.middle_end = MIDDLE_M * tall
				k.vanish = view
			Role.SMALL:
				k.near_end = SMALL_NEAR_M * scale
				k.middle_end = SMALL_MIDDLE_M * scale
				k.vanish = minf(SMALL_VANISH_M * scale, view)
			Role.UNDER:
				k.near_end = UNDER_NEAR_M * scale
				k.middle_end = UNDER_M * scale * float(UNDER_REACH.get(k.species, 1.0))
				k.vanish = k.middle_end
		var soft := minf(k.near_end * 0.2, 4.0)
		if k.role == Role.UNDER:
			for m: ShaderMaterial in k.materials:
				m.set_shader_parameter(&"fade", Vector4(-2.0, -1.0, k.middle_end * 0.72, k.middle_end))
		else:
			k.materials[0].set_shader_parameter(&"fade", Vector4(-2.0, -1.0, k.near_end - soft, k.near_end))
			k.materials[1].set_shader_parameter(&"fade", Vector4(k.near_end - soft, k.near_end, k.middle_end * 0.86, k.middle_end))
		for m: ShaderMaterial in k.materials:
			m.set_shader_parameter(&"shadow_distance", shadow)
		var e: Dictionary = _info[i]
		if e.has("rect"):
			var r: Array = e["rect"]
			size.append(Vector4(e["reach"], e["mid"], e["mid"] * 2.0, 0.0))
			rect.append(Vector4(r[0], r[1], r[2], r[3]))
			reach.append(Vector4(e["layer"], k.middle_end * 0.86, k.middle_end, k.vanish))
	impostor.set_shader_parameter(&"tree_size", size)
	impostor.set_shader_parameter(&"tree_rect", rect)
	impostor.set_shader_parameter(&"tree_range", reach)
	impostor.set_shader_parameter(&"shadow_distance", shadow)
	impostor.set_shader_parameter(&"view_distance", view)


## Largest distance at which any plant of these roles still needs its mesh.
func farthest(near: bool, under: bool) -> float:
	var out := 0.0
	for k: Kind in kinds:
		if (k.role == Role.UNDER) == under:
			out = maxf(out, k.near_end if near else k.middle_end)
	return out
