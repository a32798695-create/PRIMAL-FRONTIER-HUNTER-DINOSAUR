// Falling water: streaks that run faster the longer they fall, torn at the sides, white in the middle.
// UV = (metres across, seconds since the lip), UV2 = (-1..1 across, 0..1 down), COLOR.r layer.
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, diffuse_lambert, specular_disabled, world_vertex_coords;

#include "world.gdshaderinc"

uniform sampler2D streaks : filter_linear_mipmap, repeat_enable;    // r fine, g broad, b bubbles

varying float layer;

void vertex() {
	layer = COLOR.r;
	// the curtain breathes a little
	VERTEX.xz += vec2(0.0, 1.0) * sin(TIME * 1.7 + UV.x * 1.3 + UV.y * 4.0) * 0.10 * UV2.y;
	NORMAL = normalize(vec3(UV2.x * 0.4, 0.55, 1.0));
}

void fragment() {
	float t = UV.y - TIME * (1.0 + 0.12 * layer);
	float broad = texture(streaks, vec2(UV.x * 0.045 + layer * 0.31, t * 0.20)).g;
	float fine = texture(streaks, vec2(UV.x * 0.11 + layer * 0.57, t * 0.42)).r;
	float drops = texture(streaks, vec2(UV.x * 0.21 - layer * 0.23, t * 0.9)).b;
	float body = broad * 0.75 + fine * 0.45 + 0.15 * drops;
	float side = 1.0 - smoothstep(0.70, 1.0, abs(UV2.x) + 0.22 * (broad - 0.5));
	float start = smoothstep(0.0, 0.04, UV2.y);
	float torn = mix(0.28, 0.62, UV2.y) + 0.10 * layer;
	float a = smoothstep(torn, torn + 0.42, body) * side * start;
	a *= 1.0 - 0.35 * smoothstep(0.85, 1.0, UV2.y);
	float far = smoothstep(30.0, 160.0, length(VERTEX));
	a = mix(a, side * start * (0.45 + 0.35 * broad), far * 0.6);
	ALBEDO = mix(vec3(0.50, 0.60, 0.62), vec3(0.86, 0.90, 0.92), body);
	ALPHA = clamp(a * 0.86, 0.0, 1.0);
	ROUGHNESS = 0.7;
	BACKLIGHT = vec3(0.35, 0.38, 0.40);
}
