## Screen effects the Mobile renderer does not have: ambient occlusion, contact shadows, light shafts under the crowns, camera motion blur
## and a vignette. Runs on the render thread with small raster passes: half resolution for occlusion, a quarter for shafts, and one
## blended pass over the picture. Add it to a Compositor; WorldFx does that and keeps the values up to date.
class_name PostStack
extends CompositorEffect

const DIR := "res://assets/shaders/fx/post_%s.glsl"
const BUFFER_SIZE := 272
const CONTEXT := &"primal_post"
## Metres covered by one tile of the beam pattern.
const BEAM_TILE := 21.0

## 0 off, 1 fast, 2 full with contact shadows
var occlusion_level: int = 1
var occlusion_strength: float = 1.0
## 0 off .. 3
var shaft_level: int = 2
var shaft_strength: float = 1.0
var motion_blur: bool = false
## Part of a second the virtual shutter stays open.
var shutter: float = 1.0 / 70.0
var vignette: float = 0.16
## Towards the sun or moon, world space; zero length switches light effects off.
var sun_way: Vector3 = Vector3.UP
## Linear colour of the direct light.
var sun_light: Color = Color.WHITE
var ground_height: float = 0.0
var seconds: float = 0.0
var frame_time: float = 1.0 / 60.0
var world_size: float = 2048.0
var beam_map: Texture2D
var canopy_map: Texture2D
## For tests: 1 shows the occlusion, 2 the contact shadows, 3 the light shafts, 4 the distance.
var debug_view: int = 0

var _rd: RenderingDevice
var _ready_state: int = 0
var _shaders: Dictionary[StringName, RID] = {}
var _pipelines: Dictionary[String, RID] = {}
var _params: RID
var _nearest: RID
var _linear: RID
var _linear_repeat: RID
var _last_view := Transform3D.IDENTITY
var _has_last: bool = false
var _white: RID


func _init() -> void:
	effect_callback_type = CompositorEffect.EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	access_resolved_color = true


## False when nothing would be drawn; the renderer then keeps its fastest path.
func is_needed() -> bool:
	return occlusion_level > 0 or shaft_level > 0 or motion_blur or vignette > 0.0


## World axes across the sun direction, scaled so that one unit is one tile of the beam pattern.
func beam_axes() -> Array[Vector3]:
	var u := sun_way.cross(Vector3.UP if absf(sun_way.y) < 0.98 else Vector3.RIGHT)
	u = u.normalized() if u.length_squared() > 0.0001 else Vector3.RIGHT
	var v := u.cross(sun_way).normalized() if sun_way != Vector3.ZERO else Vector3.UP
	return [u / BEAM_TILE, v / BEAM_TILE]


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _rd != null:
		for rid: RID in _shaders.values() + [_params, _nearest, _linear, _linear_repeat, _white]:
			if rid.is_valid():
				_rd.free_rid(rid)


func _prepare() -> bool:
	if _ready_state != 0:
		return _ready_state > 0
	_ready_state = -1
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		return false
	for id: StringName in [&"occlusion", &"blur", &"shafts", &"compose", &"motion", &"copy"]:
		var file := load(DIR % id) as RDShaderFile
		if file == null:
			return false
		var code := file.get_spirv()
		var problem := code.compile_error_vertex + code.compile_error_fragment
		if problem != "":
			push_error("PostStack %s: %s" % [id, problem])
			return false
		_shaders[id] = _rd.shader_create_from_spirv(code, "post_" + id)
	_params = _rd.uniform_buffer_create(BUFFER_SIZE)
	_nearest = _sampler(RenderingDevice.SAMPLER_FILTER_NEAREST, RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE)
	_linear = _sampler(RenderingDevice.SAMPLER_FILTER_LINEAR, RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE)
	_linear_repeat = _sampler(RenderingDevice.SAMPLER_FILTER_LINEAR, RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT)
	var f := RDTextureFormat.new()
	f.width = 1
	f.height = 1
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT
	f.format = RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM
	_white = _rd.texture_create(f, RDTextureView.new(), [PackedByteArray([255, 255, 255, 255])])
	_ready_state = 1
	return true


func _render_callback(_type: int, data: RenderData) -> void:
	if not is_needed() or not _prepare():
		return
	var buffers := data.get_render_scene_buffers() as RenderSceneBuffersRD
	var scene := data.get_render_scene_data()
	if buffers == null or scene == null or buffers.get_view_count() != 1:
		return
	var size := buffers.get_internal_size()
	if size.x < 16 or size.y < 16:
		return
	var projection := scene.get_cam_projection()
	if projection.is_orthogonal():
		return
	var picture := buffers.get_color_layer(0)
	var depth := buffers.get_depth_layer(0)
	if buffers.get_msaa_3d() != RenderingServer.VIEWPORT_MSAA_DISABLED:
		# The Mobile renderer resolves depth only for materials that read it. WorldFx keeps one such speck in view.
		if not buffers.has_texture(&"render_buffers", &"back_depth"):
			return
		depth = buffers.get_texture(&"render_buffers", &"back_depth")
	var with_shafts := shaft_level > 0 and shaft_strength > 0.004 and beam_map != null and canopy_map != null and sun_way != Vector3.ZERO
	var view := scene.get_cam_transform()
	_write_params(projection, view, size, _rd.texture_get_format(picture).format == RenderingDevice.DATA_FORMAT_A2B10G10R10_UNORM_PACK32, with_shafts)

	var open := _white
	if occlusion_level > 0:
		var half := Vector2i((size.x + 1) / 2, (size.y + 1) / 2)
		open = _texture(buffers, &"occlusion", half)
		var side := _texture(buffers, &"occlusion_side", half)
		_pass(&"occlusion", open, [[_nearest, depth]])
		_blur(open, side, half, 0.012)
	var shafts := _white
	if with_shafts:
		var quarter := Vector2i((size.x + 3) / 4, (size.y + 3) / 4) if shaft_level < 3 else Vector2i((size.x + 2) / 3, (size.y + 2) / 3)
		shafts = _texture(buffers, &"shafts", quarter)
		var side := _texture(buffers, &"shafts_side", quarter)
		_pass(&"shafts", shafts, [[_nearest, depth], [_linear_repeat, RenderingServer.texture_get_rd_texture(beam_map.get_rid())],
			[_linear, RenderingServer.texture_get_rd_texture(canopy_map.get_rid())]])
		_blur(shafts, side, quarter, 0.05)
	if occlusion_level > 0 or with_shafts or vignette > 0.0:
		_pass(&"compose", picture, [[_nearest, depth], [_nearest, open], [_nearest, shafts]], 1)
	if motion_blur and _has_last:
		var half := Vector2i((size.x + 1) / 2, (size.y + 1) / 2)
		var soft := _texture(buffers, &"motion", half, RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT)
		_pass(&"motion", soft, [[_nearest, depth], [_linear, picture]])
		_pass(&"copy", picture, [[_linear, soft]], 2)
	_last_view = view
	_has_last = true


func _blur(target: RID, side: RID, size: Vector2i, tolerance: float) -> void:
	_pass(&"blur", side, [[_nearest, target]], 0, PackedFloat32Array([1.0 / size.x, 0.0, tolerance, 0.0]))
	_pass(&"blur", target, [[_nearest, side]], 0, PackedFloat32Array([0.0, 1.0 / size.y, tolerance, 0.0]))


## blend: 0 replace, 1 picture * a + rgb, 2 usual mix by a
func _pass(id: StringName, target: RID, inputs: Array, blend: int = 0, push := PackedFloat32Array()) -> void:
	var shader := _shaders[id]
	var frame := FramebufferCacheRD.get_cache_multipass([target], [], 1)
	var format := _rd.framebuffer_get_format(frame)
	var key := "%s/%d/%d" % [id, format, blend]
	if not _pipelines.has(key):
		_pipelines[key] = _pipeline(shader, format, blend)
	var uniforms: Array[RDUniform] = []
	if id != &"copy":
		var u := RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER
		u.binding = 0
		u.add_id(_params)
		uniforms.append(u)
	for i in inputs.size():
		var u := RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
		u.binding = i + 1
		u.add_id(inputs[i][0])
		u.add_id(inputs[i][1])
		uniforms.append(u)
	var inputs_set := UniformSetCacheRD.get_cache(shader, 0, uniforms)
	var flags := RenderingDevice.DRAW_IGNORE_COLOR_ALL if blend == 0 else RenderingDevice.DRAW_DEFAULT_ALL
	var list := _rd.draw_list_begin(frame, flags)
	_rd.draw_list_bind_render_pipeline(list, _pipelines[key])
	_rd.draw_list_bind_uniform_set(list, inputs_set, 0)
	if not push.is_empty():
		var bytes := push.to_byte_array()
		_rd.draw_list_set_push_constant(list, bytes, bytes.size())
	_rd.draw_list_draw(list, false, 1, 3)
	_rd.draw_list_end()


func _pipeline(shader: RID, format: int, blend: int) -> RID:
	var mix := RDPipelineColorBlendStateAttachment.new()
	if blend > 0:
		mix.enable_blend = true
		mix.color_blend_op = RenderingDevice.BLEND_OP_ADD
		mix.alpha_blend_op = RenderingDevice.BLEND_OP_ADD
		mix.src_alpha_blend_factor = RenderingDevice.BLEND_FACTOR_ZERO
		mix.dst_alpha_blend_factor = RenderingDevice.BLEND_FACTOR_ONE
		if blend == 1:
			mix.src_color_blend_factor = RenderingDevice.BLEND_FACTOR_ONE
			mix.dst_color_blend_factor = RenderingDevice.BLEND_FACTOR_SRC_ALPHA
		else:
			mix.src_color_blend_factor = RenderingDevice.BLEND_FACTOR_SRC_ALPHA
			mix.dst_color_blend_factor = RenderingDevice.BLEND_FACTOR_ONE_MINUS_SRC_ALPHA
	var colors := RDPipelineColorBlendState.new()
	colors.attachments = [mix]
	return _rd.render_pipeline_create(shader, format, -1, RenderingDevice.RENDER_PRIMITIVE_TRIANGLES, RDPipelineRasterizationState.new(),
		RDPipelineMultisampleState.new(), RDPipelineDepthStencilState.new(), colors)


func _texture(buffers: RenderSceneBuffersRD, id: StringName, size: Vector2i, format := RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM) -> RID:
	if buffers.has_texture(CONTEXT, id):
		var old := buffers.get_texture_format(CONTEXT, id)
		if old.width == size.x and old.height == size.y:
			return buffers.get_texture(CONTEXT, id)
		buffers.clear_context(CONTEXT)
	return buffers.create_texture(CONTEXT, id, format, RenderingDevice.TEXTURE_USAGE_COLOR_ATTACHMENT_BIT | RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT,
		RenderingDevice.TEXTURE_SAMPLES_1, size, 1, 1, true, false)


func _sampler(filter: RenderingDevice.SamplerFilter, repeat: RenderingDevice.SamplerRepeatMode) -> RID:
	var s := RDSamplerState.new()
	s.min_filter = filter
	s.mag_filter = filter
	s.repeat_u = repeat
	s.repeat_v = repeat
	return _rd.sampler_create(s)


func _write_params(projection: Projection, view: Transform3D, size: Vector2i, scaled_color: bool, with_shafts: bool) -> void:
	var tan_x := 1.0 / projection.x.x
	var tan_y := 1.0 / absf(projection.y.y)
	var sun_view := view.basis.inverse() * sun_way
	var d := PackedFloat32Array()
	# the renderer hands over its own matrix: depth 1 at the near plane, 0 at the far plane
	d.append_array([tan_x, tan_y, projection.w.z, projection.z.z])
	d.append_array([size.x, size.y, 1.0 / size.x, 1.0 / size.y])
	d.append_array([sun_view.x, sun_view.y, sun_view.z, 1.0 if sun_way.y > 0.02 else 0.0])
	d.append_array([sun_light.r, sun_light.g, sun_light.b, 2.0 if scaled_color else 1.0])
	_append(d, view.basis.x, 0.0)
	_append(d, view.basis.y, 0.0)
	_append(d, view.basis.z, 0.0)
	_append(d, view.origin, 1.0)
	# view space now -> world -> view space before -> clip space before, with the same lens
	var back := _last_view.affine_inverse() * view
	var lens := Projection(Vector4(1.0 / tan_x, 0, 0, 0), Vector4(0, 1.0 / tan_y, 0, 0), Vector4(0, 0, 0, -1), Vector4(0, 0, 0, 0)) * Projection(back)
	for column: Vector4 in [lens.x, lens.y, lens.z, lens.w]:
		d.append_array([column.x, column.y, column.z, column.w])
	d.append_array([1.15, 1.25 * occlusion_strength if occlusion_level > 0 else 0.0, 8.0 if occlusion_level < 2 else 14.0, 0.62 if occlusion_level > 1 else 0.0])
	d.append_array([shaft_strength if with_shafts else 0.0, [0.0, 10.0, 15.0, 22.0][shaft_level], 85.0, ground_height])
	d.append_array([vignette, fmod(seconds, 3600.0), shutter / maxf(frame_time, 0.004), world_size])
	var axes := beam_axes()
	_append(d, axes[0], float(debug_view))
	_append(d, axes[1], 0.0)
	var bytes := d.to_byte_array()
	_rd.buffer_update(_params, 0, bytes.size(), bytes)


func _append(d: PackedFloat32Array, v: Vector3, w: float) -> void:
	d.append(v.x)
	d.append(v.y)
	d.append(v.z)
	d.append(w)
