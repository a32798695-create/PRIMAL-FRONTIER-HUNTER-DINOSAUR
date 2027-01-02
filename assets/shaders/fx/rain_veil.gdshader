// Rain in the distance: two open cylinders around the camera with a falling pattern of streaks.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_front, shadows_disabled, fog_disabled;

#include "res://assets/shaders/fx/air.gdshaderinc"

uniform sampler2D streaks : source_color, repeat_enable, filter_linear_mipmap;
uniform vec2 tiles = vec2(9.0, 1.6);
uniform float speed = 1.0;
uniform float amount = 1.0;
uniform vec3 fall = vec3(0.0, -9.0, 0.0);
uniform float fallen;

varying float shade;

void vertex() {
	vec3 p = VERTEX;
	// the wind leans the curtain
	p.xz -= fall.xz / max(-fall.y, 1.0) * p.y * 0.9;
	vec3 w = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
	vec2 out_there = w.xz + normalize(w.xz - CAMERA_POSITION_WORLD.xz) * 6.0;
	shade = (1.0 - 0.75 * canopy_at(out_there).r);
}

void fragment() {
	vec2 at = vec2(UV.x * tiles.x, UV.y * tiles.y - fallen * speed);
	float a = texture(streaks, at).a + 0.6 * texture(streaks, at * vec2(1.9, 1.3) + vec2(0.31, 0.0)).a;
	float edge = smoothstep(0.0, 0.22, UV.y) * (1.0 - smoothstep(0.72, 1.0, UV.y));
	ALBEDO = sky_glow() * 1.15;
	ALPHA = clamp(a * edge * shade * amount, 0.0, 1.0);
}
