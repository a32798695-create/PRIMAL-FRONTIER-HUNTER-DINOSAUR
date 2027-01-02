## All dinosaurs of the map. About fifty herds exist as records (DinoHerd); the ones near the player become real animals, fade in and
## out, and are reused. Also passes noises on and sets the level of detail.
class_name DinosaurPopulation
extends Node3D

const HERDS := 52
const SPAWN_PER_TICK := 1
const POOL_PER_SPECIES := 4
const RARE := 0.04

var herds: Array[DinoHerd] = []

var _rng := RandomNumberGenerator.new()
var _pool: Dictionary = {}
var _packed: Dictionary = {}
var _queue: Array[Dictionary] = []
var _tick: float = 0.0
var _detail_wait: float = 0.0
var _next_id: int = 1
var _focus: Vector3 = Vector3.ZERO


func _ready() -> void:
	_rng.randomize()
	Events.noise_emitted.connect(_on_noise)
	Events.trophy_claimed.connect(_on_trophy_claimed)
	if Game.population == null:
		Game.population = self
	if WorldInfo.has_world():
		populate()


## Spreads the herds over the territories of every species, rarer species in fewer places.
func populate(count: int = HERDS) -> void:
	var ids: Array[DinosaurData] = []
	for d: DinosaurData in Db.dinosaurs:
		if ResourceLoader.exists(d.scene_path if d.scene_path != "" else scene_path(d.id)):
			ids.append(d)
	if ids.is_empty():
		return
	var total := 0.0
	for d: DinosaurData in ids:
		total += d.abundance
	for d: DinosaurData in ids:
		var n := maxi(roundi(count * d.abundance / total), 2)
		for i: int in n:
			var territory: StringName = d.habitats[i % d.habitats.size()] if not d.habitats.is_empty() else &""
			var p := _free_place(territory, d)
			if p.is_finite():
				_add_herd(d, p, _rng.randi_range(d.group_min, d.group_max))


func _free_place(territory: StringName, d: DinosaurData) -> Vector3:
	var best := Vector3.INF
	var best_room := -1.0
	for i: int in 4:
		var p := WorldInfo.random_point({"territory": territory, "radius": d.body_radius * 1.4, "tries": 40}, _rng)
		if not p.is_finite():
			continue
		var room := 400.0
		for h: DinoHerd in herds:
			room = minf(room, h.home.distance_to(p))
		for poi: Dictionary in WorldInfo.pois(&"camp"):
			room = minf(room, (poi["position"] as Vector3).distance_to(p) * 0.8)
		if room > best_room:
			best_room = room
			best = p
	return best


func _add_herd(d: DinosaurData, home: Vector3, count: int) -> DinoHerd:
	var h := DinoHerd.new(d, home)
	h.id = _next_id
	_next_id += 1
	for i: int in count:
		h.slots.append(_new_slot())
	herds.append(h)
	return h


func _new_slot() -> Dictionary:
	var v: StringName = &""
	if _rng.randf() < RARE:
		v = &"alpha" if _rng.randf() < 0.65 else &"albino"
	return {"variant": v, "size": clampf(_rng.randfn(0.5, 0.2), 0.0, 1.0), "health": 1.0}


# ---------------------------------------------------------------- public API

## Creates a herd at once. options: fixed (bool) stays near the place, variant, size, radius, ally_of (Dinosaur), seconds (lifetime),
## hostile_to (Node3D), brave (bool) never runs away, yaw (float), from (Vector3): the animals start there and trot to `position`, which becomes their home.
func spawn_group(species: StringName, position: Vector3, count: int, options: Dictionary = {}) -> Array[Dinosaur]:
	var d := Db.dinosaur(species)
	if d == null or count <= 0:
		return []
	var h := _add_herd(d, WorldInfo.ground(position), count)
	h.fixed = bool(options.get("fixed", false))
	h.home_radius = float(options.get("radius", h.home_radius))
	h.lifetime = float(options.get("seconds", INF))
	h.ally_of = options.get("ally_of", null) as Dinosaur
	h.brave = bool(options.get("brave", false))
	for s: Dictionary in h.slots:
		s["variant"] = StringName(options.get("variant", s["variant"]))
		s["size"] = float(options.get("size", s["size"]))
	if options.has("from"):
		h.anchor = WorldInfo.ground(options["from"])
		h.march(h.home)
	var out: Array[Dinosaur] = []
	for i: int in count:
		var a := _spawn(h, i, h.place(i, true))
		if a == null:
			continue
		if options.has("yaw"):
			a.rotation.y = float(options["yaw"])
		out.append(a)
		var foe := options.get("hostile_to", null) as Node3D
		if foe != null:
			a.brain.on_afflicted(&"rally", foe)
	return out


## Closest living animal of a species, also among herds that are only records.
func nearest(species: StringName, from: Vector3) -> Dictionary:
	var best := {}
	var best_d := INF
	for h: DinoHerd in herds:
		if h.data.id != species or h.ally_of != null:
			continue
		var any := false
		for m: Dinosaur in h.members:
			if is_instance_valid(m) and m.is_alive():
				any = true
				var dm := m.global_position.distance_to(from)
				if dm < best_d:
					best_d = dm
					best = {"position": m.global_position, "distance": dm, "dinosaur_or_null": m}
		if not any and h.alive() > 0:
			var d := h.anchor.distance_to(from)
			if d < best_d:
				best_d = d
				best = {"position": h.anchor, "distance": d, "dinosaur_or_null": null}
	return best


func active() -> Array[Dinosaur]:
	var out: Array[Dinosaur] = []
	for h: DinoHerd in herds:
		for m: Dinosaur in h.members:
			if is_instance_valid(m) and m.is_inside_tree():
				out.append(m)
	return out


func count(species: StringName) -> int:
	var n := 0
	for h: DinoHerd in herds:
		if h.data.id == species:
			n += h.alive()
	return n


static func scene_path(species: StringName) -> String:
	return "res://scenes/dinosaurs/%s.tscn" % species


# ---------------------------------------------------------------- life on the map

func _process(delta: float) -> void:
	if Game.has_player() and is_instance_valid(Game.player):
		_focus = Game.player.global_position
	_detail_wait -= delta
	if _detail_wait <= 0.0:
		_detail_wait = 0.25
		_set_detail()
	_tick += delta
	if _tick >= 0.5:
		for h: DinoHerd in herds:
			h.tick(_tick)
		_manage()
		_tick = 0.0
	if not _queue.is_empty():
		var job: Dictionary = _queue.pop_front()
		var h: DinoHerd = job["herd"]
		if h.slots.size() > int(job["slot"]) and herds.has(h):
			var a := _spawn(h, int(job["slot"]), h.place(int(job["slot"]), h.activity == &"rest"))
			if a != null:
				a.fade_in()


func _manage() -> void:
	var radius := float(Settings.graphics(&"dinosaur_distance_m"))
	var limit := int(Settings.graphics(&"max_dinosaurs"))
	var near: Array[DinoHerd] = []
	for i: int in range(herds.size() - 1, -1, -1):
		var h := herds[i]
		_clean(h)
		if h.lifetime <= 0.0:
			for m: Dinosaur in h.members.duplicate():
				_retire(m, h)
			herds.remove_at(i)
			continue
		if h.slots.is_empty() and h.members.is_empty():
			_replace(h, i)
			continue
		near.append(h)
	near.sort_custom(func(a: DinoHerd, b: DinoHerd) -> bool: return a.anchor.distance_squared_to(_focus) < b.anchor.distance_squared_to(_focus))
	var used := 0
	for h: DinoHerd in near:
		var d := h.anchor.distance_to(_focus)
		var room := used + h.slots.size() <= limit or used == 0
		if h.is_real():
			used += h.members.size()
			if (d > radius * 1.3 + 15.0 or (used > limit + 4 and d > 60.0)) and h.ally_of == null and not _in_fight(h):
				for m: Dinosaur in h.members.duplicate():
					_retire(m, h)
		elif d < radius and room and not h.slots.is_empty() and _may_appear(h, d):
			used += h.slots.size()
			if not _queue.any(func(j: Dictionary) -> bool: return j["herd"] == h):
				for s: int in h.slots.size():
					_queue.append({"herd": h, "slot": s})


## Nobody pops up in front of the player: herds appear far away, or out of sight.
func _may_appear(h: DinoHerd, d: float) -> bool:
	if d > 75.0:
		return true
	var cam := get_viewport().get_camera_3d()
	if cam == null or d < 25.0:
		return cam == null
	return (h.anchor - cam.global_position).normalized().dot(-cam.global_basis.z) < 0.2


func _in_fight(h: DinoHerd) -> bool:
	for m: Dinosaur in h.members:
		if is_instance_valid(m) and m.brain != null and m.brain.alert_level() == 3 and m.global_position.distance_to(_focus) < 220.0:
			return true
	return false


func _clean(h: DinoHerd) -> void:
	for i: int in range(h.members.size() - 1, -1, -1):
		if not is_instance_valid(h.members[i]):
			h.members.remove_at(i)


## A herd that was hunted out is succeeded by another one elsewhere in the habitat.
func _replace(h: DinoHerd, index: int) -> void:
	var d := h.data
	herds.remove_at(index)
	if h.fixed or h.ally_of != null or d.habitats.is_empty():
		return
	var p := _free_place(d.habitats[_rng.randi() % d.habitats.size()], d)
	if p.is_finite() and p.distance_to(_focus) > 250.0:
		_add_herd(d, p, _rng.randi_range(d.group_min, d.group_max))
	elif p.is_finite():
		_add_herd(d, p, 0)


func _spawn(h: DinoHerd, slot: int, at: Vector3) -> Dinosaur:
	var a := _take(h.data.id)
	if a == null:
		return null
	var s := h.slots[slot]
	add_child(a)
	a.global_position = WorldInfo.ground(at)
	a.rotation.y = _rng.randf() * TAU
	a.reset(s["variant"], float(s["size"]))
	a.health = a.max_health * float(s["health"])
	a.set_meta(&"slot", s)
	h.members.append(a)
	a.set_brain(AiBrain.new(h, slot))
	a.camera_distance = at.distance_to(_focus)
	if not a.downed.is_connected(_on_downed):
		a.downed.connect(_on_downed.bind(a))
		a.woke_up.connect(_on_woke_up.bind(a))
	return a


func _take(species: StringName) -> Dinosaur:
	var free: Array = _pool.get(species, [])
	if not free.is_empty():
		return free.pop_back() as Dinosaur
	if not _packed.has(species):
		var path := scene_path(species)
		if not ResourceLoader.exists(path):
			return null
		_packed[species] = load(path)
	return (_packed[species] as PackedScene).instantiate() as Dinosaur


func _retire(a: Dinosaur, h: DinoHerd) -> void:
	h.members.erase(a)
	if not is_instance_valid(a):
		return
	if a.is_alive():
		(a.get_meta(&"slot") as Dictionary)["health"] = a.health / a.max_health
		h.anchor = a.global_position
	a.fade_out(_store.bind(a))


func _store(a: Dinosaur) -> void:
	if not is_instance_valid(a):
		return
	a.set_brain(null)
	if a.get_parent() != null:
		a.get_parent().remove_child(a)
	var free: Array = _pool.get_or_add(a.data.id, [])
	if free.size() < POOL_PER_SPECIES:
		free.append(a)
	else:
		a.queue_free()


func _exit_tree() -> void:
	for list: Array in _pool.values():
		for a: Dinosaur in list:
			a.queue_free()
	_pool.clear()
	if Game.population == self:
		Game.population = null


func _set_detail() -> void:
	var cam := get_viewport().get_camera_3d()
	var eye := cam.global_position if cam != null else _focus
	var ahead := -cam.global_basis.z if cam != null else Vector3.FORWARD
	for a: Dinosaur in active():
		var to := a.global_position - eye
		var d := to.length()
		a.camera_distance = d
		var seen := d < 12.0 or to.dot(ahead) / maxf(d, 0.1) > 0.3
		a.detail = 0 if d < 42.0 and seen else (1 if d < 90.0 and seen else 2)


# ---------------------------------------------------------------- events

func _on_noise(position: Vector3, radius: float, source: Node, kind: StringName) -> void:
	for a: Dinosaur in active():
		if a.brain != null and a.is_active() and a.global_position.distance_squared_to(position) < pow(radius * 1.6, 2.0):
			a.brain.on_noise(position, radius, source, kind)


func _on_downed(_info: DamageInfo, a: Dinosaur) -> void:
	for h: DinoHerd in herds:
		if h.members.has(a):
			h.slots.erase(a.get_meta(&"slot"))
			break
	if not a.is_alive():
		_let_rest(a, 150.0)


func _on_woke_up(a: Dinosaur) -> void:
	for h: DinoHerd in herds:
		if h.members.has(a) and not h.slots.has(a.get_meta(&"slot")):
			h.slots.append(a.get_meta(&"slot"))
			break


func _on_trophy_claimed(_species: StringName, _summary: Dictionary) -> void:
	for a: Dinosaur in active():
		if not a.is_alive() and a.global_position.distance_to(_focus) < 20.0:
			_let_rest(a, 14.0)


## The body stays a while and then fades away.
func _let_rest(a: Dinosaur, seconds: float) -> void:
	var stamp := Time.get_ticks_msec() + int(seconds * 1000.0)
	if a.has_meta(&"gone_at") and int(a.get_meta(&"gone_at")) < stamp and int(a.get_meta(&"gone_at")) > Time.get_ticks_msec():
		return
	a.set_meta(&"gone_at", stamp)
	get_tree().create_timer(seconds).timeout.connect(func() -> void:
		if is_instance_valid(a) and a.is_inside_tree() and not a.is_alive() and a.has_meta(&"gone_at") and int(a.get_meta(&"gone_at")) <= Time.get_ticks_msec() + 50:
			a.remove_meta(&"gone_at")
			for h: DinoHerd in herds:
				if h.members.has(a):
					_retire(a, h))
