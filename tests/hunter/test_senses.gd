## Tracks and binoculars.
extends HunterTest

const REX := "res://scenes/dinosaurs/tyrannosaurus_rex.tscn"

var hunter: Hunter
var tracks: TrackSystem
var told: Array = []


func _start(with_trails: bool = false) -> void:
	Profile.load_state({})
	var world := CourseWorld.new()
	bench.add_child(world)
	WorldInfo.register_world(world)
	Game.begin(&"hunter")
	hunter = (load("res://scenes/hunter/hunter.tscn") as PackedScene).instantiate() as Hunter
	bench.add_child(hunter)
	hunter.global_position = Vector3(0, 0.1, 30)
	Game.register_player(hunter)
	tracks = (load("res://scenes/hunter/track_system.tscn") as PackedScene).instantiate() as TrackSystem
	bench.add_child(tracks)
	if not with_trails:
		tracks.get_node(^"TrailMaker").process_mode = Node.PROCESS_MODE_DISABLED
	told.clear()
	await seconds(0.4)


func _stop() -> void:
	Game.finish()
	Profile.load_state({})


func test_prints_are_limited_per_animal_and_recycled() -> void:
	await _start()
	var a := Node3D.new()
	var b := Node3D.new()
	bench.add_child(a)
	bench.add_child(b)
	Events.footprint_made.emit(Vector3(1, 0, 28), 0.0, &"velociraptor", 0.22, b)
	for i in 300:
		Events.footprint_made.emit(Vector3(-10 + i * 0.05, 0, 20), 0.0, &"triceratops", 0.55, a)
	check_equal(tracks.count(), TrackSystem.PER_SOURCE + 1, "a busy animal keeps %d prints and nobody else loses any" % TrackSystem.PER_SOURCE)
	var trail := tracks.new_trail()
	for i in 4000:
		tracks.add_print(Vector3(randf_range(-100, 15), 0, randf_range(-100, 100)), 0.0, &"stegosaurus", 0.45, tracks.new_trail() if i % 20 == 0 else trail)
	check(tracks.count() <= TrackSystem.MAX_PRINTS, "never more than the pool (%d)" % tracks.count())
	check(tracks.add_print(Vector3(24, 0, 0), 0.0, &"stegosaurus", 0.45, trail) == null, "water keeps no print")
	await _stop()


func test_prints_fade_with_time_and_faster_in_rain() -> void:
	await _start()
	tracks.add_print(Vector3(0, 0, 25), 0.0, &"velociraptor", 0.22, tracks.new_trail(), 640.0)
	check(tracks.add_print(Vector3(0, 0, 25), 0.0, &"velociraptor", 0.22, tracks.new_trail(), 900.0) == null, "too old to be seen")
	check(tracks.nearest(Vector3(0, 0, 25), 1.0) == null, "nearly gone is not offered")
	var before := tracks.clock
	Climate.rain = 1.0
	await seconds(1.0)
	check(tracks.clock - before > 5.0, "rain wears %.1f s in a second" % (tracks.clock - before))
	Climate.rain = 0.0
	await _stop()


func test_reading_a_track() -> void:
	await _start()
	var listen := func(species: StringName, _at: Vector3) -> void: told.append(species)
	Events.track_inspected.connect(listen)
	var trail := tracks.new_trail()
	for i in 20:
		tracks.add_print(Vector3(0.3 if i % 2 == 0 else -0.3, 0, 28.2 - i * 1.2), 0.0, &"triceratops", 0.55, trail, 90.0 - i)
	hunter.rotation.y = 0.0
	hunter.head.pitch = -38.0
	await seconds(0.5)
	check(hunter.interaction.focus != null and hunter.interaction.focus.icon == &"track", "offered when looked at")
	press(&"interact")
	await seconds(0.9)
	release(&"interact")
	check_equal(told, [&"triceratops"], "read once")
	check(Game.markers.has(&"trail"), "the fresh end is marked")
	check((Game.markers[&"trail"]["position"] as Vector3).z < 8.0, "ahead, not behind")
	var text := tracks.describe(tracks.prints_of(trail)[0])
	check(text.contains("Triceratops") and text.contains("north"), text)
	await seconds(0.5)
	check(hunter.interaction.focus == null, "the next step of the same trail is not offered again")
	Events.track_inspected.disconnect(listen)
	await _stop()


func test_old_trails_grow_around_the_player() -> void:
	await _start(true)
	await seconds(9.0)
	check(tracks.count() > 60, "%d prints without any animal near" % tracks.count())
	var near := false
	for p: TrackPrint in tracks._order:
		if p.position.distance_to(hunter.global_position) < 90.0:
			near = true
			check(Db.dinosaur(p.species) != null and &"river_valley" in Db.dinosaur(p.species).habitats, "%s lives here" % p.species)
			break
	check(near, "one of them is close")
	await _stop()


func test_binoculars_zoom_and_name_animals() -> void:
	await _start()
	var listen := func(species: StringName, _d: Node3D) -> void: told.append(species)
	Events.dinosaur_spotted.connect(listen)
	var rex := (load(REX) as PackedScene).instantiate() as Dinosaur
	bench.add_child(rex)
	rex.global_position = Vector3(0, 0, -90)
	rex.rotation.y = PI * 0.5
	rex.reset(&"", 0.5)
	hunter.rotation.y = 0.0
	hunter.head.pitch = 1.0
	await seconds(0.8)
	check(told.is_empty(), "nothing is named with the naked eye")
	tap(&"binoculars")
	await seconds(1.0)
	check(hunter.binoculars.looking and hunter.weapons.suspended, "at the eyes, the rifle rests")
	check_near(hunter.head.camera.fov, Binoculars.fov_for(4.0), 1.0, "four times")
	await seconds(0.8)
	check_equal(told, [&"tyrannosaurus_rex"], "named once")
	var marker: Dictionary = Game.markers.get(StringName("tag_%d" % rex.get_instance_id()), {})
	check(not marker.is_empty() and marker["trophy_max"] > marker["trophy_min"], "marked with its worth")
	tap(&"weapon_next")
	await seconds(0.8)
	check_near(hunter.head.camera.fov, Binoculars.fov_for(8.0), 1.0, "eight times")
	check_equal(hunter.weapons.slot, 0, "the weapon did not change")
	rex.queue_free()
	await seconds(0.4)
	check(Game.markers.is_empty(), "marker gone with the animal")
	tap(&"binoculars")
	await seconds(0.9)
	check(not hunter.binoculars.looking and hunter.head.camera.fov > 55.0, "down again")
	Events.dinosaur_spotted.disconnect(listen)
	await _stop()


func test_walls_hide_animals_from_the_binoculars() -> void:
	await _start()
	var rex := (load(REX) as PackedScene).instantiate() as Dinosaur
	bench.add_child(rex)
	rex.global_position = Vector3(0, 0, -60)
	rex.reset(&"", 0.5)
	var wall := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(40, 30, 1)
	shape.shape = box
	wall.add_child(shape)
	bench.add_child(wall)
	wall.global_position = Vector3(0, 5, 0)
	hunter.rotation.y = 0.0
	hunter.binoculars.set_active(true)
	await seconds(2.0)
	check(hunter.binoculars.tagged().is_empty(), "not through a wall")
	wall.global_position.y = -80
	await seconds(1.5)
	check_equal(hunter.binoculars.tagged().size(), 1, "in the open")
	await _stop()
