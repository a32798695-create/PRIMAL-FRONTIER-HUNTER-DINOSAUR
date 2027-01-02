## One carried weapon: its data and its rounds.
class_name WeaponState
extends RefCounted

var data: WeaponData
var magazine: int = 0
var reserve: int = 0


static func full(d: WeaponData) -> WeaponState:
	var s := WeaponState.new()
	s.data = d
	s.magazine = d.magazine_size
	s.reserve = d.reserve_ammo
	return s


func missing() -> int:
	return data.magazine_size - magazine


func can_reload() -> bool:
	return missing() > 0 and reserve > 0


func load_rounds(wanted: int) -> void:
	var n := mini(mini(wanted, missing()), reserve)
	magazine += n
	reserve -= n


## True when something was added.
func refill() -> bool:
	var had := magazine + reserve
	magazine = data.magazine_size
	reserve = data.reserve_ammo
	return had < magazine + reserve
