## Blows that animals deal with jaws, horns, tails and feet. No physics queries: every actor is a circle on the ground with a height.
class_name DinoMelee
extends RefCounted

## The hardest blow of an ability against the hunter, compared with a usual one.
const HARDEST := 1.4


## Everybody who could be hit: other dinosaurs, people, the player.
static func actors(tree: SceneTree, except: Node) -> Array[Node3D]:
	var out: Array[Node3D] = []
	for group: StringName in [&"dinosaurs", &"npcs", &"player"]:
		for n: Node in tree.get_nodes_in_group(group):
			var a := n as Node3D
			if a != null and a != except and not out.has(a) and a.has_method(&"apply_damage") and bool(a.call(&"is_alive")):
				out.append(a)
	return out


static func radius_of(a: Node3D) -> float:
	return float(a.call(&"get_body_radius")) if a.has_method(&"get_body_radius") else 0.4


## Body of an actor as a segment on the ground: animals are long, people are points.
static func spine_of(a: Node3D) -> PackedVector3Array:
	var d := a as Dinosaur
	var p := a.global_position
	if d == null:
		return PackedVector3Array([p, p])
	var f := -d.global_basis.z.normalized()
	return PackedVector3Array([p - f * d.rig.back * d.body_scale * 0.35, p + f * d.rig.front * d.body_scale * 0.55])


## Actors whose body touches the capsule from `from` to `to`. Returns {actor, point, distance} sorted by distance from `from`.
static func sweep(tree: SceneTree, except: Node, from: Vector3, to: Vector3, radius: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for a: Node3D in actors(tree, except):
		if absf(a.global_position.y - from.y) > 9.0 and absf(a.global_position.y - to.y) > 9.0:
			continue
		var s := spine_of(a)
		var flat := func(v: Vector3) -> Vector3: return Vector3(v.x, 0.0, v.z)
		var c := Geometry3D.get_closest_points_between_segments(flat.call(from), flat.call(to), flat.call(s[0]), flat.call(s[1]))
		var gap := c[0].distance_to(c[1]) - radius_of(a)
		if gap > radius:
			continue
		var away := (c[1] - c[0]).normalized() if c[0].distance_squared_to(c[1]) > 0.0001 else Vector3.FORWARD
		var point := c[1] - away * minf(radius_of(a), c[0].distance_to(c[1]))
		point.y = a.global_position.y + (1.2 if not a is Dinosaur else (a as Dinosaur).rig.hip_height * (a as Dinosaur).body_scale * 0.9)
		out.append({"actor": a, "point": point, "distance": flat.call(from).distance_to(c[1])})
	out.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return float(x["distance"]) < float(y["distance"]))
	return out


## Deals one blow to one actor and returns true when it went down.
static func hit(source: Dinosaur, target: Node3D, amount: float, kind: DamageInfo.Kind, point: Vector3, impulse: float, penetration: float = 0.0) -> bool:
	var dir := target.global_position - source.global_position
	dir.y = 0.0
	if dir.length_squared() < 0.0001:
		dir = -source.global_basis.z
	if not target is Dinosaur:
		if target.is_in_group(&"player"):
			# The hunter would never survive a real bite: a mistake hurts but can be answered, and no ability kills at once.
			amount = minf(amount, source.attack_power() * HARDEST) * source.data.people_damage
		else:
			amount = minf(amount * 0.55, 62.0)
	var info := DamageInfo.make(amount, kind, source, point, dir)
	info.penetration = penetration
	info.impulse = impulse
	info.distance = dir.length()
	target.call(&"apply_damage", info)
	Fx.spawn(&"dino_impact", point, -info.direction, clampf(impulse / 6.0, 0.5, 2.2))
	var down := not bool(target.call(&"is_alive"))
	if source.is_in_group(&"player"):
		Events.hit_confirmed.emit(info.zone, down)
	return down


## Gives a timed effect to an actor that knows about effects.
static func afflict(target: Node3D, id: StringName, seconds: float, strength: float, source: Node3D) -> void:
	if target is Dinosaur:
		(target as Dinosaur).afflict(id, seconds, strength, source)
	elif target.has_method(&"apply_status"):
		target.call(&"apply_status", id, seconds, strength, source)
