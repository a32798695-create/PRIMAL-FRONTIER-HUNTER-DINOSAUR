## A mission the player can see or has accepted: template plus live progress.
class_name MissionInstance
extends RefCounted

enum State { AVAILABLE, ACTIVE, COMPLETED, CLAIMED, FAILED }

var uid: int = 0
var data: MissionData
var state: State = State.AVAILABLE
var progress: int = 0
var goal: int = 1
## Rewards may differ from the template (daily scaling, bonuses).
var reward_coins: int = 0
var reward_xp: int = 0
var time_left: float = 0.0
## Search area or destination in the world; Vector3.INF when the mission has no place.
var location: Vector3 = Vector3.INF
var location_radius: float = 0.0
var extra: Dictionary = {}


static func from_data(d: MissionData) -> MissionInstance:
	var m := MissionInstance.new()
	m.data = d
	m.goal = maxi(d.count, 1)
	m.reward_coins = d.reward_coins
	m.reward_xp = d.reward_xp
	m.time_left = d.time_limit_s
	return m


func ratio() -> float:
	return clampf(float(progress) / float(maxi(goal, 1)), 0.0, 1.0)


func is_active() -> bool:
	return state == State.ACTIVE
