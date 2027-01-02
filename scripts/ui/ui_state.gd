## Small things the interface remembers between sessions. Saved as section "ui" by the save manager, which talks to this
## script directly, so everything is static.
class_name UiState
extends RefCounted

## Mode that PLAY continues.
static var last_mode: StringName = &"hunter"
## Weapons and species the player has already looked at; everything else that became available gets a mark.
static var seen: Dictionary = {}
static var minimap_range: float = 120.0
## First start: language and quality have been chosen, hints may be shown.
static var hints_shown: Dictionary = {}


static func save_state() -> Dictionary:
	return {"last_mode": str(last_mode), "seen": seen.keys(), "minimap_range": minimap_range, "hints": hints_shown.keys()}


static func load_state(data: Dictionary) -> void:
	last_mode = StringName(str(data.get("last_mode", "hunter")))
	minimap_range = clampf(float(data.get("minimap_range", 120.0)), 60.0, 400.0)
	seen = _to_set(data.get("seen", []))
	hints_shown = _to_set(data.get("hints", []))


static func mark_seen(id: StringName) -> void:
	if not seen.has(str(id)):
		seen[str(id)] = true
		Save.request_save()


static func is_new(id: StringName) -> bool:
	return not seen.has(str(id))


## The mode that can really be played now.
static func playable_mode() -> StringName:
	return &"dinosaur" if last_mode == &"dinosaur" and Profile.dinosaur_mode_unlocked else &"hunter"


static func remember_mode(mode: StringName) -> void:
	last_mode = mode
	Save.request_save()


static func _to_set(list: Variant) -> Dictionary:
	var out: Dictionary = {}
	if list is Array:
		for v: Variant in list:
			out[str(v)] = true
	return out
