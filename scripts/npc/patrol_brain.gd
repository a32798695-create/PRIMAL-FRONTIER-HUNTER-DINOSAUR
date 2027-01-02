## Member of a patrol or hunting party: keeps its place in the group, halts to look around, fights, runs when the group breaks.
class_name PatrolBrain
extends HumanBrain

var group: PatrolGroup
var fight: HumanFight
var fleeing: bool = false
var _scared_for: float = 0.0
var _blind_for: float = 0.0
## Beaten people lie for a moment, get up and leave.
var _flee_from: Vector3 = Vector3.ZERO


func _init(owner: Human, p_group: PatrolGroup) -> void:
	super(owner)
	group = p_group
	me.went_down.connect(func(_i: DamageInfo) -> void: group.member_down())


func start() -> void:
	me.take_gun(StringName(me.get_meta(&"weapon", "basic_hunting_rifle")))
	if me.gun == null:
		me.take_gun(&"basic_hunting_rifle")
	fight = HumanFight.new(me)
	fight.accuracy = group.accuracy
	fight.bite = group.bite


func think(delta: float) -> void:
	if me.defeated:
		return
	if fleeing:
		if not me.is_moving():
			run_away(null)
		return
	if _blind_for > 0.0:
		_blind_for -= delta
		if _blind_for <= 0.0:
			fight.accuracy = group.accuracy
	if _scared_for > 0.0:
		_scared_for -= delta
		return
	if not fight.over:
		fight.think(delta)
		return
	match group.state:
		PatrolGroup.State.MARCH, PatrolGroup.State.SEARCH:
			me.animator.release()
			var to := group.goal_of(me)
			var away := Vector2(to.x - me.global_position.x, to.z - me.global_position.z).length()
			var close := group.hunting and away < 42.0
			me.animator.gait = &"creep" if close else &"rifle"
			if away > 1.1:
				# a party hurries while it is far away and sneaks for the last part
				var speed := 1.27 if not group.hunting else (1.1 if close else 2.9)
				if me != group.leader():
					speed = clampf(0.9 + away * 0.35, 0.9, Human.RUN)
				me.go(to, speed, 0.7)
		PatrolGroup.State.HALT:
			me.stop()
			me.animator.gait = &"rifle"
			me.animator.hold(&"rifle_look")
		_:
			pass


func on_clip_finished(clip: StringName) -> void:
	if not me.defeated:
		fight.on_clip_finished(clip)


func on_hurt(info: DamageInfo) -> void:
	if is_instance_valid(info.source) and info.source is Node3D:
		group.engage(info.source as Node3D)


func on_threat(threat: Node3D, level: int) -> void:
	if threat != null and level >= 2 and not me.defeated and not fleeing:
		group.engage(threat)


func engage(t: Node3D) -> void:
	me.animator.gait = &"rifle"
	fight.engage(t)
	if randf() < 0.6:
		Audio.play_3d(&"npc.alert", me.eye_position())


## Roars and venom of a player's dinosaur.
func on_status(id: StringName, seconds: float, source: Node3D) -> void:
	if fleeing or me.defeated:
		return
	match id:
		&"panic":
			if randf() < 0.55:
				run_away(source)
				# driven off for good counts like beaten
				Events.npc_defeated.emit(me, source)
				group.member_down()
			else:
				_scared_for = seconds
				fight.finish()
				_run_from(source.global_position if is_instance_valid(source) else group.last_seen, 22.0)
		&"blind":
			fight.accuracy = group.accuracy * 0.12
			_blind_for = maxf(seconds, 2.0)
			me.animator.act(&"scared", 0.2)
			Audio.play_3d(&"npc.hurt", me.eye_position())


func run_away(from: Node3D) -> void:
	fight.finish()
	fleeing = true
	if is_instance_valid(from):
		_flee_from = from.global_position
	_run_from(_flee_from, 45.0)


func _run_from(where: Vector3, far: float) -> void:
	me.animator.release()
	me.animator.gait = &"rifle"
	var out := me.global_position - where
	out.y = 0.0
	out = out.normalized().rotated(Vector3.UP, randf_range(-0.5, 0.5))
	var to := me.global_position + out * far
	for i in 8:
		if WorldInfo.is_walkable(to.x, to.z, 0.6):
			break
		to = me.global_position + out.rotated(Vector3.UP, randf_range(-1.3, 1.3)) * far * 0.8
	me.go(WorldInfo.ground(to), Human.RUN * 1.15, 2.0)
