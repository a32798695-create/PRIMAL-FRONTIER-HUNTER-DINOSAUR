// Every plant with a mesh: wood and leaves of one tree come from the same texture array and are one draw call.
// CLOSE = normal map and leaf flutter, SMALL = bends around walkers, BAKE = writes the pictures for the far impostors.
// Vertex layout: see tools/world/plantmesh.py (COLOR: light, phase, swing, flutter; UV2: array layer, free tint).
#include "world.gdshaderinc"

uniform sampler2DArray plants_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2DArray plants_shape : filter_linear_mipmap, repeat_enable;
// begin and end of appearing (x, y) and of vanishing (z, w) in metres from the eye, measured at the foot of the plant
uniform vec4 fade = vec4(-2.0, -1.0, 1e6, 2e6);
uniform float shadow_distance = 130.0;

const float FIRST_LEAF_LAYER = 7.5;

varying flat float layer;
varying flat vec3 shade_tint;
varying flat vec2 shown;      // share that has appeared, share that has not vanished yet
varying vec4 light_reach;   // x own shade of the crown, y share of sky, z sunlight that neighbours let through, w height over the foot
#ifdef BAKE
uniform vec3 bake_right;    // right hand side of the picture
#endif

vec3 wind_offset(vec3 p, vec3 foot, float size, vec4 c, float time) {
	vec3 along = vec3(wind_dir.x, 0.0, wind_dir.y);
	float h = max(p.y - foot.y, 0.0);
	float wave = dot(foot.xz, wind_dir) * 0.045 - time * 0.9;
	float gust = 0.5 + 0.5 * sin(wave) * sin(wave * 0.37 + 1.7);
	float power = wind_strength * (0.45 + 0.9 * gust) + wind_gust * gust;
	// the whole plant leans and swings back
	float sway = h * h / (h + 24.0) * 0.020 * power * (0.65 + 0.35 * sin(time * 0.75 + foot.x * 0.3 + foot.z * 0.23));
	// branches swing on their own
	float beat = time * (1.5 + c.g) + c.g * 40.0 + foot.x;
	vec3 d = along * (sway + c.b * size * power * (0.16 + 0.15 * sin(beat)));
	d.y += c.b * size * power * 0.10 * sin(beat * 1.31 + 1.0);
#ifdef CLOSE
	float quick = time * 7.5 + dot(p, vec3(2.1, 1.3, 1.7)) + c.g * 20.0;
	d += c.a * power * 0.035 * vec3(sin(quick), cos(quick * 1.17), sin(quick * 0.83 + 2.0));
#endif
	return d;
}

#ifdef SMALL
vec3 push_away(vec3 p, vec3 foot, vec4 who) {
	vec2 d = p.xz - who.xz;
	float near = 1.0 - smoothstep(who.w * 0.25, who.w, length(d));
	near *= step(abs(who.y - foot.y), who.w + 1.0);
	float h = clamp(p.y - foot.y, 0.0, 1.1);
	return vec3(normalize(d + vec2(1e-3)) * near * h * 0.62, -near * h * 0.40).xzy;
}
#endif

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[1].xyz);
	vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	layer = UV2.x;
	float d = distance(foot, eye);
	shown = vec2(smoothstep(fade.x, fade.y, d), 1.0 - smoothstep(fade.z, fade.w, d));
#ifdef BAKE
	shown = vec2(1.0);
	shade_tint = vec3(1.0);
	light_reach = vec4(COLOR.r, 1.0, 1.0, VERTEX.y);
#else
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (min(shown.x, shown.y) <= 0.0) {
		VERTEX = vec3(0.0);      // all corners in one point: nothing is drawn
	} else {
		vec3 q = p + wind_offset(p, foot, size, COLOR, TIME);
#ifdef SMALL
		q += push_away(p, foot, vec4(player_pos, 0.9)) + push_away(p, foot, grass_bender_0) + push_away(p, foot, grass_bender_1)
				+ push_away(p, foot, grass_bender_2) + push_away(p, foot, grass_bender_3);
#endif
		VERTEX = (inverse(MODEL_MATRIX) * vec4(q, 1.0)).xyz;
	}
	float luck = hash12(floor(foot.xz * 8.0));
	float region = value_noise(foot.xz * 0.013) - 0.5;
	float leaf = step(FIRST_LEAF_LAYER, layer);
	float t = (UV2.y - 0.5) * 0.7 + (luck - 0.5) * 0.55 + region * 0.7;
	// leaves drift between blue-green and olive gold, wood only between dark and light
	shade_tint = mix(vec3(1.0 + 0.3 * (luck - 0.5)), vec3(1.0 + 0.42 * t, 1.0 + 0.16 * t, 1.0 - 0.28 * t) * (0.96 + 0.24 * (luck - 0.5)), leaf);
	vec2 canopy = canopy_at(foot.xz);
	float h = p.y - foot.y;
	float crowns = canopy.r * (1.0 - smoothstep(6.0, 24.0, h));
	// beyond the shadow map the crowns overhead are only known from the canopy map
	float far = smoothstep(shadow_distance * 0.75, shadow_distance, distance(p, eye));
	light_reach = vec4(COLOR.r, sky_access(canopy, h), 1.0 - 0.75 * crowns * far, h);
#endif
}

void fragment() {
#ifndef BAKE
	// neighbours in the chain of detail use opposite halves of the same pattern: one fills the holes of the other
	float grain = screen_dither(FRAGCOORD.xy);
	if (shown.y <= grain || shown.x <= 1.0 - grain) {
		discard;
	}
#endif
	vec4 a = texture(plants_albedo, vec3(UV, layer));
	bool leaf = layer > FIRST_LEAF_LAYER;
	if (leaf) {
		// Small mip levels hold the share of a texel that is covered. Testing it against a screen pattern keeps that share
		// of the pixels, so far crowns stay as airy as near ones instead of closing up or dissolving.
		vec2 dx = dFdx(UV) * 1024.0;
		vec2 dy = dFdy(UV) * 1024.0;
		float mip = 0.5 * log2(max(max(dot(dx, dx), dot(dy, dy)), 1e-4));
		float soft = clamp(mip * 0.55, 0.0, 1.0);
		if (a.a * (1.0 + 0.12 * soft) < mix(0.45, 0.16 + 0.60 * screen_dither(FRAGCOORD.xy), soft)) {
			discard;
		}
	}
	float own = light_reach.x;
	vec3 color = a.rgb * shade_tint;
	if (!leaf) {
		// large patches on long trunks, moss that climbs up from the ground
		float patches = value_noise(vec2(UV.x * 1.7, UV.y * 0.55) + layer * 7.0);
		color *= 0.74 + 0.52 * patches;
		float moss = smoothstep(0.42, 0.80, value_noise(UV * vec2(3.1, 2.3) + 11.0) + 0.30 - 0.11 * light_reach.w) * 0.75;
		color = mix(color, vec3(0.105, 0.125, 0.035) * (0.35 + 1.3 * dot(a.rgb, vec3(3.0))), moss);
	}
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;   // crowns are shaded as one volume, leaf backs do not turn the normal around
#ifdef CLOSE
	vec4 b = texture(plants_shape, vec3(UV, layer));
	vec3 m;
	m.xy = (b.rg * 2.0 - 1.0) * (leaf ? 0.8 : 1.15);
	m.z = sqrt(max(1.0 - dot(m.xy, m.xy), 0.05));
	n = normalize(TANGENT * m.x + BINORMAL * m.y + n * m.z);
	float rough = b.b;
	float thin = leaf ? b.a : 0.0;
#else
	float rough = leaf ? 0.62 : 0.92;
	float thin = leaf ? 0.55 : 0.0;
#endif
#ifdef BAKE
	// BAKE 0: colour, BAKE 1: normal to the right and up, own shade
#if BAKE == 0
	ALBEDO = color;
#else
	vec3 world_n = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = vec3(dot(world_n, bake_right) * 0.5 + 0.5, world_n.y * 0.5 + 0.5, own);
#endif
#else
	float wet = wetness * (leaf ? 0.6 : 0.9);
	ALBEDO = color * mix(0.62, 1.0, own) * (1.0 - 0.30 * wet);
	NORMAL = n;
	ROUGHNESS = mix(rough, 0.32, wet * 0.8);
	SPECULAR = leaf ? 0.34 : 0.25;
	AO = own * light_reach.y * (leaf ? 1.0 : 0.9);
	AO_LIGHT_AFFECT = 1.0 - light_reach.z;
	if (leaf) {
		BACKLIGHT = a.rgb * shade_tint * vec3(1.05, 1.15, 0.45) * thin * own * 0.85 * light_reach.z;
	}
#endif
}
