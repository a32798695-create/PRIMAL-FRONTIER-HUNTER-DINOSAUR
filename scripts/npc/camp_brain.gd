## Everyday life in a camp: work, carry crates, talk, rest at the fire, sleep in the tents, greet the hunter, hide from big animals.
class_name CampBrain
extends HumanBrain

enum Mode { THINKING, GOING, TURNING, DOING, SITTING_DOWN, SITTING, CRATE, SHELTER, INSIDE, FIGHT, GREET }

const KINDS: Dictionary = {
	&"worker": [&"hammer", &"saw", &"dig", &"chop", &"crate_from", &"kneel", &"hammer", &"saw", &"idle"],
	&"researcher": [&"table", &"kneel", &"look", &"idle", &"table"],
	&"hunter": [&"look", &"idle", &"sit", &"kneel"],
	&"ranger": [&"look", &"idle"],
	&"trader": [&"trade"],
}
const CLIPS: Dictionary = {
	&"hammer": [&"hammer"], &"saw": [&"saw"], &"dig": [&"dig"], &"chop": [&"chop"], &"kneel": [&"kneel_work"],
	&"table": [&"idle_shift", &"look_around", &"talk_b"], &"look": [&"look_around"], &"idle": [&"idle", &"idle_shift", &"talk_b"],
	&"trade": [&"idle", &"idle_shift", &"talk_b"],
}
## Way of the hips from the edge of the seat to its middle while sitting down.
const SEAT_DEPTH := 0.30
const TALK: Array = [&"talk_a", &"talk_b", &"talk_c"]

var camp: Camp
var mode: Mode = Mode.THINKING
var spot: Dictionary = {}
var fight: HumanFight
var prop: HandProp

var _left: float = 0.0
var _greet_wait: float = 0.0
var _calm_wait: float = 0.0
var _rain_shelter: bool = false
var _threat: Node3D


func _init(owner: Human, home: Camp) -> void:
	super(owner)
	camp = home


func start() -> void:
	if me.role in [&"hunter", &"ranger"]:
		me.take_gun(&"classic_rifle" if me.role == &"hunter" else &"basic_hunting_rifle")
		if me.gun == null:
			me.take_gun(&"basic_hunting_rifle")
		fight = HumanFight.new(me)
	prop = HandProp.attach(me.skeleton)
	if _wants_shelter() and me.role != &"ranger":
		_go_inside()
		return
	# appears already busy, nobody walks in from nowhere
	_choose()
	if not spot.is_empty():
		me.stop()
		me.global_position = WorldInfo.ground(spot["position"])
		me.global_rotation.y = spot["yaw"]
		_begin()
		if spot["kind"] == &"sit":
			on_clip_finished(&"sit_down")


func think(delta: float) -> void:
	_greet_wait -= delta
	_left -= delta
	match mode:
		Mode.FIGHT:
			fight.think(delta)
			if fight.over:
				_calm_down()
		Mode.SHELTER:
			_hide(delta)
		Mode.INSIDE:
			if not _wants_shelter() and _left < 0.0:
				me.set_indoors(false)
				_choose()
		Mode.THINKING:
			if _left < 0.0:
				_choose()
		Mode.TURNING:
			if me.yaw_error() < 0.06 or _left < 0.0:
				_begin()
		Mode.DOING, Mode.SITTING:
			_notice_player()
			if _left < 0.0:
				_finish_activity()
		Mode.GREET:
			if _left < 0.0:
				me.look.attention = 0.0
				me.animator.release()
				_choose()


func on_arrived() -> void:
	match mode:
		Mode.GOING:
			mode = Mode.TURNING
			_left = 2.5
			me.face(spot["yaw"])
		Mode.CRATE:
			_put_crate_down()
		Mode.SHELTER:
			me.animator.hold(&"cower")
		Mode.INSIDE:
			me.set_indoors(true)


func on_stuck() -> void:
	if mode == Mode.INSIDE:
		me.set_indoors(true)
	elif mode == Mode.SHELTER:
		on_arrived()
	else:
		_leave_spot()
		_wait(1.0)


func on_clip_finished(clip: StringName) -> void:
	if mode == Mode.FIGHT:
		fight.on_clip_finished(clip)
		return
	match clip:
		&"sit_down":
			mode = Mode.SITTING
			me.animator.hold(&"sit_talk" if randf() < 0.5 else &"sit", 0.7)
		&"sit_up":
			me.set_lift(0.0)
			me.shift(WorldInfo.ground(me.global_position - me.global_basis.z * SEAT_DEPTH * 0.9), 0.25)
			_leave_spot()
			_choose()
		&"pick_up":
			if mode == Mode.CRATE:
				_leave_spot()
				_choose()
			else:
				_carry_crate()
		&"wave":
			me.animator.move(0.0)


func on_threat(threat: Node3D, level: int) -> void:
	if threat == null or me.defeated:
		_threat = null
		return
	_threat = threat
	if mode == Mode.INSIDE and me.indoors:
		return
	if fight != null and me.gun != null:
		if level >= 2 and mode != Mode.FIGHT:
			_stand_up_now()
			mode = Mode.FIGHT
			fight.engage(threat)
			Audio.play_3d(&"npc.alert", me.eye_position())
		return
	if mode == Mode.SHELTER:
		return
	_calm_wait = randf_range(6.0, 13.0)
	if level >= 2:
		_stand_up_now()
		mode = Mode.SHELTER
		me.go(camp.shelter_from(me.global_position, threat.global_position), Human.RUN * randf_range(0.95, 1.1), 0.6)
		Audio.play_3d(&"npc.shout", me.eye_position())
	else:
		me.look.target = HumanFight.centre_of(threat)
		me.look.attention = 1.0


func on_hurt(info: DamageInfo) -> void:
	if is_instance_valid(info.source) and info.source is Node3D:
		on_threat(info.source as Node3D, 2)


func on_friendly_fire() -> void:
	if mode in [Mode.SHELTER, Mode.INSIDE, Mode.FIGHT]:
		return
	_stand_up_now()
	mode = Mode.SHELTER
	_calm_wait = 5.0
	me.go(camp.shelter_from(me.global_position, Game.player_position()), Human.RUN, 0.6)
	Audio.play_3d(&"npc.shout", me.eye_position())


func can_talk() -> bool:
	return mode in [Mode.DOING, Mode.SITTING, Mode.THINKING, Mode.GREET] and not me.indoors and not me.defeated


# --- Activities -----------------------------------------------------------------------------------------------------

func _choose() -> void:
	_leave_spot()
	if _wants_shelter() and me.role != &"ranger" and not (me.role == &"hunter" and randf() < 0.5):
		_go_inside()
		return
	var kinds: Array = KINDS[me.role]
	var evening := Climate.time_of_day > 18.5 or Climate.time_of_day < 5.5
	if evening and me.role != &"trader" and randf() < 0.65:
		kinds = [&"sit"]
	elif randf() < 0.2 and me.role != &"trader":
		kinds = [&"sit"]
	elif randf() < 0.6 and me.role != &"trader":
		kinds = [kinds.pick_random()]
	spot = camp.take(kinds, me)
	if spot.is_empty():
		spot = camp.take(KINDS[me.role], me)
	if spot.is_empty():
		_wait(randf_range(3.0, 6.0))
		return
	mode = Mode.GOING
	var slow := randf() < 0.45
	me.go(_standing_place(spot), 0.95 if slow else Human.WALK * randf_range(0.95, 1.12), 0.18)


## Where to stand for a place: seats are entered from the front.
func _standing_place(s: Dictionary) -> Vector3:
	var p: Vector3 = s["position"]
	return p if s["kind"] != &"sit" else p + Basis(Vector3.UP, float(s["yaw"])) * Vector3(0, 0, -SEAT_DEPTH)


func _begin() -> void:
	mode = Mode.DOING
	_left = randf_range(16.0, 42.0)
	var kind: StringName = spot["kind"]
	prop.show_for(kind)
	match kind:
		&"sit":
			mode = Mode.SITTING_DOWN
			var lift := clampf(float(spot.get("height", 0.45)) - 0.45, -0.12, 0.25)
			me.set_lift(lift)
			me.shift(WorldInfo.ground(spot["position"]) + Vector3.UP * lift, 0.25)
			me.animator.act(&"sit_down", 0.25)
			_left = randf_range(25.0, 70.0)
		&"crate_from":
			me.animator.act(&"pick_up")
		&"look":
			me.animator.hold(&"rifle_look" if me.gun != null else &"look_around")
		_:
			if spot.has("pair"):
				_talk()
			elif me.gun == null or kind == &"kneel":
				me.animator.hold((CLIPS.get(kind, CLIPS[&"idle"]) as Array).pick_random())


## Two people at a pair of places look at each other and take turns.
func _talk() -> void:
	var other := camp.partner_spot(spot)
	if me.gun == null:
		me.animator.hold(TALK.pick_random())
	var friend: Human = other.get("user") if not other.is_empty() else null
	if is_instance_valid(friend):
		me.look.target = friend.eye_position()
		me.look.attention = 0.8


func _carry_crate() -> void:
	var to := camp.take([&"crate_to"], me)
	if to.is_empty():
		_leave_spot()
		_choose()
		return
	camp.give_back(spot)
	spot = to
	mode = Mode.CRATE
	me.animator.gait = &"crate"
	prop.show_for(&"crate")
	me.go(spot["position"], 0.95, 0.18)


func _put_crate_down() -> void:
	me.face(spot["yaw"])
	prop.show_for(&"")
	me.animator.gait = &"plain"
	me.animator.act(&"pick_up", 0.35)


func _finish_activity() -> void:
	me.look.attention = 0.0
	prop.show_for(&"")
	if mode == Mode.SITTING:
		mode = Mode.SITTING_DOWN
		me.animator.act(&"sit_up", 0.4)
		return
	me.animator.release()
	_choose()


func _leave_spot() -> void:
	camp.give_back(spot)
	spot = {}
	prop.show_for(&"")
	if me.gun == null:
		me.animator.gait = &"plain"


func _stand_up_now() -> void:
	me.set_lift(0.0)
	_leave_spot()
	me.animator.release()
	me.look.attention = 0.0


func _wait(seconds: float) -> void:
	mode = Mode.THINKING
	_left = seconds
	me.animator.release()


func _go_inside() -> void:
	_stand_up_now()
	mode = Mode.INSIDE
	_left = randf_range(5.0, 40.0)
	if me.is_inside_tree() and me.global_position.distance_to(camp.center) < camp.radius * 2.0:
		me.go(camp.shelters.pick_random(), Human.WALK, 0.5)
	else:
		me.set_indoors(true)


func _wants_shelter() -> bool:
	return Climate.time_of_day > 22.0 or Climate.time_of_day < 5.5 or Climate.weather == &"storm"


func _hide(delta: float) -> void:
	_calm_wait -= delta
	if is_instance_valid(_threat) and _threat.global_position.distance_to(me.global_position) < 32.0:
		_calm_wait = maxf(_calm_wait, 6.0)
	if _calm_wait < 0.0:
		_calm_down()


func _calm_down() -> void:
	_threat = null
	me.animator.release()
	me.look.attention = 0.0
	_wait(randf_range(0.5, 2.0))


func _notice_player() -> void:
	if Game.mode != Game.MODE_HUNTER or not Game.has_player():
		return
	var away := me.global_position.distance_to(Game.player.global_position)
	if away < 4.5 and spot.get("kind") in [&"idle", &"look", &"table", &"trade", &"sit"]:
		me.look.target = Game.player.global_position + Vector3.UP * 1.6
		me.look.attention = 1.0
		if _greet_wait < 0.0 and mode == Mode.DOING and me.gun == null:
			_greet_wait = 90.0
			me.face_point(Game.player.global_position)
			me.animator.act(&"wave", 0.35)
			Audio.play_3d(&"npc.greet", me.eye_position())
			mode = Mode.GREET
			_left = 5.0
	elif not spot.has("pair"):
		me.look.attention = 0.0
