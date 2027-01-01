## Contract every world scene fulfils. The real world (scripts/world/world.gd) and the flat sandbox extend it.
## Positions are metres, x east, z south, map centred on the origin.
class_name WorldBase
extends Node3D

## Emitted once terrain, collision and nearby vegetation around `focus` are ready to be walked on.
signal world_ready()
## 0..1 while loading.
signal load_progress(ratio: float, label: String)

const DEFAULT_TERRITORY := &"river_valley"

var is_world_ready: bool = false


## Starts building the world around a point. Must end with world_ready.
func build(_focus: Vector3) -> void:
	is_world_ready = true
	load_progress.emit(1.0, "")
	world_ready.emit()


## The node everything streams around (player). Called once after spawn.
func set_focus_node(_node: Node3D) -> void:
	pass


func world_rect() -> Rect2:
	return Rect2(-256.0, -256.0, 512.0, 512.0)


func height(_x: float, _z: float) -> float:
	return 0.0


func normal(_x: float, _z: float) -> Vector3:
	return Vector3.UP


## One of the ten territory ids.
func territory(_x: float, _z: float) -> StringName:
	return DEFAULT_TERRITORY


## &"grass", &"leaves", &"dirt", &"mud", &"sand", &"gravel", &"rock", &"water", &"wood"
func surface(_x: float, _z: float) -> StringName:
	return &"grass"


## Water surface height at a point, or -INF when the column has no water.
func water_height(_x: float, _z: float) -> float:
	return -INF


## Concealment 0 (open) .. 1 (thick undergrowth); lowers the sight range of animals.
func cover(_x: float, _z: float) -> float:
	return 0.2


## Trunks, boulders and walls near a point as Vector3(x, z, radius). Used for steering without physics.
func obstacles_near(_x: float, _z: float, _radius: float) -> PackedVector3Array:
	return PackedVector3Array()


## Dictionaries {id, kind, name, position: Vector3, yaw: float, radius: float, territory, data: Dictionary}.
## Kinds: camp, spawn_hunter, spawn_dinosaur, nest, drink, feed, ruin, cave, waterfall, bones, viewpoint, trader, lake, lair
func pois(_kind: StringName = &"") -> Array[Dictionary]:
	return []


## Top-down painted map for the minimap and the map screen, covering world_rect().
func map_texture() -> Texture2D:
	return null
