## All sounds of the game with their mixing data. Written by tools/audio/build.py into data/audio/sounds.tres; do not edit by hand.
class_name SoundTable
extends Resource

## id -> {files: Array of paths, bus, volume (dB), pitch (random share), loop, size (m), range (m), voices, priority 0..9, gap (s)}
@export var entries: Dictionary = {}
