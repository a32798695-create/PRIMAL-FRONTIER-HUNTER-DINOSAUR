// Scent vision: a living thing glows through foliage and hills. Drawn as an overlay without depth test.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, depth_test_disabled, cull_back, shadows_disabled, fog_disabled;

uniform vec3 tint : source_color = vec3(1.0, 0.45, 0.15);
uniform float strength = 1.0;
uniform float reach = 90.0;

varying float v_distance;
varying vec3 v_world;

void vertex() {
	v_distance = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float facing = clamp(dot(normalize(VIEW), normalize(NORMAL)), 0.0, 1.0);
	float rim = pow(1.0 - facing, 1.7);
	// Warmth pulses slowly through the body and runs along it like breath.
	float pulse = 0.78 + 0.22 * sin(TIME * 2.6 + v_world.y * 1.7 + v_world.x * 0.35);
	float far = 1.0 - smoothstep(reach * 0.55, reach, v_distance);
	float near = smoothstep(1.5, 9.0, v_distance);
	float a = (0.10 + 0.85 * rim) * pulse * far * mix(0.35, 1.0, near) * strength;
	ALBEDO = tint * a;
}
