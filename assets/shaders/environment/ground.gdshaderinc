// The twelve ground and rock materials, sampled from above or on the walls. Needs DETAIL 0..3. Used by the land, cave lids and loose rock.
#include "world.gdshaderinc"

uniform sampler2DArray ground_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray ground_shape : filter_linear_mipmap_anisotropic, repeat_enable;

const float GROUND_TILE = 2.6;
const float ROCK_TILE = 6.4;
const float FAR_TILE = 0.23;          // second, larger and turned copy of the same ground hides the repetition
const mat2 TURN = mat2(vec2(0.8253, 0.5646), vec2(-0.5646, 0.8253));

const vec3 GAIN[12] = vec3[](vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0));
// how much water darkens a layer
const float SOAK[12] = float[](0.5, 0.35, 0.45, 0.5, 0.62, 0.5, 0.4, 0.45, 0.55, 0.42, 0.45, 0.5);

varying vec3 world;
varying float eye_distance;

void sample_ground(float id, vec2 uv, vec2 uv_far, float far, out vec4 a, out vec3 b) {
	a = texture(ground_albedo, vec3(uv, id));
#if DETAIL >= 1
	b = texture(ground_shape, vec3(uv, id)).rgb;
	a = mix(a, texture(ground_albedo, vec3(uv_far, id)), far);
#else
	b = vec3(0.5, 0.5, 0.9);
	a = mix(a, texture(ground_albedo, vec3(uv_far, id)), far);
#endif
#if DETAIL >= 2
	vec3 f = texture(ground_shape, vec3(uv_far, id)).rgb;
	f.xy = (TURN * (f.xy * 2.0 - 1.0)) * 0.5 + 0.5;
	b = mix(b, f, far * 0.8);
#endif
	// far away only the mean colour of the layer is left; the large tint map gives the variety there
	a.rgb = mix(a.rgb, textureLod(ground_albedo, vec3(0.5, 0.5, id), 9.0).rgb, smoothstep(70.0, 320.0, eye_distance) * 0.8);
	a.rgb *= GAIN[int(id)];
}

// Rock is projected onto the two walls and the top instead of from above only.
void sample_rock(float id, vec3 n, float far, out vec4 a, out vec3 bend, out float rough) {
	vec3 side = pow(abs(n), vec3(5.0));
	side /= side.x + side.y + side.z;
	// beds are never quite level, and no two walls show the same picture
	float bend_y = world.y + 1.6 * sin(world.x * 0.031) + 1.3 * sin(world.z * 0.043 + 1.0);
	vec2 ux = vec2(world.z, -bend_y) / ROCK_TILE;
	vec2 uz = vec2(world.x + 2.9, -bend_y) / ROCK_TILE;
	vec2 uy = world.xz / ROCK_TILE;
#if DETAIL == 0
	// one wall and the top are enough for a small screen
	bool along_x = side.x > side.z;
	vec2 wall = along_x ? ux : uz;
	float top = side.y;
	wall *= mix(1.0, 0.27, step(0.5, far));
	a = mix(texture(ground_albedo, vec3(wall, id)), texture(ground_albedo, vec3(uy, id)), top);
	bend = vec3(0.0);
	rough = 0.9;
#else
	vec4 ax = texture(ground_albedo, vec3(ux, id));
	vec4 az = texture(ground_albedo, vec3(uz, id));
	vec4 ay = texture(ground_albedo, vec3(uy, id));
	// the higher stone wins where projections meet: no ghosting
	vec3 w = side * (0.25 + vec3(ax.a, ay.a, az.a));
	w = max(w - max(w.x, max(w.y, w.z)) * 0.55, 0.0);
	w /= w.x + w.y + w.z;
	a = ax * w.x + ay * w.y + az * w.z;
	vec3 sx = texture(ground_shape, vec3(ux, id)).rgb;
	vec3 sz = texture(ground_shape, vec3(uz, id)).rgb;
	vec3 sy = texture(ground_shape, vec3(uy, id)).rgb;
	vec2 bx = sx.xy * 2.0 - 1.0;
	vec2 bz = sz.xy * 2.0 - 1.0;
	vec2 by = sy.xy * 2.0 - 1.0;
	bend = vec3(0.0, -bx.y, bx.x) * w.x + vec3(by.x, 0.0, by.y) * w.y + vec3(bz.x, -bz.y, 0.0) * w.z;
	rough = sx.b * w.x + sy.b * w.y + sz.b * w.z;
#if DETAIL >= 2
	// larger fractures take over with distance, so that far walls do not look like wallpaper
	float far_rock = smoothstep(14.0, 110.0, eye_distance);
	vec2 ub = (side.x > side.z ? ux : uz) * 0.17;
	vec4 big = texture(ground_albedo, vec3(ub, id));
	vec3 bigs = texture(ground_shape, vec3(ub, id)).rgb;
	vec2 bb = (bigs.xy * 2.0 - 1.0) * (1.0 - side.y);
	bend *= mix(1.0, 0.25, far_rock);
	bend += (side.x > side.z ? vec3(0.0, -bb.y, bb.x) : vec3(bb.x, -bb.y, 0.0)) * mix(0.55, 1.1, far_rock);
	vec3 grain = a.rgb / max(textureLod(ground_albedo, vec3(0.5, 0.5, id), 9.0).rgb, vec3(0.02));
	a.rgb = mix(a.rgb, big.rgb * mix(grain, vec3(1.0), 0.35 + 0.6 * far_rock), (0.35 + 0.55 * far_rock) * (1.0 - side.y));
	a.a = mix(a.a, big.a, 0.5 * far_rock);
#endif
#endif
	a.rgb *= GAIN[int(id)];
}
