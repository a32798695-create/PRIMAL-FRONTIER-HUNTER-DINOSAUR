## Books the deeds of the player's dinosaur. Child of the Missions autoload.
class_name DinoIncome
extends Node


func _ready() -> void:
	Events.dino_activity_done.connect(_on_activity)
	Events.dinosaur_downed.connect(_on_downed)
	Events.npc_defeated.connect(_on_npc_defeated)
	Events.coins_changed.connect(_on_coins)


func _on_activity(kind: StringName, _at: Vector3) -> void:
	if Game.mode == Game.MODE_DINOSAUR:
		_pay(DinoRewards.activity(kind, _tier(), Profile.freshness.factor(StringName("do." + str(kind)))), StringName("do." + str(kind)), &"dino_" + str(kind))


func _on_downed(dinosaur: Node3D, info: DamageInfo) -> void:
	if Game.mode != Game.MODE_DINOSAUR or info == null or not info.is_from_player():
		return
	var d := dinosaur.get(&"data") as DinosaurData
	if d == null:
		return
	var key := StringName("prey." + str(d.id))
	var alpha := str(dinosaur.get(&"variant")) == "alpha"
	_pay(DinoRewards.prey(d, _tier(), alpha, Profile.freshness.factor(key)), key, "dino_prey")
	if alpha:
		Profile.add_stat(&"dino_duels")


func _on_npc_defeated(npc: Node3D, by: Node) -> void:
	if Game.mode == Game.MODE_DINOSAUR and is_instance_valid(by) and by.is_in_group(&"player") and is_instance_valid(npc):
		_pay(DinoRewards.human(Profile.freshness.factor(&"prey.human")), &"prey.human", "dino_humans")


func _pay(reward: Dictionary, freshness_key: StringName, stat: String) -> void:
	Profile.add_stat(StringName(stat))
	Profile.freshness.record(freshness_key)
	Profile.add_coins(reward["coins"], &"dinosaur")
	Profile.add_xp(reward["xp"])


## Growth stages are bought from what this animal has earned itself.
func _on_coins(_total: int, delta: int, _reason: StringName) -> void:
	if delta > 0 and Game.mode == Game.MODE_DINOSAUR and Profile.selected_dinosaur != &"":
		Profile.add_stat(StringName("dino_coins." + str(Profile.selected_dinosaur)), delta)


func _tier() -> int:
	var d := Db.dinosaur(Profile.selected_dinosaur)
	return d.tier if d != null else 0
