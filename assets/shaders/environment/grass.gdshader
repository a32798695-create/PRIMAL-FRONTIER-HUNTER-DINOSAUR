// Blade grass without any work for the CPU: every patch is the same mesh, blades read ground height, density, length and dryness
// from maps in the vertex shader and fold away where nothing grows.
// Mesh: VERTEX.xz root, UV (-1..1 across, 0..1 up), UV2 (turn, luck).
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;

#include "world.gdshaderinc"

uniform sampler2D height_map : filter_nearest, repeat_disable;
uniform sampler2D grass_map : filter_linear, repeat_disable;
uniform sampler2D land_tint : filter_linear, repeat_disable;
uniform vec4 ring = vec4(-2.0, -1.0, 30.0, 40.0);   // metres: appear from..to, vanish from..to
uniform float blade_width = 0.011;
uniform float share = 1.0;

varying vec3 color;
varying float up_share;
varying float light;

float land(vec2 p) {
	vec2 f = clamp(p + 1024.0, 0.0, 2047.99);
	ivec2 i = ivec2(f);
	vec2 k = f - vec2(i);
	float b = texelFetch(height_map, i + ivec2(1, 0), 0).r;
	float c = texelFetch(height_map, i + ivec2(0, 1), 0).r;
	if (k.x + k.y <= 1.0) {
		float a = texelFetch(height_map, i, 0).r;
		return a + (b - a) * k.x + (c - a) * k.y;
	}
	float d = texelFetch(height_map, i + ivec2(1, 1), 0).r;
	return d + (c - d) * (1.0 - k.x) + (b - d) * (1.0 - k.y);
}

vec2 push_from(vec2 root, float ground, vec4 who) {
	vec2 d = root - who.xz;
	float near = (1.0 - smoothstep(who.w * 0.3, who.w, length(d))) * step(abs(who.y - ground), who.w + 1.0);
	return normalize(d + vec2(1e-3)) * near;
}

void vertex() {
	vec2 root = VERTEX.xz;
	vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	float d = distance(root, eye.xz);
	vec4 g = textureLod(grass_map, root / WORLD_SIZE + 0.5, 0.0);
	float luck = UV2.y;
	float shown = smoothstep(ring.x, ring.y, d) * (1.0 - smoothstep(ring.z, ring.w, d + luck * (ring.w - ring.z) * 0.5));
	float clump = value_noise(root * 1.3);
	float keep = g.r * (0.45 + 0.95 * clump) * share;
	float there = step(luck, keep) * step(0.02, shown);
	if (there < 0.5) {
		VERTEX = vec3(root.x, -1000.0, root.y);
	} else {
		float ground = land(root);
		float other = fract(luck * 37.17);
		float tuft = smoothstep(0.55, 0.9, value_noise(root * 0.63 + 31.0));
		float tall = (mix(0.05, 0.98, g.g) * (0.55 + 0.55 * other + 0.45 * (clump - 0.5)) + 0.20 * tuft * (0.4 + 0.6 * other)) * mix(0.25, 1.0, shown);
		float turn = UV2.x * TAU;
		vec2 across = vec2(cos(turn), sin(turn));
		vec2 ahead = vec2(-across.y, across.x);
		float t = UV.y;
		float gust = 0.5 + 0.5 * sin(dot(root, wind_dir) * 0.11 - TIME * 1.35 + clump * 1.5);
		float power = wind_strength * (0.35 + 0.9 * gust) + wind_gust * gust;
		vec2 bend = ahead * (0.20 + 0.42 * other) + wind_dir * power * (0.55 + 0.25 * sin(TIME * (3.0 + other * 2.0) + root.x * 3.0));
		vec2 push = push_from(root, ground, vec4(player_pos, 0.85)) + push_from(root, ground, grass_bender_0) + push_from(root, ground, grass_bender_1)
				+ push_from(root, ground, grass_bender_2) + push_from(root, ground, grass_bender_3);
		bend += push * 2.2;
		vec2 off = bend * t * t * tall * 0.62;
		float sag = clamp(dot(off, off) / max(tall * tall, 1e-4), 0.0, 0.9);
		float wide = blade_width * (1.0 + d * 0.045) * (0.75 + 0.5 * other) * (1.0 + 0.5 * g.g);
		vec3 p = vec3(root.x, ground - 0.02, root.y);
		p.xz += across * UV.x * wide * (1.0 - t * t * 0.92) + off;
		p.y += tall * t * sqrt(1.0 - sag);
		VERTEX = p;
		// blades are lit like a soft lawn, not like sheets of metal
		NORMAL = normalize(vec3(ahead.x * 0.35 + across.x * UV.x * 0.35, 1.0, ahead.y * 0.35 + across.y * UV.x * 0.35));
		float dry = clamp(g.b + (clump - 0.5) * 0.7 + (other - 0.5) * 0.35, 0.0, 1.0);
		vec3 green = mix(vec3(0.058, 0.105, 0.022), vec3(0.125, 0.160, 0.040), other);
		vec3 gold = mix(vec3(0.290, 0.205, 0.075), vec3(0.420, 0.315, 0.135), other);
		vec3 tint = textureLod(land_tint, root / WORLD_SIZE + 0.5, 0.0).rgb * 2.0;
		color = mix(green, gold, smoothstep(0.25, 0.8, dry)) * tint * mix(0.55, 1.2, t);
		up_share = t;
		light = sky_access(canopy_at(root), 0.0) * mix(0.38, 1.0, t);
	}
}

void fragment() {
	float wet = wetness * 0.7;
	ALBEDO = color * (1.0 - 0.28 * wet);
	ROUGHNESS = mix(0.62, 0.30, wet);
	SPECULAR = 0.30;
	AO = light;
	AO_LIGHT_AFFECT = 0.25;
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	BACKLIGHT = color * vec3(0.9, 1.0, 0.35) * 0.55 * up_share;
}
