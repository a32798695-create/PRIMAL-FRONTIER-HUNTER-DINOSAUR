// Glowing beetles over ferns and water at night. INSTANCE_CUSTOM: phase, pace, size, shade of green
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/shaders/environment/world.gdshaderinc"

uniform sampler2D dot_map : source_color, filter_linear;
uniform float amount = 1.0;

varying vec3 glow;

void vertex() {
	float t = TIME * INSTANCE_CUSTOM.y + INSTANCE_CUSTOM.x * 60.0;
	vec3 p = MODEL_MATRIX[3].xyz;
	p += vec3(sin(t * 0.71) + 0.4 * sin(t * 1.9), 0.55 * sin(t * 0.93 + 1.0) + 0.2 * sin(t * 2.3), cos(t * 0.64) + 0.4 * cos(t * 1.7)) * 0.9;
	float far = distance(p, CAMERA_POSITION_WORLD);
	// lights up for a moment while it rises, like the real ones
	float pulse = smoothstep(0.15, 0.95, sin(t * 1.25 + INSTANCE_CUSTOM.x * 9.0));
	float pixel = 2.0 * far / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
	float size = max(0.05 * INSTANCE_CUSTOM.z, pixel * 3.0) * (0.4 + 0.6 * pulse);
	vec3 q = p + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * size * 2.0;
	float power = pulse * amount * (1.0 - smoothstep(20.0, 30.0, far)) * smoothstep(0.4, 1.0, far);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(power > 0.004 ? q : CAMERA_POSITION_WORLD + INV_VIEW_MATRIX[2].xyz * 5.0, 1.0);
	glow = mix(vec3(0.75, 0.95, 0.20), vec3(0.45, 1.0, 0.35), INSTANCE_CUSTOM.w) * power;
}

void fragment() {
	float a = textureLod(dot_map, UV, 0.0).a;
	ALBEDO = glow * (a * a * 0.5 + pow(a, 9.0) * 1.6);
}
