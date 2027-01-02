## Takes the pictures of weapons (512 x 256, seen from the side) and animals (512 x 512, portrait) from the real models. Run:
##   tools/common/shot.sh tools/ui/pictures.json 640x360          PICTURES="classic_rifle velociraptor" in front: only these
## Models that do not exist yet are left out; the interface shows a line icon for them.
extends Control

## The capture tool waits for this signal.
signal ready_to_play()

const WEAPONS := "res://assets/icons/weapons/"
const ANIMALS := "res://assets/icons/dinosaurs/"

## Done so far, printed at the end.
var made: PackedStringArray = []

var _studio: UiPreview3D


func _ready() -> void:
	_studio = UiPreview3D.new()
	_studio.size = Vector2(1120, 840)
	_studio.clip_contents = false
	add_child(_studio)
	# The capture tool keeps the renderer off while a scene loads, but pictures are what this scene is about.
	RenderingServer.render_loop_enabled = true
	_studio.rest()
	await render_all(Array(OS.get_environment("PICTURES").split(" ", false)))
	ready_to_play.emit()


## only: ids to take again, empty for all.
func render_all(only: Array = []) -> void:
	for w: WeaponData in Db.weapons:
		if ResourceLoader.exists(w.scene_path) and (only.is_empty() or String(w.id) in only):
			await _take_weapon(w)
	for d: DinosaurData in Db.dinosaurs:
		if ResourceLoader.exists(d.scene_path) and (only.is_empty() or String(d.id) in only):
			await _take_animal(d)
	print("pictures: ", ", ".join(made))


func _take_weapon(w: WeaponData) -> void:
	_studio.set_process(true)
	_studio.show_weapon(w)
	await _loaded()
	var img := await _photo(-PI * 0.5 + 0.16, 0.10, 1.02, Vector3.INF, 2.3)
	_save(img, Vector2i(512, 256), 8, WEAPONS + w.id + ".png")


func _take_animal(d: DinosaurData) -> void:
	_studio.set_process(true)
	_studio.show_dinosaur(d)
	await _loaded()
	var animal := _studio.subject()
	if animal == null:
		return
	# Let the breathing pose settle before the head is measured.
	for i: int in 20:
		await get_tree().process_frame
	var tall := 2.0
	var head := Vector3(0, 1.4, -1.0)
	if animal.has_method(&"get_aabb_size"):
		tall = (animal.call(&"get_aabb_size") as Vector3).y
	if animal.has_method(&"head_position"):
		head = animal.get_parent_node_3d().to_local(animal.call(&"head_position") as Vector3)
	# Head, neck and shoulders from the front quarter: the camera aims a little behind the skull.
	var skull := clampf(tall * 0.34, 0.25, 1.6)
	var aim := head + Vector3(0, -skull * 0.22, -skull * 0.12)
	var zoom := skull * 2.3 / _studio.frame_height()
	var img := await _photo(PI + deg_to_rad(52.0), 0.03, zoom, aim, 1.5)
	_save(img, Vector2i(512, 512), 0, ANIMALS + d.id + ".png")


func _photo(yaw: float, tilt: float, zoom: float, aim: Vector3, exposure: float) -> Image:
	var img: Image
	for i: int in 12:
		# Materials are compiled while the first frames are drawn; an empty picture means: not yet.
		img = await _studio.photograph(yaw, tilt, zoom, aim, exposure)
		if img.get_used_rect().size.x > 40 and i > 0:
			break
	return img


func _loaded() -> void:
	for i: int in 2000:
		await get_tree().process_frame
		if _studio.has_model():
			break
	for i: int in 3:
		await get_tree().process_frame


## margin 0: the middle square of the picture with a soft lower edge; otherwise the content is cut out and fitted.
func _save(img: Image, target: Vector2i, margin: int, path: String) -> void:
	if img.get_used_rect().size.x < 20:
		push_error("pictures: nothing to see for " + path)
		return
	img.convert(Image.FORMAT_RGBA8)
	_straighten(img)
	if margin > 0:
		img = img.get_region(img.get_used_rect().grow(4).intersection(Rect2i(Vector2i.ZERO, img.get_size())))
		var inner := Vector2(target - Vector2i(margin, margin) * 2)
		var s := minf(inner.x / img.get_width(), inner.y / img.get_height())
		img.resize(maxi(int(img.get_width() * s), 1), maxi(int(img.get_height() * s), 1), Image.INTERPOLATE_LANCZOS)
		var out := Image.create_empty(target.x, target.y, false, Image.FORMAT_RGBA8)
		out.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), (target - img.get_size()) / 2)
		img = out
	else:
		var side := mini(img.get_width(), img.get_height())
		img = img.get_region(Rect2i((img.get_width() - side) / 2, (img.get_height() - side) / 2, side, side))
		img.resize(target.x, target.y, Image.INTERPOLATE_LANCZOS)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path.get_base_dir()))
	img.save_png(ProjectSettings.globalize_path(path))
	made.append(path.get_file())
	print("picture: %s  used %s" % [path.get_file(), img.get_used_rect()])


## The view delivers colours multiplied by alpha; a PNG wants them plain.
func _straighten(img: Image) -> void:
	var data := img.get_data()
	for i: int in range(0, data.size(), 4):
		var a := data[i + 3]
		if a > 0 and a < 255:
			for c: int in 3:
				data[i + c] = mini(data[i + c] * 255 / a, 255)
	img.set_data(img.get_width(), img.get_height(), false, Image.FORMAT_RGBA8, data)
