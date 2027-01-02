// Rivers, lakes and swamp. LEVEL 0 cheap, 1 shore foam and depth from the land, 2 refraction, 3 marched reflections.
// Colour is added up as light that leaves the water (premultiplied): reflection + scattering + foam, ALPHA hides the ground below.
render_mode blend_premul_alpha, depth_draw_always, cull_back, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;

#include "world.gdshaderinc"

uniform sampler2D waves : filter_linear_mipmap, repeat_enable;      // rg normal, b foam
uniform sampler2D height_map : filter_nearest, repeat_disable;
#if LEVEL >= 2
uniform sampler2D screen_map : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
#endif

varying vec3 world;
varying vec2 flow;
varying vec4 kind;       // depth / 6, white water, still, brown

float land(vec2 p) {
	vec2 f = clamp(p + 1024.0, 0.0, 2047.99);
	ivec2 i = ivec2(f);
	vec2 k = f - vec2(i);
	float a = texelFetch(height_map, i, 0).r;
	float b = texelFetch(height_map, i + ivec2(1, 0), 0).r;
	float c = texelFetch(height_map, i + ivec2(0, 1), 0).r;
	float d = texelFetch(height_map, i + ivec2(1, 1), 0).r;
	return mix(mix(a, b, k.x), mix(c, d, k.x), k.y);
}

// Slope of one ring field: drops fall at random places of a grid, every drop draws a widening ring.
vec2 rain_rings(vec2 p, float time) {
	vec2 cell = floor(p);
	vec2 f = p - cell;
	float luck = hash12(cell);
	float t = fract(time * 0.9 + luck * 7.0);
	vec2 centre = 0.25 + 0.5 * vec2(hash12(cell + floor(time * 0.9 + luck * 7.0) + 3.1), hash12(cell.yx + floor(time * 0.9 + luck * 7.0) + 7.7));
	vec2 d = f - centre;
	float r = length(d) + 1e-4;
	float w = (r - t * 0.42) * 30.0;
	return d / r * sin(w) * exp(-w * w * 0.12) * (1.0 - t) * (1.0 - t);
}

void vertex() {
	world = VERTEX;
	flow = UV2;
	kind = COLOR;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

vec3 moving(vec2 uv, vec2 speed, float time) {
	float a = fract(time);
	float b = fract(time + 0.5);
	vec3 p = texture(waves, uv - speed * a).rgb;
	vec3 q = texture(waves, uv - speed * b + vec2(0.37, 0.61)).rgb;
	return mix(p, q, abs(a * 2.0 - 1.0));
}

void fragment() {
	float away = length(VERTEX);
	float still = kind.z;
#if LEVEL >= 1
	float depth = max(world.y - land(world.xz), 0.0);
#else
	float depth = kind.x * 6.0;
#endif
	float speed = length(flow);
	float power = clamp(wind_strength + 0.6 * wind_gust, 0.0, 1.6);
	// small ripples carried by the current, broad swell driven by the wind
	vec3 fine = moving(world.xz * 0.31, flow * 0.62, TIME * 0.5);
	vec2 drift = wind_dir * TIME * (0.06 + 0.07 * power);
	vec3 broad = texture(waves, world.xz * 0.071 - drift * 0.55).rgb;
	vec3 cross_ = texture(waves, world.xz.yx * vec2(0.113, -0.113) + drift.yx * vec2(0.5, -0.4)).rgb;
	float calm = smoothstep(0.02, 0.9, depth);
	float rough_water = 0.16 + 0.55 * smoothstep(0.3, 2.2, speed) + 0.8 * kind.y;
	vec2 slope = (fine.rg * 2.0 - 1.0) * mix(rough_water, 0.05 + 0.07 * power, still) + ((broad.rg * 2.0 - 1.0) * 0.55 + (cross_.rg * 2.0 - 1.0) * 0.35) * mix(0.14, 0.05 + 0.16 * power, still);
	slope *= mix(0.35, 1.0, calm) / (1.0 + away * 0.011);
#if LEVEL >= 1
	if (rain_intensity > 0.02 && away < 45.0) {
		float near = (1.0 - away / 45.0) * rain_intensity;
		slope += (rain_rings(world.xz * 2.3, TIME) + rain_rings(world.xz * 3.7 + 13.0, TIME * 1.13)) * 0.55 * near;
	}
#endif
	vec3 n = normalize(vec3(slope.x, 1.0, slope.y));
	vec3 view = normalize(INV_VIEW_MATRIX[3].xyz - world);
	float facing = clamp(dot(n, view), 0.02, 1.0);
	float mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0);

	// light is swallowed on its way down and back: clear mountain water, green lowland river, tea in the swamp
	vec3 swallow = mix(vec3(0.52, 0.20, 0.17), vec3(0.62, 0.95, 1.9), kind.w);
	vec3 milk = mix(vec3(0.030, 0.070, 0.058), vec3(0.060, 0.046, 0.018), kind.w);
	float way = depth * (1.0 + 1.0 / max(view.y, 0.28)) * 0.72;
	vec3 through = exp(-swallow * way);
	float clear = dot(through, vec3(0.3, 0.5, 0.2));

	// foam: along the shore, in rapids, below the falls
	float lace = mix(moving(world.xz * 0.23, flow * 0.5, TIME * 0.42).b, broad.b, 0.35);
	float foam = smoothstep(1.02 - kind.y * 0.95, 1.45 - kind.y * 0.95, lace + 0.55 * kind.y);
#if LEVEL >= 1
	float edge = 1.0 - smoothstep(0.0, 0.16 + 0.10 * (1.0 - still), depth + 0.05 * sin(TIME * 0.9 + world.x * 0.7 + world.z * 0.6));
	foam = max(foam, edge * smoothstep(0.35, 0.8, lace + edge * 0.35) * (1.0 - 0.75 * kind.w) * 0.55);
#endif
	foam *= 1.0 - 0.6 * kind.w;

	vec2 canopy = canopy_at(world.xz);
	float open_sky = mix(0.55, 1.0, canopy.g) * (1.0 - 0.45 * canopy.r);
	// the last centimetres at the bank melt into the wet ground
	float melt = smoothstep(0.0, 0.05, depth);
	ALBEDO = milk * (1.0 - clear) * 1.6 * (1.0 - mirror) * (1.0 - foam) + vec3(0.72, 0.76, 0.76) * foam;
	float cover = 1.0 - (1.0 - mirror) * clear;
#if LEVEL >= 2
	vec2 bent = SCREEN_UV + slope * vec2(0.5, -0.5) * clamp(depth, 0.0, 1.0) * 0.16 / (1.0 + away * 0.06);
	float raw = texture(depth_map, bent).r;
	vec4 back = INV_PROJECTION_MATRIX * vec4(bent * 2.0 - 1.0, raw, 1.0);
	if (-back.z / back.w < away * 0.98 - 0.5) {
		bent = SCREEN_UV;       // something stands in front of the water there
	}
	vec3 ground = textureLod(screen_map, bent, clamp(depth * 0.5, 0.0, 2.0)).rgb;
	EMISSION = ground * through * (1.0 - mirror) * (1.0 - foam) * melt;
	cover = 1.0;
#endif
	ALPHA = mix(cover, 1.0, foam) * melt;
	ALBEDO *= melt;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(n, vec3(0.0, 1.0, 0.0), foam * 0.6), 0.0)).xyz);
	ROUGHNESS = mix(0.06 + 0.10 * smoothstep(15.0, 260.0, away) + 0.06 * power * still, 0.9, foam);
	SPECULAR = 0.26 * open_sky * melt;
	AO = mix(1.0, open_sky, 0.8);
}
