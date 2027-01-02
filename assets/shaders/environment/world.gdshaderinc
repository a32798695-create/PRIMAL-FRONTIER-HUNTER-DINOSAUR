// Shared by every material of the land: global weather state, canopy shade, cheap noise, LOD dithering.

global uniform vec2 wind_dir;
global uniform float wind_strength;
global uniform float wind_gust;
global uniform float wetness;
global uniform float rain_intensity;
global uniform vec3 sun_dir;
global uniform vec3 sun_color;
global uniform float night_factor;
global uniform vec3 player_pos;
global uniform vec4 grass_bender_0;
global uniform vec4 grass_bender_1;
global uniform vec4 grass_bender_2;
global uniform vec4 grass_bender_3;
// r = how closed the crowns are overhead, g = share of open sky that hills and cliffs leave, b = depth inside a cave
global uniform sampler2D canopy_map : repeat_disable, filter_linear;

const float WORLD_SIZE = 2048.0;

float hash12(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), f.x), mix(hash12(i + vec2(0.0, 1.0)), hash12(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Interleaved gradient noise: an even screen pattern for dissolving LODs into each other.
float screen_dither(vec2 frag) {
	return fract(52.9829189 * fract(dot(floor(frag), vec2(0.06711056, 0.00583715))));
}

vec2 canopy_at(vec2 xz) {
	return textureLod(canopy_map, xz / WORLD_SIZE + 0.5, 0.0).rg;
}

// Share of sky light that finds its way into a cave; only for things on its floor, not for the hill above it.
float cave_shade(vec2 xz) {
	return mix(1.0, 0.05, textureLod(canopy_map, xz / WORLD_SIZE + 0.5, 0.0).b);
}

// Light that reaches a point from the sky: closed crowns and narrow canyons are darker.
float sky_access(vec2 canopy, float height_over_ground) {
	float crowns = canopy.r * (1.0 - smoothstep(4.0, 26.0, height_over_ground));
	return mix(1.0, 0.34, crowns) * mix(0.45, 1.0, canopy.g);
}
