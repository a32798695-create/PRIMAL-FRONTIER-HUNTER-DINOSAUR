## Keeps the frame rate steady by lowering the 3D resolution in small steps while the graphics chip is too slow and
## raising it again when there is headroom. Interface and text always stay at full resolution.
class_name AdaptiveResolution
extends Node

const LOWEST := 0.5
const STEP := 0.05
const WINDOW := 0.75

var _time: float = 0.0
var _gpu: float = 0.0
var _frames: int = 0
## After going down wait longer before trying to go up again, otherwise the picture pumps.
var _patience: float = 0.0
var _viewport: RID


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_viewport = get_tree().root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(_viewport, true)


func _exit_tree() -> void:
	RenderingServer.viewport_set_measure_render_time(_viewport, false)


func reset() -> void:
	_time = 0.0
	_gpu = 0.0
	_frames = 0
	_patience = 2.0


func _process(delta: float) -> void:
	# Loading hitches say nothing about the speed of the graphics chip.
	if Router.busy or delta > 0.25:
		reset()
		return
	_time += delta
	_patience = maxf(_patience - delta, 0.0)
	_gpu += RenderingServer.viewport_get_measured_render_time_gpu(_viewport)
	_frames += 1
	if _time < WINDOW:
		return
	var root := get_tree().root
	var limit := float(Engine.max_fps if Engine.max_fps > 0 else 60)
	var budget := 1000.0 / limit
	# Some drivers do not report GPU time; then the real frame time has to do.
	var used := _gpu / _frames
	if used <= 0.01:
		used = _time / _frames * 1000.0 * 0.9
	var highest := clampf(float(Settings.get_value(&"graphics/render_scale")), 0.4, 1.0)
	var lowest := minf(LOWEST, highest)
	var scale := root.scaling_3d_scale
	if used > budget * 0.94:
		scale = maxf(scale - STEP * (2.0 if used > budget * 1.3 else 1.0), lowest)
		_patience = 6.0
	elif used < budget * 0.72 and _patience <= 0.0:
		scale = minf(scale + STEP, highest)
	if not is_equal_approx(scale, root.scaling_3d_scale):
		root.scaling_3d_scale = scale
	_time = 0.0
	_gpu = 0.0
	_frames = 0
