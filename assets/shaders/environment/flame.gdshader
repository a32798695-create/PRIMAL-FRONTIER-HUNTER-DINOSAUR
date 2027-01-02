// Fire on one upright card that turns to the camera: licking tongues from rising noise, white-hot at the foot, torn and red at the top.
shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

#include "world.gdshaderinc"

uniform float seed = 0.0;
uniform float power = 1.0;

float fbm(vec2 p) {
	return value_noise(p) * 0.55 + value_noise(p * 2.1 + 7.3) * 0.30 + value_noise(p * 4.3 + 3.1) * 0.15;
}

void vertex() {
	vec3 centre = MODEL_MATRIX[3].xyz;
	vec3 to_eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz - centre;
	to_eye.y = 0.0;
	to_eye = normalize(to_eye + vec3(0.0001, 0.0, 0.0));
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), to_eye));
	vec3 p = centre + right * VERTEX.x + vec3(0.0, VERTEX.y, 0.0) + to_eye * 0.12;
	p.xz += wind_dir * VERTEX.y * VERTEX.y * (0.10 + 0.16 * wind_strength);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	float h = 1.0 - UV.y;
	float x = UV.x * 2.0 - 1.0;
	float t = TIME * 1.15 + seed * 17.0;
	float sway = (fbm(vec2(h * 1.7 - t * 0.9, seed * 5.0)) - 0.5) * 0.75 * h;
	float n = fbm(vec2(x * 2.3 + seed * 9.0, h * 1.9 - t * 1.7));
	float fine = fbm(vec2(x * 5.0 - seed * 4.0, h * 3.6 - t * 2.9));
	float width = mix(0.62, 0.06, pow(h, 0.75)) * (0.75 + 0.55 * n);
	float body = 1.0 - smoothstep(width * 0.35, width, abs(x + sway));
	float top = smoothstep(1.0, 0.28, h + (0.62 - n) * 0.95 + (0.5 - fine) * 0.35);
	float foot = smoothstep(0.0, 0.10, h);
	float fire = body * top * foot * (0.55 + 0.75 * fine);
	float heat = clamp(fire * 1.5 - h * 0.55, 0.0, 1.0);
	vec3 color = mix(vec3(0.75, 0.10, 0.015), vec3(1.7, 0.62, 0.12), smoothstep(0.05, 0.55, heat));
	color = mix(color, vec3(2.0, 1.45, 0.62), smoothstep(0.45, 0.95, heat));
	ALBEDO = color * fire * 1.25 * power;
	ALPHA = clamp(fire * 1.6, 0.0, 1.0);
}
