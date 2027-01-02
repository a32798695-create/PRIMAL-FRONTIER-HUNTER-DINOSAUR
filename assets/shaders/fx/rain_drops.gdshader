// Streaks of falling drops around the camera. One quad per drop, the field repeats in a box.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/shaders/fx/air.gdshaderinc"

uniform sampler2D drop : source_color, filter_linear_mipmap;
// speed of the drops with the wind, metres per second, and the way they have fallen so far
uniform vec3 fall = vec3(0.0, -9.0, 0.0);
uniform vec3 travel;
// share of the drops in the air, radius without drops around the camera (roof, cave)
uniform float amount = 1.0;
uniform float dry_radius = 0.0;
// drops that still come from wet crowns
uniform float dripping = 0.0;

const vec3 BOX = vec3(19.0, 12.0, 19.0);

varying vec4 tint;

void vertex() {
	vec4 r = hash41(float(INSTANCE_ID) + 1.7);
	float pace = 0.86 + 0.28 * r.w;
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 ahead = -INV_VIEW_MATRIX[2].xyz;
	vec3 p = wrap_box(r.xyz * BOX + travel * pace, eye + ahead * 5.5, BOX);
	float crowns = canopy_at(p.xz).r;
	float open = amount * (1.0 - 0.72 * crowns);
	// drops from wet leaves are few, thick and slow to stretch
	float heavy = step(open, r.w);
	float falls = step(r.w, open + dripping * crowns * 0.10);
	vec3 to_eye = eye - p;
	float far = length(to_eye);
	vec3 along = normalize(fall);
	vec3 side = normalize(cross(along, to_eye));
	// never thinner than a pixel and a bit: thinner drops fade instead
	float pixel = 2.0 * far / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
	float want = mix(0.0045, 0.0075, heavy);
	float width = max(want, pixel * 1.5);
	float tall = mix(0.42 + 0.48 * r.y, 0.16, heavy);
	vec3 q = p + side * VERTEX.x * width + along * VERTEX.y * tall;
	float alpha = falls * smoothstep(0.7, 2.0, far) * (1.0 - smoothstep(8.0, 11.5, far)) * smoothstep(dry_radius, dry_radius + 1.0, far + step(dry_radius, 0.01));
	alpha *= clamp(want / width * 1.6, 0.42, 1.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(alpha > 0.01 ? q : eye - ahead * 5.0, 1.0);
	// drops collect the light of the whole sky, most of it against the sun
	float against = pow(max(dot(-to_eye / max(far, 0.01), sun_dir), 0.0), 6.0);
	tint = vec4(sky_glow() * 1.25 + sun_color * against * 0.5, alpha * 0.85);
}

void fragment() {
	ALBEDO = tint.rgb;
	ALPHA = tint.a * textureLod(drop, UV, 0.0).a;
}
