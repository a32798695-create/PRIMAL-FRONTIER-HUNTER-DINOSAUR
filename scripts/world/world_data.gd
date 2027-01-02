## The land as plain data: heights, water, territories, surfaces and places. Built by tools/world/build.sh, read by every world system.
## All queries are O(1) and follow exactly the triangles that are drawn and collided with.
class_name WorldData
extends Resource

const HALF := 1024.0
const SIDE := 2049
const EDGE := 2047.999
const NO_WATER := 0
const WATER_SIDE := 1024
const COARSE := 512
const BLOCK := 32

## Ids in the order of the territory map.
@export var territory_ids: Array[StringName] = []
@export var surface_ids: Array[StringName] = []
## Little-endian float32 metres, SIDE x SIDE, 1 m apart, row by row from north to south.
@export var height_bytes: PackedByteArray
## uint16, 2 m apart: 0 = dry, else (level + 64) * 128.
@export var water_bytes: PackedByteArray
## uint8, 4 m apart.
@export var territory_map: PackedByteArray
@export var cover_map: PackedByteArray
## uint8, 2 m apart.
@export var surface_map: PackedByteArray
## Lowest and highest ground per 32 m block, 64 x 64 x 2.
@export var block_range: PackedFloat32Array
@export var pois: Array[Dictionary] = []
## Named polylines (rivers, roads): PackedVector3Array.
@export var curves: Dictionary = {}

var _h: PackedFloat32Array


func prepare() -> void:
	if _h.is_empty():
		_h = height_bytes.to_float32_array()


func heights() -> PackedFloat32Array:
	prepare()
	return _h


func height_image() -> Image:
	return Image.create_from_data(SIDE, SIDE, false, Image.FORMAT_RF, height_bytes)


## Level of the nearest water sheet in metres, 2 m per texel, -1000 far from any water. Wet banks read it.
func water_image() -> Image:
	var raw := Image.create_from_data(WATER_SIDE, WATER_SIDE, false, Image.FORMAT_R16, water_bytes)
	raw.convert(Image.FORMAT_RF)
	return raw


func height(x: float, z: float) -> float:
	var fx := clampf(x + HALF, 0.0, EDGE)
	var fz := clampf(z + HALF, 0.0, EDGE)
	var ix := int(fx)
	var iz := int(fz)
	fx -= ix
	fz -= iz
	var i := iz * SIDE + ix
	if fx + fz <= 1.0:
		var h0 := _h[i]
		return h0 + fx * (_h[i + 1] - h0) + fz * (_h[i + SIDE] - h0)
	var h1 := _h[i + SIDE + 1]
	return h1 + (1.0 - fx) * (_h[i + SIDE] - h1) + (1.0 - fz) * (_h[i + 1] - h1)


## Smooth ground normal (bilinear slope of the cell).
func normal(x: float, z: float) -> Vector3:
	var fx := clampf(x + HALF, 0.0, EDGE)
	var fz := clampf(z + HALF, 0.0, EDGE)
	var ix := int(fx)
	var iz := int(fz)
	fx -= ix
	fz -= iz
	var i := iz * SIDE + ix
	var a := _h[i]
	var b := _h[i + 1]
	var c := _h[i + SIDE]
	var d := _h[i + SIDE + 1]
	return Vector3((a - b) * (1.0 - fz) + (c - d) * fz, 1.0, (a - c) * (1.0 - fx) + (b - d) * fx).normalized()


func territory_index(x: float, z: float) -> int:
	var ix := clampi(int((x + HALF) * 0.25), 0, COARSE - 1)
	var iz := clampi(int((z + HALF) * 0.25), 0, COARSE - 1)
	return territory_map[iz * COARSE + ix]


func territory(x: float, z: float) -> StringName:
	return territory_ids[territory_index(x, z)]


func cover(x: float, z: float) -> float:
	var ix := clampi(int((x + HALF) * 0.25), 0, COARSE - 1)
	var iz := clampi(int((z + HALF) * 0.25), 0, COARSE - 1)
	return cover_map[iz * COARSE + ix] / 255.0


func surface(x: float, z: float) -> StringName:
	var ix := clampi(int((x + HALF) * 0.5), 0, WATER_SIDE - 1)
	var iz := clampi(int((z + HALF) * 0.5), 0, WATER_SIDE - 1)
	return surface_ids[surface_map[iz * WATER_SIDE + ix]]


## Level of the water sheet over this point even where it lies under the ground, -INF without any.
func water_level(x: float, z: float) -> float:
	var fx := clampf((x + HALF) * 0.5 - 0.5, 0.0, WATER_SIDE - 1.001)
	var fz := clampf((z + HALF) * 0.5 - 0.5, 0.0, WATER_SIDE - 1.001)
	var ix := int(fx)
	var iz := int(fz)
	fx -= ix
	fz -= iz
	var i := (iz * WATER_SIDE + ix) * 2
	var sum := 0.0
	var weight := 0.0
	var v := water_bytes.decode_u16(i)
	if v != NO_WATER:
		var w := (1.0 - fx) * (1.0 - fz)
		sum += v * w
		weight += w
	v = water_bytes.decode_u16(i + 2)
	if v != NO_WATER:
		var w := fx * (1.0 - fz)
		sum += v * w
		weight += w
	v = water_bytes.decode_u16(i + WATER_SIDE * 2)
	if v != NO_WATER:
		var w := (1.0 - fx) * fz
		sum += v * w
		weight += w
	v = water_bytes.decode_u16(i + WATER_SIDE * 2 + 2)
	if v != NO_WATER:
		var w := fx * fz
		sum += v * w
		weight += w
	if weight < 0.01:
		return -INF
	return sum / weight / 128.0 - 64.0


func water_height(x: float, z: float) -> float:
	var level := water_level(x, z)
	if level == -INF or level <= height(x, z):
		return -INF
	return level
