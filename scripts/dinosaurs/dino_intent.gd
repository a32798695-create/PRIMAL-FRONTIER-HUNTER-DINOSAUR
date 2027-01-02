## What a brain wants its body to do. The body (Dinosaur) never asks who is thinking: an AiBrain or the player's PlayerBrain.
class_name DinoIntent
extends RefCounted

## Wanted direction on the ground (world space, length 0..1) and speed in m/s.
var direction: Vector3 = Vector3.ZERO
var speed: float = 0.0
## Turn towards this direction while standing.
var face: Vector3 = Vector3.ZERO
## World point the head follows, or Vector3.INF.
var look_at: Vector3 = Vector3.INF
## &"" stands or moves, otherwise eat, drink, alert, rest, sleep.
var posture: StringName = &""
## One-shot request: attack, ability_1, ability_2, roar, hurt. Consumed by the body.
var action: StringName = &""
## Who an attack or ability is meant for (may be null).
var target: Node3D = null


func stop() -> void:
	direction = Vector3.ZERO
	speed = 0.0


func go(dir: Vector3, p_speed: float) -> void:
	dir.y = 0.0
	direction = dir.normalized() if dir.length_squared() > 0.0001 else Vector3.ZERO
	speed = p_speed
	posture = &""
