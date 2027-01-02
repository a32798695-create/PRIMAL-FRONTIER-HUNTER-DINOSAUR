// A drop that hits the ground: four pictures, always turned to the camera. INSTANCE_CUSTOM: start time, size, shade, 1 = ring on water
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/shaders/fx/air.gdshaderinc"

uniform sampler2D splash : source_color, filter_linear_mipmap;
uniform float now;

varying flat float cell;
varying float alpha;

void vertex() {
	float t = (now - INSTANCE_CUSTOM.x) / 0.26;
	float alive = step(0.0, t) * step(t, 1.0);
	cell = floor(clamp(t, 0.0, 0.999) * 4.0);
	float size = INSTANCE_CUSTOM.y * (0.8 + 0.5 * t) * alive;
	vec3 base = MODEL_MATRIX[3].xyz;
	vec3 side = INV_VIEW_MATRIX[0].xyz;
	vec3 up = normalize(vec3(0.0, 1.0, 0.0) + INV_VIEW_MATRIX[1].xyz * 0.35);
	vec3 p = base + side * VERTEX.x * size * 2.0 + up * (VERTEX.y + 0.5) * size;
	float far = distance(p, CAMERA_POSITION_WORLD);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
	POSITION.z += 0.0006 * POSITION.w;
	alpha = (1.0 - smoothstep(7.0, 13.0, far)) * INSTANCE_CUSTOM.z;
}

void fragment() {
	ALBEDO = sky_glow() * 1.35;
	ALPHA = texture(splash, vec2((UV.x + cell) * 0.25, UV.y)).a * alpha;
}
