// Leaves that sail down below the crowns; in a storm they fly.
shader_type spatial;
render_mode skip_vertex_transform, cull_disabled, diffuse_lambert_wrap, specular_disabled;

#include "res://assets/shaders/fx/air.gdshaderinc"

uniform sampler2D leaves : source_color, filter_linear_mipmap;
uniform vec3 travel;
uniform float amount = 0.3;
uniform float menu_canopy = -1.0;

const vec3 BOX = vec3(22.0, 9.0, 22.0);

varying flat vec2 cell;
varying flat vec3 shade;

mat3 turn_around(vec3 k, float a) {
	float c = cos(a), s = sin(a), d = 1.0 - c;
	return mat3(vec3(c + k.x * k.x * d, k.y * k.x * d + k.z * s, k.z * k.x * d - k.y * s),
			vec3(k.x * k.y * d - k.z * s, c + k.y * k.y * d, k.z * k.y * d + k.x * s),
			vec3(k.x * k.z * d + k.y * s, k.y * k.z * d - k.x * s, c + k.z * k.z * d));
}

void vertex() {
	vec4 r = hash41(float(INSTANCE_ID) + 7.9);
	vec4 s = hash41(float(INSTANCE_ID) * 1.37 + 90.1);
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 ahead = -INV_VIEW_MATRIX[2].xyz;
	float t = TIME + r.w * 50.0;
	float swing = t * (1.1 + s.x * 0.9);
	// falls in arcs: fast through the middle, slow at the turning points
	vec3 p = r.xyz * BOX + travel * (0.75 + 0.5 * s.y);
	p += vec3(sin(swing) * 0.55, -abs(cos(swing)) * 0.16, sin(swing * 0.83 + s.z * 6.0) * 0.45);
	p = wrap_box(p, eye + ahead * 7.0, BOX);
	float crowns = menu_canopy >= 0.0 ? menu_canopy : canopy_at(p.xz).r;
	float there = step(s.w, amount * smoothstep(0.15, 0.6, crowns));
	float far = distance(p, eye);
	there *= step(far, 12.5) * step(0.8, far);
	float size = mix(0.030, 0.058, s.z) * there;
	vec3 axis = normalize(vec3(s.x - 0.5, 0.55, s.y - 0.5));
	mat3 pose = turn_around(axis, t * (1.4 + 2.6 * s.z) + s.w * 6.28) * turn_around(normalize(vec3(r.y - 0.5, 0.1, r.x - 0.5)), sin(swing) * 1.0 + 0.5);
	vec3 v = VERTEX;
	v.z += v.x * v.x * 0.5; // curled
	vec3 q = p + pose * (v * size * 2.0);
	VERTEX = (VIEW_MATRIX * vec4(there > 0.0 ? q : eye - ahead * 5.0, 1.0)).xyz;
	NORMAL = normalize(mat3(VIEW_MATRIX) * (pose * NORMAL));
	cell = vec2(floor(s.w * 97.0 - 2.0 * floor(s.w * 48.5)), floor(r.w * 53.0 - 2.0 * floor(r.w * 26.5)));
	shade = mix(vec3(0.75), vec3(1.15, 1.08, 0.95), r.x);
}

void fragment() {
	vec4 c = texture(leaves, (UV * 0.96 + 0.02 + cell) * 0.5);
	ALBEDO = c.rgb * shade;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	ROUGHNESS = mix(0.85, 0.4, wetness);
	BACKLIGHT = c.rgb * 0.5;
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
}
