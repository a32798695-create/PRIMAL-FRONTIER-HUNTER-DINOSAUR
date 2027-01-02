## Payout, freshness, purchases, unlocking, growth.
extends HunterTest


## Achievements pay as well; tests that count every coin switch them off.
func _without_achievements() -> void:
	Achievements.unlocked.assign(Db.achievements.map(func(a: AchievementData) -> StringName: return a.id))


func _hunt(species: StringName, more: Dictionary = {}) -> HuntRewards.Hunt:
	var h := HuntRewards.Hunt.new()
	h.species = Db.dinosaur(species)
	h.hits = 2
	h.distance = 20.0
	h.level = 30
	for k: String in more:
		h.set(k, more[k])
	return h


func test_base_payout_stays_in_the_promised_ranges() -> void:
	var wanted: Array[Vector2i] = [Vector2i(15, 30), Vector2i(40, 75), Vector2i(100, 180), Vector2i(220, 350)]
	for d: DinosaurData in Db.dinosaurs:
		for size: float in [0.0, 1.0]:
			var s := HuntRewards.compute(_hunt(d.id, {"size": size}))
			check(s["coins"] >= wanted[d.tier].x and s["coins"] <= wanted[d.tier].y, "%s pays %d outside %s" % [d.id, s["coins"], wanted[d.tier]])
			check((s["factors"] as Array).is_empty(), "a plain hunt has no factors")


func test_factors_multiply_and_are_listed() -> void:
	var plain := float(HuntRewards.compute(_hunt(&"triceratops"))["coins"])
	check_near(HuntRewards.compute(_hunt(&"triceratops", {"variant": &"alpha"}))["coins"], plain * 2.0, 1.0, "alpha")
	check_near(HuntRewards.compute(_hunt(&"triceratops", {"level": 1, "licence_needed": 5}))["coins"], plain * 0.4, 1.0, "no licence")
	check_near(HuntRewards.compute(_hunt(&"triceratops", {"tranquilized": true}))["coins"], plain * 1.15, 1.0, "research")
	check_near(HuntRewards.compute(_hunt(&"triceratops", {"freshness": 0.25}))["coins"], plain * 0.25, 1.0, "freshness")
	var best := HuntRewards.compute(_hunt(&"triceratops", {"hits": 1, "zone": &"heart", "unseen": true, "distance": 400.0}))
	check_near(best["coins"], plain * 1.4, 1.5, "quality is capped at 1.4")
	var product := 1.0
	for f: Dictionary in best["factors"]:
		product *= float(f["value"])
	check_near(float(best["base"]) * product, best["coins"], 1.5, "the listed factors explain the coins")
	for key: String in ["coins", "xp", "base", "factors", "length_m", "mass_kg", "variant", "tranquilized", "zone", "distance_m", "record"]:
		check(best.has(key), "summary lacks " + key)
	check_equal(HuntRewards.compute(_hunt(&"triceratops", {"size": 0.3})), HuntRewards.compute(_hunt(&"triceratops", {"size": 0.3})), "deterministic")


func test_freshness_falls_and_recovers() -> void:
	var f := Freshness.new()
	var seen: Array[float] = []
	for i in 7:
		seen.append(f.factor(&"velociraptor"))
		f.record(&"velociraptor")
	check_equal(seen, [1.0, 0.85, 0.7, 0.5, 0.35, 0.25, 0.25] as Array[float], "seven raptors in a row")
	f.record(&"stegosaurus")
	f.record(&"stegosaurus")
	check_near(f.factor(&"velociraptor"), 0.25, 0.001, "the same other species twice is no variety")
	f.record(&"triceratops")
	check_near(f.factor(&"velociraptor"), 0.35, 0.001, "two other species win back a step")
	for i in 60:
		f.tick(10.0)
	check_near(f.factor(&"velociraptor"), 0.5, 0.001, "ten minutes win back a step")
	var copy := Freshness.new()
	copy.load_state(JSON.parse_string(JSON.stringify(f.save_state())))
	check_near(copy.factor(&"velociraptor"), 0.5, 0.001, "saved")
	copy.load_state({"velociraptor": [99, -5, []], "x": "broken"})
	check_near(copy.factor(&"velociraptor"), 0.25, 0.001, "broken saves are clamped")


func test_trophy_is_paid_once_and_only_for_own_hunts() -> void:
	Profile.load_state({})
	Game.begin(&"hunter")
	var hunter := Node3D.new()
	bench.add_child(hunter)
	Game.register_player(hunter)
	var d := PaperDinosaur.make(bench, &"parasaurolophus")
	Trophies.note_hit(d, Engine.get_physics_frames())
	d.down(hunter, DamageInfo.Kind.BULLET, &"heart", 60.0)
	check(d.trophy.enabled, "the trophy can be claimed")
	check(Game.markers.size() == 1, "the fallen animal is marked")
	var before := Profile.coins
	d.trophy.interacted.emit(hunter)
	var paid := Profile.coins - before
	check(paid >= 47 and paid <= 120, "paid %d" % paid)
	check(Game.markers.is_empty(), "marker gone")
	d.trophy.interacted.emit(hunter)
	check_equal(Profile.coins - before, paid, "paid once")
	check_equal(Profile.get_stat(&"hunted.parasaurolophus"), 1.0, "counted once")
	check_near(Profile.freshness.factor(&"parasaurolophus"), 0.85, 0.001, "freshness booked")
	var other := PaperDinosaur.make(bench, &"stegosaurus")
	var npc := Node3D.new()
	bench.add_child(npc)
	other.down(npc)
	check(not other.trophy.enabled, "animals brought down by others are no trophies")
	Game.finish()


func test_weapon_purchase_rules() -> void:
	_without_achievements()
	Profile.load_state({})
	check_equal(Profile.owned_weapons, [&"basic_hunting_rifle"] as Array[StringName], "starting inventory")
	check_equal(Profile.coins, 0, "no gift of coins")
	check_equal(Profile.weapon_purchase_state(&"classic_rifle"), &"level", "level gate")
	check(not Profile.buy_weapon(&"classic_rifle"), "cannot buy below the level")
	Profile.level = 30
	check_equal(Profile.weapon_purchase_state(&"classic_rifle"), &"coins", "coin gate")
	check(not Profile.buy_weapon(&"classic_rifle"), "cannot buy without coins")
	var total := 0
	for w: WeaponData in Db.weapons:
		if w.price > 0:
			Profile.add_coins(w.price, &"test")
			check(Profile.buy_weapon(w.id), "can buy %s" % w.id)
			total += 1
			check_equal(Profile.coins, 0, "exactly the price is taken for %s" % w.id)
			check(not Profile.buy_weapon(w.id), "%s is sold once" % w.id)
	check_equal(total, 14, "fourteen weapons for sale")
	check(Profile.equip_weapon(&"legendary_hunter_rifle", 1), "equip")
	check(Profile.equip_weapon(&"legendary_hunter_rifle", 0), "move to another slot")
	check_equal(Profile.equipped_weapons.count(&"legendary_hunter_rifle"), 1, "never carried twice")


func test_dinosaur_mode_unlock_and_market() -> void:
	_without_achievements()
	Profile.load_state({})
	Profile.add_coins(4999, &"test")
	check(not Profile.can_unlock_dinosaur_mode() and not Profile.unlock_dinosaur_mode(), "4 999 are not enough")
	check(not Profile.buy_dinosaur(&"dilophosaurus"), "the market is closed before")
	Profile.add_coins(1, &"test")
	check(Profile.unlock_dinosaur_mode(), "5 000 open the mode")
	check_equal(Profile.coins, 5000, "the coins stay")
	check(Profile.owns_dinosaur(&"velociraptor") and Profile.selected_dinosaur == &"velociraptor", "first dinosaur")
	check(not Profile.unlock_dinosaur_mode(), "only once")
	check(Profile.buy_dinosaur(&"dilophosaurus") and Profile.coins == 3500, "market works")
	check_equal(Profile.growth_state(&"velociraptor"), &"earn", "growth wants earnings of this animal")
	Game.begin(&"dinosaur")
	Profile.add_coins(Profile.growth_price(&"velociraptor"), &"test")
	Game.finish()
	check(Profile.buy_growth(&"velociraptor") and Profile.growth_stage(&"velociraptor") == 1, "one stage")
	check_near(Profile.growth_factor(&"velociraptor"), 1.06, 0.0001, "six percent")
	check_equal(Profile.growth_state(&"velociraptor"), &"earn", "the earnings are used up")


func test_profile_survives_saving() -> void:
	Profile.load_state({})
	Profile.level = 9
	Profile.add_coins(7777, &"test")
	Profile.unlock_dinosaur_mode()
	Profile.buy_weapon(&"compact_shotgun")
	Profile.equip_weapon(&"compact_shotgun", 1)
	Profile.discover_territory(&"swamp")
	Profile.discover_poi(&"cave_1")
	Profile.freshness.record(&"velociraptor")
	Profile.dinosaur_growth[&"velociraptor"] = 2
	var a := JSON.stringify(Profile.save_state())
	Profile.load_state(JSON.parse_string(a))
	check_equal(JSON.stringify(Profile.save_state()), a, "identical after a round trip")
	check_equal(Profile.coins, 7077, "coins")
	check(Profile.equipped_weapons[1] == &"compact_shotgun" and Profile.growth_stage(&"velociraptor") == 2, "typed again after JSON")
	Profile.load_state({})


func test_exploration_pays_once() -> void:
	Profile.load_state({})
	var world := PaperWorld.new()
	bench.add_child(world)
	Game.begin(&"hunter")
	var places := Places.new()
	places.update(Vector3(-480, 0, -580))
	var first := Profile.coins
	check(first >= 50, "a new territory pays (%d)" % first)
	check(&"mountain_forest" in Profile.discovered_territories, "remembered")
	places.update(Vector3(160, 0, -560))
	check(&"camp_4" in Profile.discovered_pois, "camp found")
	var second := Profile.coins
	places.update(Vector3(-480, 0, -580))
	places.update(Vector3(160, 0, -560))
	check_equal(Profile.coins, second, "only the first visit pays")
	places.free()
	Game.finish()


func test_no_endless_easy_money() -> void:
	# an hour of nothing but the easiest prey must pay far less than an hour of varied hunting
	_without_achievements()
	Profile.load_state({})
	Profile.level = 30
	var farm := 0
	for i in 20:
		Profile.freshness.tick(180.0)
		farm += int(HuntRewards.compute(_hunt(&"velociraptor", {"freshness": Profile.freshness.factor(&"velociraptor")}))["coins"])
		Profile.freshness.record(&"velociraptor")
	check(farm < 20 * 27 * 0.45, "twenty raptors in an hour pay %d" % farm)
	# the same for activities of the dinosaur
	var graze := 0
	Profile.freshness.load_state({})
	for i in 60:
		Profile.freshness.tick(60.0)
		graze += int(DinoRewards.activity(&"eat", 3, Profile.freshness.factor(&"do.eat"))["coins"])
		Profile.freshness.record(&"do.eat")
	check(graze <= 150, "an hour of eating pays %d" % graze)
	Profile.load_state({})
