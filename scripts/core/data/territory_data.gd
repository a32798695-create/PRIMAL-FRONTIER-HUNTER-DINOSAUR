## One of the ten named territories of the map. One .tres each in res://data/territories/.
class_name TerritoryData
extends Resource

@export var id: StringName
@export var order: int = 0
@export var display_name: String = ""
@export_multiline var description: String = ""
## 0 safe .. 5 deadly
@export var danger: int = 1
## Hunts inside pay full reward only from this level ("hunting licence").
@export var required_level: int = 1
## Nominal centre (x, z) and radius in metres. The exact border comes from WorldInfo.territory().
@export var center: Vector2 = Vector2.ZERO
@export var radius: float = 300.0
@export var map_color: Color = Color.WHITE
@export var discovery_coins: int = 20
@export var discovery_xp: int = 30
