## Packs the solved atmosphere (azimuth x view height x sun height) and the sunlight colours as plain images.
## SkyDirector turns them into 3D textures, because a headless run cannot store textures.
## godot --headless --path . --script res://tools/world/pack_sky.gd
extends SceneTree

const SRC := "res://.scratch/sky/"


func _initialize() -> void:
	for name: String in ["air", "haze"]:
		var raw := FileAccess.get_file_as_bytes(SRC + name + ".bin")
		var img := Image.create_from_data(SkyDirector.AIR_W, SkyDirector.AIR_H * SkyDirector.AIR_D, false, Image.FORMAT_RGBAH, raw)
		print(name, ": ", error_string(ResourceSaver.save(img, "res://data/world/sky_%s.res" % name, ResourceSaver.FLAG_COMPRESS)))
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SRC + "sky.json"))
	var light := Image.create_empty(SkyDirector.AIR_D, 2, false, Image.FORMAT_RGBAF)
	for s in SkyDirector.AIR_D:
		light.set_pixel(s, 0, Color(j["sun"][s][0], j["sun"][s][1], j["sun"][s][2]))
		light.set_pixel(s, 1, Color(j["dome"][s][0], j["dome"][s][1], j["dome"][s][2]))
	print("light: ", error_string(ResourceSaver.save(light, "res://data/world/sky_light.res")))
	quit()
