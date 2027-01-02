// The land. DETAIL 0..3 = LOW..ULTRA (Settings terrain_detail). SKIN = ready-made mesh with terrain paint (cave roofs).
// Layers of the ground arrays: 0 leaves 1 moss 2 grass 3 drygrass 4 dirt 5 mud 6 swamp 7 gravel 8 sand 9 cliff 10 redrock 11 needles
render_mode world_vertex_coords, cull_back, diffuse_lambert, specular_schlick_ggx;

#include "ground.gdshaderinc"

uniform sampler2D height_map : filter_nearest, repeat_disable;
uniform sampler2D water_map : filter_nearest, repeat_disable;
uniform sampler2D land_normal : hint_normal, filter_linear_mipmap, repeat_disable;
uniform sampler2D splat_0 : filter_linear_mipmap, repeat_disable;
uniform sampler2D splat_1 : filter_linear_mipmap, repeat_disable;
uniform sampler2D splat_2 : filter_linear_mipmap, repeat_disable;
uniform sampler2D land_tint : filter_linear_mipmap, repeat_disable;

uniform float lod_range = 104.0;      // metres up to which patches with 1 m cells are used
uniform float shadow_distance = 130.0;
uniform float forest_distance = 900.0; // where single trees end and the land itself has to look wooded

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
	AO = shade * sky_access(canopy, 0.0) * cave_shade(world.xz);
	AO_LIGHT_AFFECT = 0.12;
}
