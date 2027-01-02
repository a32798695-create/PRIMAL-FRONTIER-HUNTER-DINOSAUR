## Where every plant of the map stands, sown offline by tools/world/scatter.py.
## A record has 8 bytes: u16 x, u16 z (1/32 m from the north-west corner), u8 plant, u8 size, u8 yaw, u8 lean.
class_name PlantField
extends Resource

const HALF := 1024.0
const TREE_CELL := 32
const UNDER_CELL := 16
const SOLID_CELL := 16
const TREE_ROW := 64
const UNDER_ROW := 128
const SOLID_ROW := 128
const SIZE_MIN := 0.35
const SIZE_SPAN := 1.30

@export var trees: PackedByteArray
## First record of every cell, rows of TREE_ROW cells from north to south, one entry more than cells.
@export var tree_cells: PackedInt32Array
@export var under: PackedByteArray
@export var under_cells: PackedInt32Array
## Trunks as (x, z, radius), sorted by cells of SOLID_CELL metres.
@export var trunks: PackedVector3Array
@export var trunk_cells: PackedInt32Array


## Transform of one record in the order a MultiMesh buffer wants it, appended at `at`.
static func put(out: PackedFloat32Array, at: int, bytes: PackedByteArray, record: int, data: WorldData, follow_slope: float, sink: float) -> void:
	var b := record * 8
	var x := bytes.decode_u16(b) * 0.03125 - HALF
	var z := bytes.decode_u16(b + 2) * 0.03125 - HALF
	var size := SIZE_MIN + bytes[b + 5] * (SIZE_SPAN / 255.0)
	var yaw := bytes[b + 6] * (TAU / 256.0)
	var lean := bytes[b + 7] * (0.11 / 255.0)
	var c := cos(yaw) * size
	var s := sin(yaw) * size
	var y := data.height(x, z) - sink * size
	# up vector: leans with its own yaw and follows the slope as far as the plant wants to
	var ux := lean * cos(yaw * 3.0)
	var uz := lean * sin(yaw * 3.0)
	if follow_slope > 0.0:
		var n := data.normal(x, z)
		ux += n.x / n.y * follow_slope
		uz += n.z / n.y * follow_slope
	out[at] = c
	out[at + 1] = ux * size
	out[at + 2] = s
	out[at + 3] = x
	out[at + 4] = -ux * c + uz * s
	out[at + 5] = size
	out[at + 6] = -ux * s - uz * c
	out[at + 7] = y
	out[at + 8] = -s
	out[at + 9] = uz * size
	out[at + 10] = c
	out[at + 11] = z
