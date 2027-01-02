## Ground to stand on: the whole land as height-map shapes, one static body per 128 m tile. They are cheap enough to keep all of them,
## so animals and people far away from the player never fall through the world.
class_name TerrainCollision
extends Node3D

const TILE := 128
const TILES := 2048 / TILE

var _data: WorldData
var _next: int = 0
var _bodies: Dictionary[int, StaticBody3D] = {}


func setup(data: WorldData) -> void:
	_data = data


## Builds the tiles around a point first. Returns false when everything exists.
func build_near(at: Vector3, radius: float) -> void:
	var r := int(ceilf(radius / TILE))
	var cx := int((at.x + 1024.0) / TILE)
	var cz := int((at.z + 1024.0) / TILE)
	for z in range(maxi(cz - r, 0), mini(cz + r + 1, TILES)):
		for x in range(maxi(cx - r, 0), mini(cx + r + 1, TILES)):
			_add(z * TILES + x)


## Adds one missing tile; call it every frame until it returns false.
func build_next() -> bool:
	while _next < TILES * TILES:
		_next += 1
		if _add(_next - 1):
			return true
	return false


func _add(id: int) -> bool:
	if _bodies.has(id):
		return false
	var x0 := (id % TILES) * TILE
	var z0 := (id / TILES) * TILE
	var h := _data.heights()
	var map := PackedFloat32Array()
	for z in TILE + 1:
		var at := (z0 + z) * WorldData.SIDE + x0
		map.append_array(h.slice(at, at + TILE + 1))
	var shape := HeightMapShape3D.new()
	shape.map_width = TILE + 1
	shape.map_depth = TILE + 1
	shape.map_data = map
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = Vector3(x0 - 1024.0 + TILE * 0.5, 0.0, z0 - 1024.0 + TILE * 0.5)
	body.add_to_group(&"terrain")
	var cs := CollisionShape3D.new()
	cs.shape = shape
	body.add_child(cs)
	add_child(body)
	_bodies[id] = body
	return true
