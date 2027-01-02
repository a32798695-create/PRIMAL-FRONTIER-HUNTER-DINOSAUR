## Static description of one species. One .tres per species in res://data/dinosaurs/.
class_name DinosaurData
extends Resource

enum Diet { HERBIVORE, CARNIVORE, PISCIVORE, OMNIVORE }
## Drives rewards: SMALL 15-30, MEDIUM 40-75, DANGEROUS 100-180, APEX 220-350 coins.
enum Tier { SMALL, MEDIUM, DANGEROUS, APEX }
enum Temperament { SKITTISH, NEUTRAL, DEFENSIVE, TERRITORIAL, AGGRESSIVE }

@export var id: StringName
@export var order: int = 0
@export var display_name: String = ""
@export var latin_name: String = ""
@export_multiline var description: String = ""
@export var tier: Tier = Tier.SMALL
@export var diet: Diet = Diet.HERBIVORE
@export var temperament: Temperament = Temperament.NEUTRAL

@export_group("Body")
@export var length_m: float = 4.0
## Height at the top of the head in a neutral stance.
@export var height_m: float = 1.8
@export var mass_kg: float = 300.0
## Radius of the movement capsule / footprint used for steering.
@export var body_radius: float = 0.6
@export var footprint_size: float = 0.3

@export_group("Vitality")
@export var max_health: float = 120.0
## 0..1 share of damage removed on body hits before penetration.
@export_range(0.0, 0.9) var armor: float = 0.0
## Sedation units needed to put it to sleep.
@export var tranq_resistance: float = 50.0
@export var head_multiplier: float = 2.5
@export var heart_multiplier: float = 1.8
@export var limb_multiplier: float = 0.7

@export_group("Movement")
@export var walk_speed: float = 1.6
@export var run_speed: float = 9.0
@export var acceleration: float = 5.0
@export var turn_rate_deg: float = 120.0
## Seconds of full running before it must slow down.
@export var stamina_seconds: float = 20.0
@export var can_swim: bool = false

@export_group("Combat")
@export var attack_damage: float = 15.0
@export var attack_range: float = 2.0
@export var attack_cooldown: float = 1.6
## Share of a blow that the player's hunter takes from a wild animal: nobody would survive the real one. Measured by
## tests/dinosaurs/test_balance.tscn.
@export var people_damage: float = 0.55

@export_group("Senses")
@export var sight_range: float = 70.0
@export var sight_fov_deg: float = 160.0
## Multiplier on the radius of heard noises.
@export var hearing: float = 1.0
@export var smell_range: float = 40.0

@export_group("Ecology")
@export var group_min: int = 1
@export var group_max: int = 1
## Territory ids (see docs/DESIGN.md) where the species lives, most typical first.
@export var habitats: Array[StringName] = []
## &"day", &"night" or &"any"
@export var activity: StringName = &"day"
## Relative spawn weight inside its habitats.
@export var abundance: float = 1.0

@export_group("Hunter economy")
@export var reward_min: int = 15
@export var reward_max: int = 30
@export var xp_reward: int = 20

@export_group("Dinosaur mode")
@export var playable: bool = true
## Price in the DINOSAUR MARKET. 0 = granted when the mode is unlocked.
@export var market_price: int = 0
@export var ability_1: StringName
@export var ability_2: StringName
## Player-controlled multipliers on health and damage, for balance.
@export var player_health_multiplier: float = 1.0
@export var player_damage_multiplier: float = 1.0

@export_group("Assets")
## res://scenes/dinosaurs/<id>.tscn, root script Dinosaur.
@export_file("*.tscn") var scene_path: String = ""
@export_file("*.png", "*.webp", "*.svg") var icon_path: String = ""
## Sound ids are "dino.<id>.idle|alert|roar|attack|hurt|death|step".
@export var voice_pitch: float = 1.0


func is_predator() -> bool:
	return diet == Diet.CARNIVORE or diet == Diet.PISCIVORE


func tier_name() -> String:
	return ["Small", "Medium", "Dangerous", "Apex"][tier]
