## Photographs every tree from 8 sides and 2 heights for the far impostors. Run through tools/world/bake_impostors.sh.
## Output: .scratch/impostors/<plant>_<variant>_{c,n}.png (16 pictures in a 8 x 2 strip) and frames.json
extends Node

const DIR := "res://assets/models/environment/plants/"
const OUT := "res://.scratch/impostors/"
const SIDES := 8
const ELEVATIONS: Array[float] = [6.0, 36.0]
## Pixels of one picture before it is scaled down in pack_impostors.py
const HIGH := 768

var _view: SubViewport
var _cam: Camera3D
var _plant: MeshInstance3D


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	_view = SubViewport.new()
	_view.transparent_bg = true
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_view.own_world_3d = true
	add_child(_view)
	_cam = Camera3D.new()
	_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	_cam.near = 1.0
	_cam.far = 400.0
	_view.add_child(_cam)
	_plant = MeshInstance3D.new()
	_view.add_child(_plant)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://.scratch/plants/plants.json"))
	var mats: Array[ShaderMaterial] = []
	for kind: String in ["color", "normal"]:
		var m := ShaderMaterial.new()
		m.shader = load("res://assets/shaders/environment/plant_bake_%s.gdshader" % kind)
		m.set_shader_parameter(&"plants_albedo", load("res://assets/textures/environment/plants/plants_albedo.webp"))
		m.set_shader_parameter(&"plants_shape", load("res://assets/textures/environment/plants/plants_shape.webp"))
		mats.append(m)
	var only := OS.get_environment("PLANTS").split(",", false)
	var frames: Dictionary = {}
	if FileAccess.file_exists(OUT + "frames.json"):
		frames = JSON.parse_string(FileAccess.get_file_as_string(OUT + "frames.json"))
	for plant: String in info:
		if info[plant]["role"] == "under" or (not only.is_empty() and not only.has(plant)):
			continue
		for v in (info[plant]["variants"] as Array).size():
			var id := "%s_%d" % [plant, v]
			_plant.mesh = load(DIR + id + "_0.res")
			frames[id] = await _photograph(id, mats)
			print(id, " ", frames[id])
	var f := FileAccess.open(OUT + "frames.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(frames, " "))
	f.close()
	get_tree().quit()


func _photograph(id: String, mats: Array[ShaderMaterial]) -> Dictionary:
	var radius := 0.0
	var low := 0.0
	var high := 0.0
	for p: Vector3 in (_plant.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array):
		radius = maxf(radius, Vector2(p.x, p.z).length())
		high = maxf(high, p.y)
	radius *= 1.01
	high *= 1.005
	var mid := (low + high) * 0.5
	var extents: Array[float] = []
	var strips: Array[Image] = []
	for e: float in ELEVATIONS:
		extents.append(((high - low) * cos(deg_to_rad(e)) + 2.0 * radius * sin(deg_to_rad(e))) * 0.5)
	for m: ShaderMaterial in mats:
		_plant.material_override = m
		var strip: Image = null
		for row in ELEVATIONS.size():
			var tall: float = extents[row] * 2.0
			var wide := clampi(int(HIGH * radius * 2.0 / tall), 64, 1536)
			_view.size = Vector2i(wide, HIGH)
			_cam.size = tall
			_cam.keep_aspect = Camera3D.KEEP_HEIGHT
			for i in SIDES:
				var a := TAU * i / SIDES
				var e := deg_to_rad(ELEVATIONS[row])
				var way := Vector3(cos(a) * cos(e), sin(e), sin(a) * cos(e))
				_cam.look_at_from_position(Vector3(0, mid, 0) + way * 150.0, Vector3(0, mid, 0))
				m.set_shader_parameter(&"bake_right", _cam.global_basis.x)
				_view.render_target_update_mode = SubViewport.UPDATE_ONCE
				await RenderingServer.frame_post_draw
				var img := _view.get_texture().get_image()
				img.convert(Image.FORMAT_RGBA8)
				if strip == null:
					strip = Image.create(SIDES * 512, 2 * HIGH, false, Image.FORMAT_RGBA8)
				# all pictures are squeezed or stretched to the same width, the frame data keeps the real size
				var cell := img.duplicate() as Image
				if wide != 512:
					cell.resize(512, HIGH, Image.INTERPOLATE_TRILINEAR if wide > 512 else Image.INTERPOLATE_BILINEAR)
				strip.blit_rect(cell, Rect2i(0, 0, 512, HIGH), Vector2i(i * 512, row * HIGH))
		strips.append(strip)
	strips[0].save_png(OUT + id + "_c.png")
	strips[1].save_png(OUT + id + "_n.png")
	return {"radius": radius, "mid": mid, "half": extents, "height": high}
