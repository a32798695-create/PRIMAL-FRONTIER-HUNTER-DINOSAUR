## One footprint (or resting place, drag mark) on the ground.
class_name TrackPrint
extends RefCounted

var slot: int = -1
var position: Vector3
var yaw: float = 0.0
var species: StringName
var size: float = 0.3
## Wear clock at birth and lifetime in the same seconds.
var born: float = 0.0
var life: float = 600.0
var trail: int = 0
var wounded: bool = false
var inspected: bool = false
