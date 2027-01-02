## A world without pictures: the real territories and plausible places, flat ground. For mission tests and the income simulation.
class_name PaperWorld
extends WorldBase

const PLACES := {
	&"camp": [[60, 520], [-380, 560], [-420, 120], [160, -560], [600, 600], [560, 60]],
	&"viewpoint": [[200, 180], [-520, 760], [-520, -640], [640, -560], [80, -700], [-800, -300]],
	&"cave": [[-500, -40], [-420, -660], [700, -420], [190, -700]],
	&"bones": [[-300, 700], [-560, 160], [540, 700], [760, -600]],
	&"ruin": [[620, 70], [690, 130], [560, 0], [-380, -20]],
	&"waterfall": [[120, -640]],
	&"nest": [[60, 120], [-460, 30], [-540, 560], [640, 700], [-440, -500], [600, -460]],
	&"lake": [[-780, -240]],
}

var _pois: Array[Dictionary] = []


func _ready() -> void:
	for kind: StringName in PLACES:
		var i := 0
		for p: Array in PLACES[kind]:
			i += 1
			_pois.append({"id": StringName("%s_%d" % [kind, i]), "kind": kind, "name": "%s %d" % [kind, i], "position": Vector3(p[0], 0, p[1]), "yaw": 0.0, "radius": 15.0,
				"territory": territory(p[0], p[1]), "data": {}})
	WorldInfo.register_world(self)


func _exit_tree() -> void:
	WorldInfo.unregister_world(self)


func world_rect() -> Rect2:
	return Rect2(-1024, -1024, 2048, 2048)


func territory(x: float, z: float) -> StringName:
	var best: StringName = &"river_valley"
	var nearest := INF
	for t: TerritoryData in Db.territories:
		var d := Vector2(x, z).distance_to(t.center) / t.radius
		if d < nearest:
			nearest = d
			best = t.id
	return best


func pois(kind: StringName = &"") -> Array[Dictionary]:
	if kind == &"":
		return _pois
	return _pois.filter(func(p: Dictionary) -> bool: return p["kind"] == kind)
