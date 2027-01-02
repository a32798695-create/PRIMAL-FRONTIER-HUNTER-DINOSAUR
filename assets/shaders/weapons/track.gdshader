// All footprints of the world in one draw call. Each instance is a small quad on the ground; the atlas holds relief, depth and outline.
// INSTANCE_CUSTOM: x = atlas cell (+16 mirrored), y = time of birth, z = lifetime, w = strength.  COLOR: soil tint, a = trail number / 255.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, skip_vertex_transform, specular_schlick_ggx;

uniform sampler2D prints : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
// wear clock in seconds, runs faster in the rain
uniform float now = 0.0;
// number of the inspected trail / 255 and how strongly it is highlighted
uniform float marked_trail = -1.0;
uniform float marked : hint_range(0.0, 1.0) = 0.0;
// scent vision of the dinosaur shows every trail
uniform float scent : hint_range(0.0, 1.0) = 0.0;
uniform vec3 mark_color : source_color = vec3(0.88, 0.60, 0.24);
uniform vec3 scent_color : source_color = vec3(0.36, 0.72, 0.64);

global uniform float wetness;

varying flat vec4 v_state;
varying flat vec3 v_soil;
varying flat vec3 v_glow;

void vertex() {
	float cell = floor(INSTANCE_CUSTOM.x + 0.5);
	float mirrored = step(16.0, cell);
	cell -= mirrored * 16.0;
	float age = clamp((now - INSTANCE_CUSTOM.y) / max(INSTANCE_CUSTOM.z, 1.0), 0.0, 1.0);
	UV = (vec2(mod(cell, 4.0), floor(cell * 0.25)) + vec2(mix(UV.x, 1.0 - UV.x, mirrored), UV.y)) * 0.25;

	vec3 eye = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float size = length(MODEL_MATRIX[0].xyz);
	float d = length(eye);
	float mine = step(abs(COLOR.a - marked_trail), 0.002) * marked;
	float glow = max(mine, scent);
	float reach = mix(26.0 + size * 16.0, 130.0, glow);
	float fade = 1.0 - smoothstep(reach * 0.65, reach, d);
	float keep = INSTANCE_CUSTOM.w * (1.0 - age * age);

	// a wave of light runs along the trail in walking direction
	float wave = 0.55 + 0.45 * sin(TIME * 3.2 - (INSTANCE_CUSTOM.y) * 1.1);
	v_glow = (mark_color * mine * (0.35 + 1.15 * wave) + scent_color * scent * (1.0 - age * 0.7)) * fade;
	v_state = vec4(mirrored * -2.0 + 1.0, max(keep, glow * 0.55) * fade, keep, age);
	v_soil = COLOR.rgb;

	if (age >= 1.0 || fade <= 0.001 || INSTANCE_CUSTOM.z <= 0.0) {
		eye = vec3(0.0, 0.0, 10.0);
	} else {
		// pulled a little towards the eye: the drawn terrain and the height function differ by centimetres
		eye -= normalize(eye) * min(0.045 + size * 0.05, d * 0.3);
	}
	VERTEX = eye;
	NORMAL = normalize(MODELVIEW_NORMAL_MATRIX * NORMAL);
	TANGENT = normalize(MODELVIEW_NORMAL_MATRIX * TANGENT);
	BINORMAL = normalize(MODELVIEW_NORMAL_MATRIX * BINORMAL);
}

void fragment() {
	vec4 t = texture(prints, UV);
	vec2 n = (t.rg * 2.0 - 1.0) * vec2(v_state.x, 1.0);
	float depth = t.b;
	NORMAL_MAP = vec3(n * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = 1.5 * v_state.z;
	ALBEDO = v_soil * mix(1.12, 0.42, depth) * mix(1.0, 0.72, wetness);
	// rain stands in deep prints
	ROUGHNESS = mix(0.95, 0.18, wetness * smoothstep(0.35, 0.8, depth));
	SPECULAR = 0.35;
	AO = 1.0 - depth * 0.45;
	EMISSION = v_glow * (0.25 + depth) * 0.9;
	ALPHA = t.a * v_state.y * mix(0.50, 0.94, smoothstep(0.05, 0.5, depth));
}
