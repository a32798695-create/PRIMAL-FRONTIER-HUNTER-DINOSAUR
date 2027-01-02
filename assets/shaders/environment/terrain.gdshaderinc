// The land. DETAIL 0..3 = LOW..ULTRA (Settings terrain_detail). SKIN = ready-made mesh with terrain paint (cave roofs).
// Layers of the ground arrays: 0 leaves 1 moss 2 grass 3 drygrass 4 dirt 5 mud 6 swamp 7 gravel 8 sand 9 cliff 10 redrock 11 needles
render_mode world_vertex_coords, cull_back, diffuse_lambert, specular_schlick_ggx;

#include "world.gdshaderinc"

uniform sampler2D height_map : filter_nearest, repeat_disable;
uniform sampler2D water_map : filter_nearest, repeat_disable;
uniform sampler2D land_normal : hint_normal, filter_linear_mipmap, repeat_disable;
uniform sampler2D splat_0 : filter_linear_mipmap, repeat_disable;
uniform sampler2D splat_1 : filter_linear_mipmap, repeat_disable;
uniform sampler2D splat_2 : filter_linear_mipmap, repeat_disable;
uniform sampler2D land_tint : filter_linear_mipmap, repeat_disable;
uniform sampler2DArray ground_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray ground_shape : filter_linear_mipmap_anisotropic, repeat_enable;

uniform float lod_range = 104.0;      // metres up to which patches with 1 m cells are used
uniform float shadow_distance = 130.0;
uniform float forest_distance = 900.0; // where single trees end and the land itself has to look wooded

const float GROUND_TILE = 2.6;
const float ROCK_TILE = 6.4;
const float FAR_TILE = 0.23;          // second, larger and turned copy of the same ground hides the repetition
const mat2 TURN = mat2(vec2(0.8253, 0.5646), vec2(-0.5646, 0.8253));

const vec3 GAIN[12] = vec3[](vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0), vec3(1.0));
// how much water darkens a layer
const float SOAK[12] = float[](0.5, 0.35, 0.45, 0.5, 0.62, 0.5, 0.4, 0.45, 0.55, 0.42, 0.45, 0.5);

varying vec3 world;
varying float eye_distance;
#ifdef SKIN
varying vec3 skin_normal;
#endif

float land(ivec2 p) {
	return texelFetch(height_map, clamp(p, ivec2(0), ivec2(2048)), 0).r;
}

void vertex() {
	vec2 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xz;
#ifdef SKIN
	skin_normal = NORMAL;
#else
	// Every vertex slides in height towards the next coarser grid before that grid takes over, so levels change without a pop.
	int cell = int(MODEL_MATRIX[0][0] + 0.5);
	ivec2 odd = ivec2(int(UV.x + 0.5) & 1, int(UV.y + 0.5) & 1);
	ivec2 at = ivec2(round(VERTEX.xz)) + 1024;
	float reach = lod_range * float(cell);
	float k = clamp((distance(VERTEX.xz, eye) - reach * 0.78) / (reach * 0.22 - 6.0), 0.0, 1.0);
	if (k >= 1.0) {
		at -= odd * cell;
		VERTEX.xz = vec2(at - 1024);
		VERTEX.y = land(at);
	} else {
		ivec2 o = ivec2(odd.x, -odd.y) * cell;
		VERTEX.y = mix(land(at), 0.5 * (land(at + o) + land(at - o)), k);
	}
	NORMAL = vec3(0.0, 1.0, 0.0);
#endif
	world = VERTEX;
	eye_distance = distance(VERTEX, MAIN_CAM_INV_VIEW_MATRIX[3].xyz);
}

void keep_best(float w, float id, inout vec4 best, inout vec3 who) {
	if (w > best.x) {
		best = vec4(w, best.xyz);
		who = vec3(id, who.xy);
	} else if (w > best.y) {
		best = vec4(best.x, w, best.yz);
		who = vec3(who.x, id, who.y);
	} else if (w > best.z) {
		best = vec4(best.xy, w, best.z);
		who.z = id;
	} else {
		best.w = max(best.w, w);
	}
}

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

void fragment() {
	vec2 lm = world.xz / WORLD_SIZE + 0.5;
#ifdef SKIN
	vec3 n = normalize(skin_normal);
#else
	vec2 nn = texture(land_normal, lm).rg * 2.0 - 1.0;
	vec3 n = vec3(nn.x, sqrt(max(1.0 - dot(nn, nn), 0.03)), nn.y);
#endif
	vec4 s0 = texture(splat_0, lm);
	vec4 s1 = texture(splat_1, lm);
	vec4 s2 = texture(splat_2, lm);
	vec2 canopy = canopy_at(world.xz);

	// The three strongest ground layers; the next one is subtracted so that nothing jumps when the ranking changes.
	vec4 best = vec4(0.0);
	vec3 who = vec3(0.0);
	keep_best(s0.r, 0.0, best, who);
	keep_best(s0.g, 1.0, best, who);
	keep_best(s0.b, 2.0, best, who);
	keep_best(s0.a, 3.0, best, who);
	keep_best(s1.r, 4.0, best, who);
	keep_best(s1.g, 5.0, best, who);
	keep_best(s1.b, 6.0, best, who);
	keep_best(s1.a, 7.0, best, who);
	keep_best(s2.r, 8.0, best, who);
	keep_best(s2.a, 11.0, best, who);

	vec2 uv = world.xz / GROUND_TILE;
	vec2 uv_far = (world.xz * TURN) * (FAR_TILE / GROUND_TILE);
	float patches = value_noise(world.xz * 0.37);
	float far = clamp(smoothstep(5.0, 42.0, eye_distance) * 0.9 + (patches - 0.5) * 0.35, 0.0, 1.0);

	vec4 a0;
	vec4 a1;
	vec3 b0;
	vec3 b1;
	sample_ground(who.x, uv, uv_far, far, a0, b0);
	sample_ground(who.y, uv, uv_far, far, a1, b1);
#if DETAIL >= 2
	vec4 a2;
	vec3 b2;
	sample_ground(who.z, uv, uv_far, far, a2, b2);
	vec3 w = max(best.xyz - best.w, 0.0);
	vec3 tall = vec3(a0.a, a1.a, a2.a) * 0.55 + w / (w.x + w.y + w.z + 0.001);
	w = max(tall - max(tall.x, max(tall.y, tall.z)) + 0.16, 0.0) * step(0.002, w);
	w /= w.x + w.y + w.z + 0.0001;
	vec4 a = a0 * w.x + a1 * w.y + a2 * w.z;
	vec3 b = b0 * w.x + b1 * w.y + b2 * w.z;
	float soak = SOAK[int(who.x)] * w.x + SOAK[int(who.y)] * w.y + SOAK[int(who.z)] * w.z;
#else
	vec2 w = max(best.xy - best.z, 0.0);
	vec2 tall = vec2(a0.a, a1.a) * 0.55 + w / (w.x + w.y + 0.001);
	w = max(tall - max(tall.x, tall.y) + 0.2, 0.0) * step(0.002, w);
	w /= w.x + w.y + 0.0001;
	vec4 a = a0 * w.x + a1 * w.y;
	vec3 b = b0 * w.x + b1 * w.y;
	float soak = SOAK[int(who.x)] * w.x + SOAK[int(who.y)] * w.y;
#endif
	vec2 bump = (b.xy * 2.0 - 1.0) * 1.15;
	vec3 bend = vec3(bump.x, 0.0, bump.y);
	float rough = b.b;
	float relief = a.a;

	float rock = s2.g + s2.b;
	if (rock > 0.02) {
		vec4 ra;
		vec3 rb;
		float rr;
		sample_rock(s2.b > s2.g ? 10.0 : 9.0, n, far, ra, rb, rr);
		float m = smoothstep(-0.14, 0.14, rock * 1.25 - 0.62 + (ra.a - a.a) * 0.45);
		a = mix(a, ra, m);
		bend = mix(bend, rb * 1.3, m);
		rough = mix(rough, rr, m);
		soak = mix(soak, 0.42, m);
	}

	vec3 tint = texture(land_tint, lm).rgb * 2.0;
	vec3 color = a.rgb * tint;
	float shade = mix(0.62, 1.0, smoothstep(0.0, 0.45, a.a));

	// Water on the ground: rain everywhere, a dark wet rim along every shore, puddles in flat hollows.
	float wet = wetness * mix(1.0, 0.75, canopy.r);
#if DETAIL >= 1
	float level = texelFetch(water_map, ivec2((world.xz + 1024.0) * 0.5), 0).r;
	wet = max(wet, smoothstep(0.38, 0.06, world.y - level + (patches - 0.5) * 0.2));
#endif
	color *= mix(1.0, 1.0 - soak, wet);
	rough = mix(rough, rough * 0.45 + 0.02, wet);
#if DETAIL >= 1
	float flat_ground = smoothstep(0.972, 0.994, n.y);
	float pool = smoothstep(0.62, 0.78, wetness * 1.05 + (patches - 0.5) * 0.9 - a.a * 0.45) * flat_ground * smoothstep(0.45, 0.8, wetness);
	color *= mix(1.0, 0.55, pool);
	rough = mix(rough, 0.05, pool);
	bend *= 1.0 - pool;
	shade = mix(shade, 1.0, pool);
#endif

	// Beyond the last single tree the land itself carries the colour of the crowns.
	float wood = canopy.r * smoothstep(forest_distance * 0.72, forest_distance, eye_distance);
	float crowns = value_noise(world.xz * 0.21) * 0.6 + value_noise(world.xz * 0.47) * 0.4;
	color = mix(color, vec3(0.045, 0.062, 0.026) * (0.55 + 0.9 * crowns) * tint, wood);
	rough = mix(rough, 0.95, wood);

	// Single trees only cast shadows near the camera; further out the shade of the crowns is painted.
	float lost_shadow = canopy.r * smoothstep(shadow_distance * 0.75, shadow_distance, eye_distance) * (1.0 - wood);
	color *= mix(1.0, 0.5, lost_shadow);

	vec3 nrm = normalize(n + bend * mix(1.0, 0.35, smoothstep(60.0, 260.0, eye_distance)));
	NORMAL = normalize((VIEW_MATRIX * vec4(nrm, 0.0)).xyz);
	ALBEDO = color;
	ROUGHNESS = rough;
	SPECULAR = mix(0.28, 0.5, wet);
	AO = shade * sky_access(canopy, 0.0);
	AO_LIGHT_AFFECT = 0.12;
}
