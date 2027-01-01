## Template of a mission, contract or daily task. One .tres each in res://data/missions/.
class_name MissionData
extends Resource

enum Kind { STORY, CONTRACT, DAILY, EXPEDITION }

@export var id: StringName
## &"hunter" or &"dinosaur"
@export var mode: StringName = &"hunter"
@export var kind: Kind = Kind.CONTRACT
## Hunter: &"hunt", &"tranquilize", &"track", &"spot", &"visit", &"inspect_nest", &"expedition"
## Dinosaur: &"eat", &"drink", &"mark", &"prey", &"repel_hunters", &"defend_nest", &"reach", &"roar", &"duel"
@export var type: StringName = &"hunt"
@export var title: String = ""
@export_multiline var description: String = ""
## Species id, territory id or POI kind, depending on type. Empty = any.
@export var target: StringName
@export var count: int = 1
@export var territory: StringName
@export var required_level: int = 1
@export var difficulty: int = 1
@export var reward_coins: int = 40
@export var reward_xp: int = 40
## 0 = no limit.
@export var time_limit_s: float = 0.0
## Optional conditions, e.g. {"period": "night", "weapon_category": 1, "min_distance": 80, "no_damage": true}
@export var conditions: Dictionary = {}
## Order inside the story chain; -1 when not part of it.
@export var story_index: int = -1
