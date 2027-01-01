## Read-only registry of all data resources. Autoload name: Db.
extends Node

const DIRS: Dictionary = {
	"weapons": "res://data/weapons/",
	"dinosaurs": "res://data/dinosaurs/",
	"territories": "res://data/territories/",
	"missions": "res://data/missions/",
	"achievements": "res://data/achievements/",
}

## Sorted by `order`.
var weapons: Array[WeaponData] = []
var dinosaurs: Array[DinosaurData] = []
var territories: Array[TerritoryData] = []
var missions: Array[MissionData] = []
var achievements: Array[AchievementData] = []

var _index: Dictionary = {}


func _ready() -> void:
	reload()


func reload() -> void:
	_index.clear()
	weapons.assign(_load_dir("weapons"))
	dinosaurs.assign(_load_dir("dinosaurs"))
	territories.assign(_load_dir("territories"))
	missions.assign(_load_dir("missions"))
	achievements.assign(_load_dir("achievements"))


func weapon(id: StringName) -> WeaponData:
	return _index.get("weapons/" + id) as WeaponData


func dinosaur(id: StringName) -> DinosaurData:
	return _index.get("dinosaurs/" + id) as DinosaurData


func territory(id: StringName) -> TerritoryData:
	return _index.get("territories/" + id) as TerritoryData


func mission(id: StringName) -> MissionData:
	return _index.get("missions/" + id) as MissionData


func achievement(id: StringName) -> AchievementData:
	return _index.get("achievements/" + id) as AchievementData


func _load_dir(kind: String) -> Array:
	var out: Array = []
	var dir: String = DIRS[kind]
	# list_directory() also works in exported builds, where .tres files are remapped.
	for f: String in ResourceLoader.list_directory(dir):
		if not f.ends_with(".tres") and not f.ends_with(".res"):
			continue
		var res := load(dir + f)
		if res == null or not ("id" in res):
			push_warning("Db: %s is not a data resource" % (dir + f))
			continue
		out.append(res)
		_index[kind + "/" + str(res.get("id"))] = res
	out.sort_custom(func(a: Resource, b: Resource) -> bool:
		var oa: int = a.get("order") if "order" in a else 0
		var ob: int = b.get("order") if "order" in b else 0
		if oa == ob:
			return str(a.get("id")) < str(b.get("id"))
		return oa < ob)
	return out
