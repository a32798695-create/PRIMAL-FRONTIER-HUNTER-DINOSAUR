## Member of a patrol or hunting party: keeps its place in the group, halts to look around, fights, runs when the group breaks.
class_name PatrolBrain
extends HumanBrain

var group: PatrolGroup
var fight: HumanFight
var fleeing: bool = false
## Beaten people lie for a moment, get up and leave.
var _down_left: float = -1.0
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
	if not fight.over:
		fight.think(delta)
		return
	match group.state:
		PatrolGroup.State.MARCH, PatrolGroup.State.SEARCH:
			me.animator.release()
			me.animator.gait = &"creep" if group.hunting else &"rifle"
			var to := group.goal_of(me)
			var away := Vector2(to.x - me.global_position.x, to.z - me.global_position.z).length()
			if away > 1.1:
				var speed := 1.27 if not group.hunting else 1.5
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


func run_away(from: Node3D) -> void:
	fight.finish()
	fleeing = true
	if is_instance_valid(from):
		_flee_from = from.global_position
	me.animator.release()
	me.animator.gait = &"rifle"
	var out := me.global_position - _flee_from
	out.y = 0.0
	out = out.normalized().rotated(Vector3.UP, randf_range(-0.5, 0.5))
	var to := me.global_position + out * 45.0
	for i in 8:
		if WorldInfo.is_walkable(to.x, to.z, 0.6):
			break
		to = me.global_position + out.rotated(Vector3.UP, randf_range(-1.3, 1.3)) * 35.0
	me.go(WorldInfo.ground(to), Human.RUN * 1.15, 2.0)
