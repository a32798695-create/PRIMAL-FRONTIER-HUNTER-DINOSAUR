## Turns a wish ("that way") into a heading an animal of this size can really walk: around trunks and rocks, not into deep water,
## not up a cliff, not over the edge of the world. Pure geometry on WorldInfo, no physics queries.
class_name DinoSteering
extends RefCounted

const FAN: PackedFloat32Array = [0.0, 0.38, -0.38, 0.8, -0.8, 1.3, -1.3, 2.0, -2.0]


static func steer(body: Dinosaur, want: Vector3, speed: float) -> Vector3:
	want.y = 0.0
	if want.length_squared() < 0.0001:
		return Vector3.ZERO
	want = want.normalized()
	var p := body.global_position
	var r := body.get_body_radius()
	var ahead := clampf(speed * 1.2, 3.5, 12.0) + r * 1.5
	var mid := p + want * ahead * 0.45
	var rocks := WorldInfo.obstacles_near(mid.x, mid.z, ahead * 0.75 + r)
	var thin := body.rig.hip_height * body.body_scale * 0.07
	var h0 := WorldInfo.height(p.x, p.z)
	var draught := body.rig.swim_depth * body.body_scale * (3.0 if body.data.can_swim else 0.55)
	var rect := WorldInfo.world_rect().grow(-24.0)
	# Animals keep the side they have chosen instead of trembling between two ways around a trunk.
	var now := body.forward()
	var best := want
	var best_score := -INF
	for a: float in FAN:
		var d := want.rotated(Vector3.UP, a)
		var score := 1.0 - absf(a) * 0.42 + d.dot(now) * 0.12
		for o: Vector3 in rocks:
			if o.z < thin:
				continue
			var rel := Vector2(o.x - p.x, o.y - p.z)
			var along := rel.x * d.x + rel.y * d.z
			if along < -r * 0.3 or along > ahead + o.z:
				continue
			var gap := absf(rel.x * d.z - rel.y * d.x) - o.z - r * 0.72
			if gap < 0.4:
				score -= (1.5 if gap < 0.0 else 0.4) * (1.0 - 0.55 * clampf(along / ahead, 0.0, 1.0))
		for part: float in [0.5, 1.0]:
			var q := p + d * ahead * part
			var h := WorldInfo.height(q.x, q.z)
			var rise := (h - h0) / (ahead * part)
			if absf(rise) > 0.52:
				score -= 1.1 + absf(rise)
			if WorldInfo.water_depth(q.x, q.z) > draught:
				score -= 2.0
			if not rect.has_point(Vector2(q.x, q.z)):
				score -= 2.5
		if score > best_score:
			best_score = score
			best = d
		if a == 0.0 and score > 0.95:
			break
	return best


## Keeps herd mates apart. Returns a push that is added to the wish.
static func spacing(body: Dinosaur, others: Array[Dinosaur], factor: float = 1.0) -> Vector3:
	var push := Vector3.ZERO
	for o: Dinosaur in others:
		if o == body or not is_instance_valid(o):
			continue
		var away := body.global_position - o.global_position
		away.y = 0.0
		var room := (body.get_body_radius() + o.get_body_radius()) * 1.7 * factor + 0.5
		var d := away.length()
		if d < room and d > 0.01:
			push += away / d * (1.0 - d / room)
	return push
