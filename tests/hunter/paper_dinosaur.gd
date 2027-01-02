## The part of a dinosaur that hunting and payment see: data, variant, a trophy to claim.
class_name PaperDinosaur
extends Node3D

var data: DinosaurData
var variant: StringName = &""
var size_roll: float = 0.5
var health: float = 1.0
var trophy := Interactable.new()


static func make(parent: Node, species: StringName, kind: StringName = &"", size: float = 0.5) -> PaperDinosaur:
	var d := PaperDinosaur.new()
	d.data = Db.dinosaur(species)
	d.variant = kind
	d.size_roll = size
	d.trophy.name = "Trophy"
	d.trophy.enabled = false
	d.add_child(d.trophy)
	parent.add_child(d)
	return d


func down(by: Node, kind: DamageInfo.Kind = DamageInfo.Kind.BULLET, zone: StringName = &"body", distance: float = 30.0, weapon: StringName = &"basic_hunting_rifle") -> void:
	var info := DamageInfo.new()
	info.kind = kind
	info.zone = zone
	info.distance = distance
	info.source = by
	info.weapon = Db.weapon(weapon)
	health = 0.0
	trophy.enabled = true
	Events.dinosaur_downed.emit(self, info)
