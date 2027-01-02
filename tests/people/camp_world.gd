## Flat field with one camp: places to work, talk, sit and hide, marked by plain blocks. For judging the behaviour of people.
class_name CampTestWorld
extends FlatWorld

const SEATS: Array = [[3.0, 0.0], [0.0, 3.0], [-3.0, 0.0], [0.0, -3.0]]


func _ready() -> void:
	super()
	_block(Vector3(6, 0.47, -4.9), Vector3(1.6, 0.94, 0.7))
	_block(Vector3(-7, 0.47, -4.9), Vector3(1.6, 0.94, 0.7))
	_block(Vector3(0, 0.45, 8.9), Vector3(1.8, 0.9, 0.8))
	_block(Vector3(-9, 0.2, 2.1), Vector3(0.5, 0.4, 0.5))
	for s: Array in SEATS:
		_block(Vector3(s[0] * 1.08, 0.22, s[1] * 1.08), Vector3(0.5, 0.44, 0.5))
	for t: Array in [[14, 6], [-14, 8], [13, -11]]:
		_block(Vector3(t[0], 1.1, t[1]), Vector3(3.2, 2.2, 3.6))


func obstacles_near(x: float, z: float, radius: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	for s: Array in SEATS:
		if Vector2(s[0] * 1.08 - x, s[1] * 1.08 - z).length() < radius + 0.3:
			out.append(Vector3(s[0] * 1.08, s[1] * 1.08, 0.3))
	for o: Vector3 in [Vector3(6, -4.9, 0.7), Vector3(-7, -4.9, 0.7), Vector3(0, 8.9, 0.75), Vector3(14, 6, 2.1), Vector3(-14, 8, 2.1), Vector3(13, -11, 2.1), Vector3(0, 0, 0.8)]:
		if Vector2(o.x - x, o.y - z).length() < radius + o.z:
			out.append(o)
	return out


func pois(kind: StringName = &"") -> Array[Dictionary]:
	var all := super()
	var sits: Array = []
	for s: Array in SEATS:
		sits.append({"position": Vector3(s[0] * 1.08, 0, s[1] * 1.08), "yaw": atan2(s[0], s[1]), "height": 0.44})
	all.append({"id": &"test_camp", "kind": &"camp", "name": "Test Camp", "position": Vector3.ZERO, "yaw": 0.0, "radius": 24.0, "territory": &"hunter_camps",
		"data": {
			"trader_point": {"position": Vector3(0, 0, 9.8), "yaw": 0.0},
			"work_points": [
				{"position": Vector3(6, 0, -4.1), "yaw": 0.0, "kind": &"hammer"}, {"position": Vector3(-7, 0, -4.1), "yaw": 0.0, "kind": &"saw"},
				{"position": Vector3(-5, 0, -9), "yaw": 0.6, "kind": &"dig"}, {"position": Vector3(-9, 0, 3.0), "yaw": 0.0, "kind": &"chop"},
				{"position": Vector3(4.4, 0, 8.2), "yaw": -1.0, "kind": &"table"}, {"position": Vector3(9, 0, 1), "yaw": 2.0, "kind": &"kneel"},
				{"position": Vector3(11, 0, 9), "yaw": -1.57, "kind": &"crate_from"}, {"position": Vector3(-11, 0, 10), "yaw": 1.57, "kind": &"crate_to"},
				{"position": Vector3(0, 0, -16), "yaw": 0.0, "kind": &"look"},
				{"position": Vector3(7, 0, 4), "yaw": -1.5708, "kind": &"idle", "pair": 1}, {"position": Vector3(5.9, 0, 4), "yaw": 1.5708, "kind": &"idle", "pair": 1},
				{"position": Vector3(-5, 0, 5), "yaw": 0.0, "kind": &"idle", "pair": 2}, {"position": Vector3(-5, 0, 3.9), "yaw": PI, "kind": &"idle", "pair": 2}],
			"sit_points": sits,
			"shelter_points": [Vector3(16.6, 0, 6), Vector3(-16.6, 0, 8), Vector3(15.5, 0, -11), Vector3(-16.6, 0, 10)],
			"patrol_points": [Vector3(40, 0, 0), Vector3(28, 0, 28), Vector3(0, 0, 40), Vector3(-28, 0, 28), Vector3(-40, 0, 0), Vector3(-28, 0, -28), Vector3(0, 0, -40), Vector3(28, 0, -28)]}})
	all.append({"id": &"test_road", "kind": &"patrol_route", "name": "Road", "position": Vector3(60, 0, 0), "yaw": 0.0, "radius": 5.0, "territory": &"river_valley",
		"data": {"points": [Vector3(70, 0, -40), Vector3(60, 0, 0), Vector3(70, 0, 50)]}})
	if kind == &"":
		return all
	return all.filter(func(p: Dictionary) -> bool: return p["kind"] == kind)


func _block(at: Vector3, size: Vector3) -> void:
	var m := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = size
	m.mesh = b
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.36, 0.27, 0.18)
	mat.roughness = 0.9
	m.material_override = mat
	m.position = at
	add_child(m)
	var body := StaticBody3D.new()
	var s := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	s.shape = box
	body.add_child(s)
	body.position = at
	add_child(body)
