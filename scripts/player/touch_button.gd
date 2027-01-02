## State of one on-screen button.
class_name TouchButton
extends RefCounted

## PULSE: down while the finger is down. LATCH: a short tap keeps it on, a long press works like holding a key.
enum Mode { PULSE, LATCH }

var id: StringName
var center: Vector2
var radius: float
var icon: StringName
var action: StringName
var mode: Mode = Mode.PULSE
## Only visible while there is something to do with it.
var context: bool = false
var primary: bool = false
## Moving the finger on it also turns the camera.
var drags_look: bool = false

var visible: bool = true
## Another system reports the function as switched on (crouched, light on).
var active: bool = false
var latched: bool = false
## Finger index, -1 = none.
var finger: int = -1
## Smoothed 0..1 for drawing.
var press: float = 0.0
var fade: float = 1.0
var cooldown_left: float = 0.0
var cooldown_total: float = 0.0
## 0..1 ring of a hold-to-use action.
var progress: float = 0.0


func down() -> bool:
	return finger >= 0 or latched


## Fingers are less exact than mice: a little more than the visible disc counts.
func hit(at: Vector2) -> bool:
	return visible and at.distance_to(center) <= radius * 1.18 + 6.0


func cooldown_ratio() -> float:
	return clampf(cooldown_left / cooldown_total, 0.0, 1.0) if cooldown_total > 0.0 else 0.0


## Returns true while something still moves.
func animate(delta: float) -> bool:
	var p := move_toward(press, 1.0 if down() else 0.0, delta * (16.0 if finger >= 0 else 9.0))
	var f := move_toward(fade, 1.0 if visible else 0.0, delta * 7.0)
	var moving := p != press or f != fade or cooldown_left > 0.0
	press = p
	fade = f
	cooldown_left = maxf(cooldown_left - delta, 0.0)
	return moving
