## Feet meeting the ground: sound, dust or mud, prints for the tracker, and a trembling ground under the giants.
class_name DinoSteps
extends RefCounted

var _body: Dinosaur
var _last: float = 0.0
var _bones: Dictionary = {}


func _init(body: Dinosaur) -> void:
	_body = body
	for leg: StringName in body.rig.foot_bones:
		_bones[leg] = body.skeleton.find_bone(body.rig.foot_bones[leg])


## phase runs 0..1 over one stride; each leg lands at its own moment of it.
func update(phase: float, running: bool) -> void:
	var clip: StringName = &"run" if running else &"walk"
	var info: Dictionary = _body.rig.clips[clip]
	var steps: Dictionary = info.get("steps", {})
	var length := float(info["length"])
	for leg: StringName in steps:
		var t := fposmod(float(steps[leg]) / length, 1.0)
		if fposmod(phase - t, 1.0) < fposmod(_last - t, 1.0) and fposmod(phase - t, 1.0) < 0.5:
			land(leg, 1.0 if running else 0.6)
	_last = phase


func land(leg: StringName, force: float) -> void:
	var bone: int = _bones.get(leg, -1)
	if bone < 0:
		return
	var p := _body.skeleton.global_transform * _body.skeleton.get_bone_global_pose(bone).origin
	p.y = WorldInfo.height(p.x, p.z)
	var d := _body.data
	var heavy := clampf(pow(d.mass_kg / 9000.0, 0.45), 0.05, 2.2) * _body.body_scale
	var far := _body.camera_distance
	var id: StringName = d.id
	if far < 22.0 + 60.0 * heavy:
		Audio.play_3d(StringName("dino.%s.step" % id), p, linear_to_db(clampf(force * (0.35 + heavy * 0.5), 0.05, 1.3)), randf_range(0.93, 1.07))
	var depth := WorldInfo.water_depth(p.x, p.z)
	if depth > 0.06:
		if far < 60.0 and depth < _body.rig.hip_height * _body.body_scale:
			Fx.spawn(&"dino_splash", Vector3(p.x, p.y + depth, p.z), Vector3.UP, clampf(d.footprint_size * 1.6, 0.35, 1.9) * (0.5 + 0.5 * force))
	elif not _body.swimming:
		Events.footprint_made.emit(p, _body.global_rotation.y, id, d.footprint_size * _body.body_scale, _body)
		if far < 70.0 and (force > 0.8 or heavy > 0.45):
			var wet := Climate.wetness > 0.55 or WorldInfo.surface(p.x, p.z) == &"mud"
			Fx.spawn(&"dino_step_mud" if wet else &"dino_step_dust", p, Vector3.UP, clampf(d.footprint_size * 1.9, 0.35, 2.4) * (0.6 + 0.6 * force))
	if heavy > 0.7 and far < 45.0:
		Events.camera_shake.emit(0.11 * heavy * force, 0.28, p)
	if heavy > 0.5 and force > 0.8:
		Events.noise_emitted.emit(p, 26.0 * heavy, _body, &"footstep")
