## Offers, progress, places, daily tasks and saving of missions.
extends HunterTest

var hunter: Node3D
var day: int = 20000
## The offers of a test are the same in every run.
var board_seed: int = 7


func _start(mode: StringName = &"hunter", level: int = 1) -> void:
	Profile.load_state({})
	Profile.level = level
	bench.add_child(PaperWorld.new())
	Missions.board.today = func() -> int: return day
	Missions.board.seed_random(board_seed)
	Missions.load_state({})
	Game.begin(mode)
	hunter = Node3D.new()
	bench.add_child(hunter)
	Game.register_player(hunter)


func _stop() -> void:
	Game.finish()
	Profile.load_state({})
	Missions.board.today = MissionBoard.new().today
	Missions.load_state({})


func _take(id: StringName) -> MissionInstance:
	# the board may offer the same mission by chance; the real one never shows it twice
	for o: MissionInstance in Missions.available.duplicate():
		if o.data.id == id:
			Missions.available.erase(o)
	var m := MissionInstance.from_data(Db.mission(id))
	m.uid = 900 + Missions.active.size()
	Missions.available.append(m)
	check(Missions.accept(m), "accept %s" % id)
	return m


func _trophy(species: StringName, more: Dictionary = {}) -> void:
	var s := {"coins": 1, "tranquilized": false, "zone": &"body", "distance_m": 20.0, "hits": 2, "unseen": false, "weapon": &"basic_hunting_rifle", "variant": &""}
	s.merge(more, true)
	Events.trophy_claimed.emit(species, s)


func test_data_is_complete_and_valid() -> void:
	var count: Dictionary = {}
	var story: Dictionary = {&"hunter": [], &"dinosaur": []}
	var animals: Array[StringName] = [&"", &"small", &"medium", &"dangerous", &"apex", &"herbivore", &"carnivore"]
	for d: MissionData in Db.missions:
		count["%s%d" % [d.mode, d.kind]] = int(count.get("%s%d" % [d.mode, d.kind], 0)) + 1
		check(d.title != "" and d.description.length() > 10, "%s has text" % d.id)
		check(d.reward_coins > 0 and d.reward_xp > 0, "%s pays" % d.id)
		if d.story_index >= 0:
			(story[d.mode] as Array).append(d.story_index)
		var m := MissionInstance.from_data(d)
		for i in m.stage_count():
			m.begin_stage(i)
			check(not MissionText.objective(m).contains("%") and MissionText.objective(m).length() < 90, "%s: %s" % [d.id, MissionText.objective(m)])
			if m.type() in MissionPlaces.ANIMAL_TYPES:
				check(m.target() in animals or Db.dinosaur(m.target()) != null, "%s wants unknown animal %s" % [d.id, m.target()])
				if Db.dinosaur(m.target()) != null and m.territory() != &"":
					check(m.territory() in Db.dinosaur(m.target()).habitats, "%s: no %s in %s" % [d.id, m.target(), m.territory()])
			check(m.territory() == &"" or Db.territory(m.territory()) != null, "%s: territory" % d.id)
			if m.territory() != &"" and d.mode == &"hunter":
				check(Db.territory(m.territory()).required_level <= d.required_level, "%s asks for a territory without licence" % d.id)
	for mode: StringName in story:
		(story[mode] as Array).sort()
		check_equal(story[mode], range((story[mode] as Array).size()), "%s story is a chain" % mode)
	check(count["hunter0"] >= 12 and count["hunter1"] >= 30 and count["hunter2"] >= 15 and count["hunter3"] >= 8, "hunter missions %s" % count)
	check(count["dinosaur0"] >= 10 and count["dinosaur1"] + count["dinosaur2"] + count["dinosaur3"] >= 25, "dinosaur missions %s" % count)
	check(Db.achievements.size() >= 40, "achievements")


func test_offers_are_possible_and_never_double() -> void:
	_start()
	for level: int in [1, 3, 6, 10, 15, 22, 30]:
		Profile.level = level
		Missions.refresh()
		var ids: Array = []
		for m in Missions.available:
			check(m.data.id not in ids, "%s twice" % m.data.id)
			ids.append(m.data.id)
			if m.data.kind != MissionData.Kind.STORY:
				check(MissionBoard.possible(m.data), "%s is impossible at level %d" % [m.data.id, level])
			check(m.data.type != &"tranquilize" or m.data.kind == MissionData.Kind.STORY, "needs a dart rifle: %s" % m.data.id)
		var contracts := Missions.list_available(&"hunter").filter(func(m: MissionInstance) -> bool: return m.data.kind == MissionData.Kind.CONTRACT)
		check_equal(contracts.size(), MissionBoard.CONTRACTS, "a full board at level %d" % level)
	_stop()


func test_three_at_a_time() -> void:
	_start(&"hunter", 5)
	var offers := Missions.list_available(&"hunter")
	for i in 3:
		check(Missions.accept(offers[i]), "accept %d" % i)
	check_equal(Missions.accept_state(offers[3]), &"full", "the fourth waits")
	check(not Missions.accept(offers[3]), "refused")
	Missions.abandon(Missions.active[0])
	check_equal(Missions.active.size(), 2, "abandoned")
	_stop()


func test_conditions_decide_what_counts() -> void:
	_start(&"hunter", 30)
	var m := _take(&"museum_piece")
	_trophy(&"velociraptor", {"zone": &"heart"})
	_trophy(&"stegosaurus", {"zone": &"body"})
	_trophy(&"stegosaurus", {"zone": &"heart", "tranquilized": true})
	check_equal(m.progress, 0, "wrong size, wrong zone, asleep")
	var coins := Profile.coins
	_trophy(&"stegosaurus", {"zone": &"heart"})
	check_equal(m.state, MissionInstance.State.CLAIMED, "done")
	check_equal(Profile.coins - coins, m.reward_coins, "paid")
	_trophy(&"stegosaurus", {"zone": &"heart"})
	check_equal(Profile.coins - coins, m.reward_coins, "paid once")
	var far := _take(&"long_view")
	_trophy(&"velociraptor", {"distance_m": 119.0})
	check(far.is_active(), "too close")
	_trophy(&"velociraptor", {"distance_m": 121.0})
	check(not far.is_active(), "far enough")
	var clean := _take(&"untouched")
	Events.player_damaged.emit(5.0, Vector3.FORWARD)
	_trophy(&"triceratops")
	check(clean.is_active(), "hurt")
	var night := _take(&"daily_night")
	Climate.set_time(12.0)
	_trophy(&"velociraptor")
	check(night.is_active(), "noon is not night")
	Climate.set_time(1.0)
	_trophy(&"velociraptor")
	check(not night.is_active(), "one in the morning is")
	Climate.set_time(9.0)
	_stop()


func test_places_are_marked_and_reached() -> void:
	_start(&"hunter", 1)
	var m := _take(&"neighbours")
	await frames(3)
	await seconds(0.6)
	check(m.location != Vector3.INF, "a camp was chosen")
	check(Game.markers.has(StringName("mission_%d" % m.uid)), "marked on the map")
	check(m.is_active(), "not there yet")
	hunter.global_position = m.location
	await seconds(1.2)
	check_equal(m.state, MissionInstance.State.CLAIMED, "arrived")
	check(not Game.markers.has(StringName("mission_%d" % m.uid)), "marker removed")
	_stop()


func test_expedition_goes_step_by_step() -> void:
	_start(&"hunter", 6)
	var m := _take(&"plains_of_thunder")
	check_equal(m.stage_count(), 4, "four steps")
	Events.track_inspected.emit(&"triceratops", Vector3(-480, 0, 620))
	check_equal(m.stage(), 0, "later steps do not count early")
	hunter.global_position = Vector3(-480, 0, 620)
	await seconds(1.2)
	check_equal(m.stage(), 1, "reached the plain")
	for i in 4:
		var d := PaperDinosaur.make(bench, &"triceratops")
		d.global_position = Vector3(-480, 0, 620)
		Events.dinosaur_spotted.emit(&"triceratops", d)
		Events.dinosaur_spotted.emit(&"triceratops", d)
	check_equal(m.stage(), 2, "four animals, each counted once")
	Events.track_inspected.emit(&"triceratops", Vector3(-480, 0, 620))
	Events.track_inspected.emit(&"triceratops", Vector3(-480.5, 0, 620))
	check_equal(m.progress, 1, "the same print again does not count")
	Events.track_inspected.emit(&"triceratops", Vector3(-440, 0, 620))
	_trophy(&"triceratops")
	check_equal(m.state, MissionInstance.State.CLAIMED, "expedition complete")
	_stop()


func test_time_limit() -> void:
	_start(&"hunter", 14)
	var m := _take(&"against_the_clock")
	m.time_left = 0.05
	await seconds(0.3)
	check_equal(m.state, MissionInstance.State.FAILED, "time is up")
	check(m not in Missions.active, "gone")
	_stop()


func test_daily_tasks_follow_the_calendar_forward_only() -> void:
	_start(&"hunter", 10)
	var of_day := func() -> Array: return Missions.list_available(&"hunter").filter(func(m: MissionInstance) -> bool:
		return m.data.kind == MissionData.Kind.DAILY).map(func(m: MissionInstance) -> StringName: return m.data.id)
	var today: Array = of_day.call()
	check_equal(today.size(), 3, "three tasks")
	Missions.refresh()
	check_equal(of_day.call(), today, "the same all day")
	for m in Missions.list_available(&"hunter"):
		if m.data.kind == MissionData.Kind.DAILY:
			Missions.accept(m)
			Missions._on_advanced(m, 99)
			break
	check_equal((of_day.call() as Array).size(), 2, "a finished task does not come back today")
	day -= 3
	check(not Missions.board.check_day(), "turning the clock back is no new day")
	Missions.refresh()
	check_equal((of_day.call() as Array).size(), 2, "and brings nothing")
	day += 4
	check(Missions.board.check_day(), "tomorrow")
	Missions.refresh()
	check_equal((of_day.call() as Array).size(), 3, "new tasks")
	_stop()


func test_dinosaur_missions() -> void:
	_start(&"dinosaur", 10)
	Profile.dinosaur_mode_unlocked = true
	Profile.select_dinosaur(&"velociraptor")
	Profile.owned_dinosaurs.append(&"velociraptor")
	Profile.select_dinosaur(&"velociraptor")
	for m in Missions.list_available(&"dinosaur"):
		check(MissionBoard.possible(m.data), "%s impossible for a raptor" % m.data.id)
		check(str(m.data.conditions.get("diet", "carnivore")) == "carnivore", "a raptor does not graze")
	var drink := _take(&"dino_first_water")
	Events.dino_activity_done.emit(&"drink", Vector3.ZERO)
	check_equal(drink.state, MissionInstance.State.CLAIMED, "drank")
	var voice := _take(&"dino_voice")
	for x: float in [0.0, 10.0, 70.0, 140.0]:
		Events.noise_emitted.emit(Vector3(x, 0, 0), 120.0, hunter, &"roar")
	check_equal(voice.state, MissionInstance.State.CLAIMED, "three places, one of them repeated")
	var duel := _take(&"dino_challenge")
	PaperDinosaur.make(bench, &"velociraptor").down(hunter)
	check(duel.is_active(), "an ordinary animal is no duel")
	var coins := Profile.coins
	PaperDinosaur.make(bench, &"velociraptor", &"alpha").down(hunter)
	check_equal(duel.state, MissionInstance.State.CLAIMED, "the alpha is")
	check(Profile.coins > coins, "and pays")
	_stop()


func test_saving() -> void:
	# whatever the board offers
	for i in 25:
		board_seed = i
		_save_and_load()
	board_seed = 7


func _save_and_load() -> void:
	_start(&"hunter", 7)
	var m := _take(&"raptors_at_the_fence")
	_trophy(&"velociraptor")
	var x := _take(&"old_forest")
	x.begin_stage(1)
	x.count_once("5_5")
	Missions.track(x)
	Missions.board.finished(MissionInstance.from_data(Db.mission(&"first_light")))
	var offers := Missions.list_available(&"hunter").map(func(o: MissionInstance) -> StringName: return o.data.id)
	var text := JSON.stringify(Missions.save_state())
	Missions.load_state({})
	check(Missions.active.is_empty(), "empty after a reset")
	Missions.load_state(JSON.parse_string(text))
	check_equal(Missions.active.size(), 2, "two running missions")
	check_equal(Missions.active[0].progress, m.progress, "progress")
	check_equal(Missions.active[1].stage(), 1, "stage")
	check(not Missions.active[1].count_once("5_5"), "counted places stay counted")
	check(Missions.tracked == Missions.active[1], "tracked mission")
	check_equal(int(Missions.board.story_done.get(&"hunter", 0)), 1, "story")
	for id: StringName in offers:
		if Db.mission(id).kind == MissionData.Kind.CONTRACT:
			check(Missions.available.any(func(o: MissionInstance) -> bool: return o.data.id == id), "offer %s kept" % id)
	Missions.load_state({"active": [{"id": "no_such_mission"}, {}], "offers": [{"id": 5}]})
	check(Missions.active.is_empty(), "unknown missions are dropped")
	_stop()


func test_achievements_unlock_once() -> void:
	Profile.load_state({})
	Achievements.load_state({})
	var heard: Array[StringName] = []
	var listen := func(id: StringName) -> void: heard.append(id)
	Events.achievement_unlocked.connect(listen)
	Profile.add_stat(&"trophies")
	Profile.add_stat(&"trophies")
	check_equal(heard.count(&"first_trophy"), 1, "once")
	check(Profile.coins >= 15, "paid")
	check_near(Achievements.progress(Db.achievement(&"hunter_10")), 0.2, 0.001, "two of ten")
	Events.achievement_unlocked.disconnect(listen)
	Profile.load_state({})
	Achievements.load_state({})
