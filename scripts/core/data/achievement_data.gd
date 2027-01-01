## One achievement / long-term goal. One .tres each in res://data/achievements/.
class_name AchievementData
extends Resource

@export var id: StringName
@export var order: int = 0
@export var title: String = ""
@export_multiline var description: String = ""
## Key inside Profile.stats that is compared with goal.
@export var stat: StringName
@export var goal: int = 1
@export var reward_coins: int = 50
@export var reward_xp: int = 50
@export var icon: StringName = &"trophy"
