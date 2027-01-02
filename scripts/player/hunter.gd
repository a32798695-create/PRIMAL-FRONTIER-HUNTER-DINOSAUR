## The player in HUNTER mode. This script wires the parts together and decides their order; the work is done in the components.
##
## Physics tick: input -> motor -> vitals, exposure -> projectiles.   Frame: camera -> binoculars, weapons -> view model -> interaction.
class_name Hunter
extends CharacterBody3D

const RESPAWN_DELAY := 4.2
const DEATH_FEE := 0.05

@onready var motor: HunterMotor = $Motor
@onready var vitals: HunterVitals = $Vitals
@onready var footsteps: HunterFootsteps = $Footsteps
@onready var exposure: HunterExposure = $Exposure
@onready var interaction: HunterInteraction = $Interaction
@onready var head: HunterCamera = $Head
@onready var flashlight: Flashlight = $Head/Camera3D/Flashlight
@onready var view_model: ViewModel = $Head/Camera3D/ViewModel
@onready var weapons: WeaponController = $Weapons
@onready var projectiles: Projectiles = $Projectiles
@onready var shells: ShellEjector = $Shells
@onready var binoculars: Binoculars = $Binoculars

var status := HunterStatus.new()

## False while a menu, a cut or death owns the player.
var controls_enabled: bool = true

var _respawn_in: float = 0.0
var _blind := BlindOverlay.new()


func _ready() -> void:
	add_to_group(&"player")
	motor.setup(self, $Collider as CollisionShape3D)
	footsteps.setup(self, motor)
	exposure.setup(motor)
	head.setup(self, motor, vitals)
	interaction.setup(self, head.camera)
	view_model.setup(head, motor, vitals)
	weapons.setup(self, view_model, projectiles)
	binoculars.setup(self, head, motor, vitals)
	motor.landed.connect(vitals.fall)
	motor.jumped.connect(vitals.jump_effort)
	motor.stance_toggled.connect(_on_stance_toggled)
	vitals.died.connect(_on_died)
	add_child(_blind)
	head.camera.make_current()
	_publish_start.call_deferred()


func _unhandled_input(event: InputEvent) -> void:
	if not can_act():
		return
	if event.is_action_pressed(&"jump"):
		binoculars.set_active(false)
		status.struggle()
		motor.request_jump()
	elif event.is_action_pressed(&"crouch"):
		motor.toggle_crouch()
		Audio.play_2d(&"player.crouch", -6.0)
	elif event.is_action_pressed(&"flashlight"):
		flashlight.toggle()
	elif event.is_action_pressed(&"binoculars"):
		binoculars.toggle()
	elif not binoculars.handle_input(event):
		weapons.handle_input(event)


func _physics_process(delta: float) -> void:
	var act := can_act()
	motor.move_input = PlayerInput.move_vector() if act else Vector2.ZERO
	motor.wants_sprint = act and PlayerInput.wants_sprint()
	motor.can_sprint = vitals.can_sprint()
	status.tick(delta)
	motor.status_factor = status.speed_factor()
	weapons.shock = status.unrest()
	if motor.wants_sprint and motor.crouched and motor.move_input.y > 0.5:
		motor.set_crouched(false)
	motor.tick(delta)
	head.remember_tick()
	vitals.tick(delta, motor.sprinting and motor.ground_speed > 1.0, motor.swimming)
	exposure.tick(delta, flashlight.on)
	weapons.physics_update(delta)
	if _respawn_in > 0.0:
		_respawn_in -= delta
		if _respawn_in <= 0.0:
			respawn()


func _process(delta: float) -> void:
	head.update(delta)
	flashlight.update(delta, head.look_delta)
	_blind.set_amount(status.blindness() if vitals.alive else 0.0)
	weapons.suspended = binoculars.active or binoculars.raised > 0.4
	weapons.update(delta, can_act())
	binoculars.update(delta, can_act())
	interaction.update(delta, can_act() and not binoculars.active)


func can_act() -> bool:
	return controls_enabled and vitals.alive and status.can_act()


# --- actor contract -------------------------------------------------------------------------------

func apply_damage(info: DamageInfo) -> void:
	vitals.apply(info)
	if info.amount > 4.0:
		binoculars.set_active(false)
	if info.impulse > 0.0 and vitals.alive:
		var push := info.direction * info.impulse
		velocity += Vector3(push.x, clampf(push.y, 0.0, 4.0) + minf(info.impulse * 0.25, 2.5), push.z)
		motor.on_floor = false
	head.add_trauma(clampf(info.amount * 0.018, 0.1, 0.7))
	Haptics.hurt(info.amount)


## Called by dinosaur abilities: slow, stun, pinned, panic, blind. See HunterStatus.
func apply_status(id: StringName, seconds: float, strength: float, _source: Node) -> void:
	if not vitals.alive or not status.apply(id, seconds, strength):
		return
	head.add_trauma(0.35)
	Haptics.pulse(60, 0.6)
	if status.has(&"pinned"):
		Events.toast.emit("Pinned down: tap jump to break free", &"warning", &"jump")


func is_alive() -> bool:
	return vitals.alive


func get_faction() -> StringName:
	return &"human"


func get_visibility_factor() -> float:
	return exposure.factor if vitals.alive else 0.0


func get_body_radius() -> float:
	return HunterMotor.RADIUS


# --- death and waking up --------------------------------------------------------------------------

func _on_died(cause: StringName) -> void:
	head.set_dead(true)
	status.clear()
	interaction.clear()
	flashlight.set_on(false)
	# five percent of what this session earned, never the purse (DESIGN.md 3)
	var fee := mini(int(float(Game.session.get("coins", 0)) * DEATH_FEE), Profile.coins)
	if fee > 0:
		Profile.spend_coins(fee, &"death")
	_respawn_in = RESPAWN_DELAY
	Events.player_died.emit(self, cause)


func respawn() -> void:
	_respawn_in = 0.0
	var spot := _wake_up_spot()
	motor.set_crouched(false)
	motor.teleport(WorldInfo.ground(spot["position"]) + Vector3.UP * 0.1)
	rotation.y = float(spot.get("yaw", 0.0))
	vitals.restore()
	vitals.protected_for = 4.0
	head.set_dead(false)
	head.pitch = 0.0
	head.snap()
	Events.player_respawned.emit(self)


## Nearest camp the player has found; the spawn camp always counts as found.
func _wake_up_spot() -> Dictionary:
	var best: Dictionary = {}
	var best_d := INF
	for p: Dictionary in WorldInfo.pois(&"camp") + WorldInfo.pois(&"spawn_hunter"):
		if p["kind"] == &"camp" and p["id"] not in Profile.discovered_pois:
			continue
		var d := global_position.distance_squared_to(p["position"])
		if d < best_d:
			best_d = d
			best = p
	return best if not best.is_empty() else {"position": Vector3.ZERO, "yaw": 0.0}


func _on_stance_toggled(crouched: bool) -> void:
	Events.stance_changed.emit(crouched)


func _publish_start() -> void:
	vitals.restore()
	Events.stance_changed.emit(motor.crouched)
