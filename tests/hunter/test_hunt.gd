## A complete hunt on a real dinosaur: shot, fall, trophy, payout. Uses the finished species scenes instead of a dummy.
extends HunterTest

const REX := "res://scenes/dinosaurs/tyrannosaurus_rex.tscn"

var hunter: Hunter
var rex: Dinosaur


func _start(distance: float = 30.0, weapon: StringName = &"basic_hunting_rifle") -> void:
	Achievements.unlocked.assign(Db.achievements.map(func(a: AchievementData) -> StringName: return a.id))
	Profile.load_state({})
	Profile.level = 30
	if weapon not in Profile.owned_weapons:
		Profile.owned_weapons.append(weapon)
	Profile.equip_weapon(weapon, 0)
	var world := CourseWorld.new()
	bench.add_child(world)
	WorldInfo.register_world(world)
	Game.begin(&"hunter")
	hunter = (load("res://scenes/hunter/hunter.tscn") as PackedScene).instantiate() as Hunter
	bench.add_child(hunter)
	hunter.global_position = Vector3(0, 0.1, 30)
	Game.register_player(hunter)
	rex = (load(REX) as PackedScene).instantiate() as Dinosaur
	bench.add_child(rex)
	rex.global_position = Vector3(0, 0, 30.0 - distance)
	rex.rotation.y = PI * 0.5
	rex.reset(&"", 0.5)
	await seconds(1.6)


func _stop() -> void:
	Game.finish()
	Profile.load_state({})


## Turns the hunter's eyes to a hit zone.
func _look_at(zone: StringName) -> void:
	var box: Hitbox = null
	for h: Node in rex.find_children("*", "Hitbox", true, false):
		if (h as Hitbox).zone == zone:
			box = h as Hitbox
	check(box != null, "no zone %s" % zone)
	if box == null:
		return
	var to := box.global_position - hunter.head.camera.global_position
	hunter.rotation.y = atan2(-to.x, -to.z)
	hunter.head.pitch = rad_to_deg(atan2(to.y, Vector2(to.x, to.z).length()))


func test_shot_fall_trophy_and_payout() -> void:
	await _start()
	var before := Profile.coins
	press(&"aim")
	await seconds(0.8)
	rex.health = 20.0
	_look_at(&"heart")
	await frames(3)
	_look_at(&"heart")
	tap(&"fire")
	await seconds(0.6)
	release(&"aim")
	check(not rex.is_alive(), "the animal is down (health %.0f)" % rex.health)
	var trophy := rex.get_node(^"Trophy") as Interactable
	check(trophy.enabled, "the trophy is offered")
	check_equal(Profile.coins, before, "nothing is paid for the shot")
	# walk up to it and hold the button
	await seconds(2.5)
	var at := trophy.global_position
	hunter.motor.teleport(Vector3(at.x + 1.6, 0.05, at.z))
	hunter.rotation.y = PI * 0.5
	hunter.head.pitch = -35.0
	await seconds(0.4)
	check(hunter.interaction.focus == trophy, "the trophy is in focus")
	press(&"interact")
	await seconds(trophy.hold_time + 0.5)
	release(&"interact")
	var d := Db.dinosaur(&"tyrannosaurus_rex")
	var paid := Profile.coins - before
	check(paid >= d.reward_min and paid <= int(d.reward_max * 1.4) + 1, "paid %d" % paid)
	check(not trophy.enabled, "claimed")
	check_equal(Profile.get_stat(&"hunted.tyrannosaurus_rex"), 1.0, "in the statistics")
	await _stop()


func test_sleeping_animal_is_measured_once() -> void:
	await _start(20.0, &"tranquilizer_rifle")
	rex.sedation = rex.data.tranq_resistance - 1.0
	press(&"aim")
	await seconds(0.9)
	_look_at(&"body")
	await frames(3)
	_look_at(&"body")
	tap(&"fire")
	await seconds(1.0)
	release(&"aim")
	check(rex.is_alive() and not rex.is_active(), "asleep")
	var trophy := rex.get_node(^"Trophy") as Interactable
	check(trophy.enabled, "can be measured")
	var before := Profile.coins
	trophy.interacted.emit(hunter)
	var paid := Profile.coins - before
	check(paid > 290, "research pays %d" % paid)
	check_equal(Profile.get_stat(&"tranquilized.tyrannosaurus_rex"), 1.0, "counted as research")
	rex.call(&"_wake")
	await seconds(0.3)
	var info := DamageInfo.new()
	info.source = hunter
	info.weapon = Db.weapon(&"tranquilizer_rifle")
	info.kind = DamageInfo.Kind.TRANQUILIZER
	info.tranq_power = 5000.0
	info.zone = &"body"
	rex.apply_damage(info)
	await seconds(0.3)
	check(not trophy.enabled, "the same animal is not measured twice")
	trophy.interacted.emit(hunter)
	check_equal(Profile.coins - before, paid, "and not paid twice")
	# the pool hands the same node out as another animal
	bench.remove_child(rex)
	bench.add_child(rex)
	rex.reset(&"alpha", 0.9)
	info.tranq_power = 0.0
	info.kind = DamageInfo.Kind.BULLET
	info.amount = 99999.0
	rex.apply_damage(info)
	await frames(2)
	check(trophy.enabled, "a new animal is a new trophy")
	await _stop()
