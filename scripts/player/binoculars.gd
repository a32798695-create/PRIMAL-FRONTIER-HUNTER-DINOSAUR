## Binoculars: three steps of zoom, a breath of sway, and the habit of naming what one sees.
##
## An animal that stays near the middle of the picture for a moment is identified: it gets a marker on map and compass and counts as spotted.
## Small and distant animals need more zoom. The HUD draws the optics, this class moves the camera and keeps the list.
class_name Binoculars
extends Node

const ZOOMS: Array[float] = [4.0, 8.0, 12.0]
const RAISE_TIME := 0.32
## The picture changes to the optics when they are this close to the eyes.
const THROUGH := 0.72
const TAG_RANGE := 700.0
const TAG_TIME := 0.55
const TAG_LIFE := 300.0
const MAX_TAGS := 10
const SCAN_INTERVAL := 0.1
## An animal must fill this share of the picture to be recognised.
const MIN_SHARE := 0.045
const TIER_COLORS: Array[Color] = [Color("a9b88a"), Color("d9c48a"), Color("e0a24a"), Color("c8553d")]

var active: bool = false
var zoom_step: int = 0
## 0 hanging on the strap, 1 at the eyes.
var raised: float = 0.0
var looking: bool = false

var _body: CharacterBody3D
var _head: HunterCamera
var _motor: HunterMotor
var _vitals: HunterVitals
var _scan_in: float = 0.0
## instance id -> seconds in view
var _seen: Dictionary = {}
## instance id -> seconds left
var _tags: Dictionary = {}
var _settle: float = 0.0


func setup(body: CharacterBody3D, head: HunterCamera, motor: HunterMotor, vitals: HunterVitals) -> void:
	_body = body
	_head = head
	_motor = motor
	_vitals = vitals


func toggle() -> void:
	set_active(not active)


func set_active(on: bool) -> void:
	if on == active or (on and _motor.swimming):
		return
	active = on
	Audio.play_2d(&"player.binoculars", -4.0, 1.0 if on else 0.92)


func zoom() -> float:
	return ZOOMS[zoom_step]


## Returns true when the event was meant for the optics.
func handle_input(event: InputEvent) -> bool:
	if not active:
		return false
	var step := 0
	if event.is_action_pressed(&"weapon_next") or event.is_action_pressed(&"aim"):
		step = 1
	elif event.is_action_pressed(&"weapon_prev"):
		step = -1
	if step != 0:
		zoom_step = posmod(zoom_step + step, ZOOMS.size())
		_seen.clear()
		Haptics.tick()
		if looking:
			Audio.play_2d(&"player.binoculars", -14.0, 1.5)
			Events.binoculars_changed.emit(true, zoom())
		return true
	return event.is_action(&"fire") or event.is_action(&"reload")


## Runs after the weapons, because it overrides what they want from the camera.
func update(delta: float, can_act: bool) -> void:
	if active and (not can_act or _motor.swimming or _motor.sprinting):
		set_active(false)
	raised = move_toward(raised, 1.0 if active else 0.0, delta / RAISE_TIME)
	var through := active and raised >= THROUGH
	if through != looking:
		looking = through
		_settle = 0.35
		_seen.clear()
		Events.binoculars_changed.emit(looking, zoom() if looking else 1.0)
	if looking:
		_settle = maxf(_settle - delta, 0.0)
		_motor.aiming = true
		_head.aim_blend = 1.0
		_head.target_fov = fov_for(zoom())
		_head.fov_speed = 40.0 if _settle > 0.15 else 13.0
		var unrest := (0.55 if _motor.crouched else 1.0) * (1.0 + clampf(_motor.ground_speed / HunterMotor.WALK_SPEED, 0.0, 1.5) * 1.6) * (1.0 + _vitals.fatigue() * 1.5)
		_head.sway_deg = _head.target_fov * 0.011 * unrest
	_scan_in -= delta
	if _scan_in <= 0.0:
		_scan_in = SCAN_INTERVAL
		if looking and _settle <= 0.0:
			_scan()
		_age_tags()


static func fov_for(magnification: float) -> float:
	return rad_to_deg(2.0 * atan(tan(deg_to_rad(HunterCamera.BASE_FOV) * 0.5) / magnification))


# --- naming animals -------------------------------------------------------------------------------

func _scan() -> void:
	var eye := _head.camera.global_position
	var ahead := -_head.camera.global_basis.z
	var view := deg_to_rad(_head.camera.fov)
	for n: Node in get_tree().get_nodes_in_group(&"dinosaurs"):
		var d := n as Node3D
		if d == null or not d.is_visible_in_tree() or d.get(&"data") == null:
			continue
		var id := d.get_instance_id()
		if recognisable(d, eye, ahead, view):
			_seen[id] = float(_seen.get(id, 0.0)) + SCAN_INTERVAL
			if float(_seen[id]) >= TAG_TIME:
				_tag(d)
		elif _seen.has(id):
			_seen[id] = maxf(float(_seen[id]) - SCAN_INTERVAL, 0.0)


func recognisable(d: Node3D, eye: Vector3, ahead: Vector3, view: float) -> bool:
	var data := d.get(&"data") as DinosaurData
	var middle := d.global_position + Vector3.UP * data.height_m * 0.55
	var to := middle - eye
	var distance := to.length()
	if distance > TAG_RANGE or distance < 1.0:
		return false
	var half := data.length_m * 0.5 / distance
	if ahead.angle_to(to) > view * 0.33 + half * 0.5 or half * 2.0 / view < MIN_SHARE:
		return false
	# the back or the chest in clear view is enough
	var space := _body.get_world_3d().direct_space_state
	for h: float in [0.55, 0.95]:
		var q := PhysicsRayQueryParameters3D.create(eye, d.global_position + Vector3.UP * data.height_m * h, 1, [_body.get_rid()])
		var hit := space.intersect_ray(q)
		if hit.is_empty() or (hit["position"] as Vector3).distance_to(eye) > distance - data.length_m:
			return true
	return false


func _tag(d: Node3D) -> void:
	var id := d.get_instance_id()
	var fresh := not _tags.has(id)
	_tags[id] = TAG_LIFE
	_seen[id] = 0.0
	if not fresh:
		return
	while _tags.size() > MAX_TAGS:
		untag(_tags.keys()[0])
	var data := d.get(&"data") as DinosaurData
	var variant := StringName(str(d.get(&"variant"))) if d.get(&"variant") != null else &""
	var t := Db.territory(WorldInfo.territory(d.global_position.x, d.global_position.z))
	var worth := HuntRewards.estimate(data, variant, Profile.freshness.factor(data.id), t == null or Profile.level >= t.required_level)
	Game.set_marker(_marker(id), {
		"node": d, "icon": &"dinosaur", "label": data.display_name, "color": TIER_COLORS[clampi(data.tier, 0, 3)], "kind": &"animal", "species": data.id,
		"tier": data.tier, "variant": variant, "state": _state_of(d), "trophy_min": worth.x, "trophy_max": worth.y,
	})
	Haptics.tick()
	Audio.play_2d(&"player.binoculars", -12.0, 1.9)
	Events.dinosaur_spotted.emit(data.id, d)


func untag(id: int) -> void:
	_tags.erase(id)
	Game.clear_marker(_marker(id))


func tagged() -> Array:
	return _tags.keys()


func clear() -> void:
	for id: int in _tags.keys():
		untag(id)
	_seen.clear()
	set_active(false)


func _age_tags() -> void:
	for id: int in _tags.keys():
		_tags[id] = float(_tags[id]) - SCAN_INTERVAL
		var d := instance_from_id(id) as Node3D
		if d == null or not d.is_inside_tree() or float(_tags[id]) <= 0.0 or (d.has_method(&"is_alive") and not d.call(&"is_alive")):
			untag(id)
		elif Game.markers.has(_marker(id)):
			(Game.markers[_marker(id)] as Dictionary)["state"] = _state_of(d)


static func _state_of(d: Node3D) -> StringName:
	return StringName(str(d.call(&"state_name"))) if d.has_method(&"state_name") else &""


static func _marker(id: int) -> StringName:
	return StringName("tag_%d" % id)
