## Guesses a graphics level that runs smoothly on this device. Only used on the very first start and as the
## recommendation in the settings; the player always has the last word.
class_name DeviceProfile
extends RefCounted

## [pattern in the lower-case adapter name, level]. First match wins, so precise patterns come first.
## "{a-b}" matches a number in that range directly after the text before it.
const GPUS: Array = [
	["adreno (tm) {300-619}", 0], ["adreno (tm) {620-649}", 1], ["adreno (tm) {650-699}", 2], ["adreno (tm) {700-719}", 0],
	["adreno (tm) {720-739}", 2], ["adreno (tm) {740-799}", 3], ["adreno (tm) {800-819}", 2], ["adreno (tm) {820-999}", 3],
	["immortalis", 3], ["mali-g{31-59}", 0], ["mali-g{60-69}", 1], ["mali-g{70-76}", 1], ["mali-g{77-79}", 2],
	["mali-g{300-599}", 1], ["mali-g{600-714}", 2], ["mali-g{715-999}", 3], ["mali-t", 0], ["mali", 1],
	["xclipse {500-599}", 2], ["xclipse {900-939}", 2], ["xclipse {940-999}", 3], ["maleoon", 2],
	["powervr rogue", 0], ["powervr b", 1], ["powervr d", 2], ["powervr", 0],
	["apple a{7-12}", 1], ["apple a{13-13}", 2], ["apple", 3],
	["geforce", 3], ["nvidia", 3], ["radeon rx", 3], ["radeon pro", 3], ["arc(tm)", 3], ["iris", 1], ["uhd graphics", 1], ["hd graphics", 0],
	["radeon", 2], ["llvmpipe", 2], ["swiftshader", 2],
]


static func recommended_level() -> int:
	var level := level_for(RenderingServer.get_video_adapter_name())
	if level < 0:
		level = 1 if OS.has_feature("mobile") else 2
	var gigabytes := float(OS.get_memory_info().get("physical", 0)) / 1073741824.0
	if gigabytes > 0.5 and OS.has_feature("mobile"):
		if gigabytes < 3.3:
			level = 0
		elif gigabytes < 5.3:
			level = mini(level, 1)
	return level


## -1 = unknown adapter.
static func level_for(adapter: String) -> int:
	var text := adapter.to_lower()
	for row: Array in GPUS:
		if _matches(text, row[0]):
			return row[1]
	return -1


static func _matches(text: String, pattern: String) -> bool:
	var brace := pattern.find("{")
	if brace == -1:
		return text.contains(pattern)
	var at := text.find(pattern.left(brace))
	if at == -1:
		return false
	var digits := ""
	for c in text.substr(at + brace):
		if not c.is_valid_int():
			break
		digits += c
	var bounds := pattern.substr(brace + 1).trim_suffix("}").split("-")
	return digits != "" and int(digits) >= int(bounds[0]) and int(digits) <= int(bounds[1])


## Text for the settings screen: "Adreno (TM) 740, 8 cores, 11 GB".
static func describe() -> String:
	var gigabytes := roundi(float(OS.get_memory_info().get("physical", 0)) / 1073741824.0)
	return "%s, %d x CPU, %d GB" % [RenderingServer.get_video_adapter_name(), OS.get_processor_count(), gigabytes]
