// A thin column of smoke on one upright card: bends with the wind, tears and fades with the height.
shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

#include "world.gdshaderinc"

uniform float density = 0.32;
uniform vec3 glow_color : source_color = vec3(1.0, 0.42, 0.14);

varying float seed;

float fbm(vec2 p) {
	return value_noise(p) * 0.50 + value_noise(p * 2.07 + 5.1) * 0.30 + value_noise(p * 4.2 + 1.7) * 0.20;
}

void vertex() {
	vec3 centre = MODEL_MATRIX[3].xyz;
	seed = hash12(centre.xz);
	vec3 to_eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz - centre;
	to_eye.y = 0.0;
	to_eye = normalize(to_eye + vec3(0.0001, 0.0, 0.0));
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), to_eye));
	float h = VERTEX.y;
	vec3 p = centre + right * VERTEX.x + vec3(0.0, h, 0.0);
	p.xz += wind_dir * h * h * (0.018 + 0.075 * wind_strength);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	float h = 1.0 - UV.y;
	float x = UV.x * 2.0 - 1.0;
	float t = TIME * 0.11 + seed * 31.0;
	float bend = (fbm(vec2(h * 2.6 - t * 1.3, seed * 7.0)) - 0.5) * 0.9 * smoothstep(0.0, 0.5, h);
	float n = fbm(vec2(x * 1.4 + bend, h * 3.4 - t * 2.1));
	float f = fbm(vec2(x * 3.6 - 2.0, h * 8.0 - t * 4.4));
	float width = mix(0.10, 0.62, pow(h, 0.8));
	float body = 1.0 - smoothstep(width * 0.1, width, abs(x + bend * 0.7));
	float a = body * smoothstep(0.30, 0.78, n * 0.75 + f * 0.35) * smoothstep(0.0, 0.07, h) * pow(1.0 - h, 1.25);
	// unlit cards take the colour of the day from the sun and a little of the fire below
	vec3 day = mix(vec3(0.020, 0.024, 0.034), vec3(0.30, 0.32, 0.35) + sun_color * 0.16, 1.0 - night_factor);
	ALBEDO = day + glow_color * 0.35 * exp(-h * 16.0) * mix(0.4, 1.0, night_factor);
	ALPHA = clamp(a * density, 0.0, 1.0);
}
