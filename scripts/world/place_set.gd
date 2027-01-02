## Everything that was built by hands in the world: meshes by 14 m squares, solids, circles for walkers, lamps and things to use.
## Written by tools/world/pack_places.gd.
class_name PlaceSet
extends Resource

## {mesh: file name without lod, at: Vector3, radius: float}
@export var pieces: Array[Dictionary] = []
## 9 numbers each: kind (0 box, 1 cylinder, 2 ramp), x, y, z, size x / radius, size y / height, size z, yaw, pitch
@export var solids: PackedFloat32Array = PackedFloat32Array()
## x, z, radius
@export var circles: PackedVector3Array = PackedVector3Array()
## {at: Vector3, kind: StringName}
@export var lights: Array[Dictionary] = []
## {action: StringName, text: String, position: Vector3, yaw: float, poi: StringName}
@export var uses: Array[Dictionary] = []
