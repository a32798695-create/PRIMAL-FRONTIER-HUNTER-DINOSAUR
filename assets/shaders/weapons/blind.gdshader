// Venom in the eyes: the picture swims, darkens and only slowly becomes clear again from the middle.
shader_type canvas_item;

uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D blotches : repeat_enable, filter_linear_mipmap;
uniform float amount : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 centre = (SCREEN_UV - 0.5) * vec2(1.6, 1.0);
	float r = length(centre);
	float drops = texture(blotches, SCREEN_UV * vec2(1.5, 0.85) + vec2(0.0, TIME * 0.012)).r;
	drops = mix(drops, texture(blotches, SCREEN_UV * vec2(3.4, 1.9) - vec2(0.0, TIME * 0.02)).r, 0.35);
	// the clear spot in the middle grows while the effect fades
	float veil = smoothstep(0.10 + (1.0 - amount) * 0.75, 0.55 + (1.0 - amount) * 0.95, r + (drops - 0.5) * 0.55);
	veil = clamp(veil + amount * 0.35, 0.0, 1.0) * smoothstep(0.0, 0.25, amount);
	vec2 swim = vec2(sin(TIME * 1.7 + SCREEN_UV.y * 7.0), cos(TIME * 1.3 + SCREEN_UV.x * 6.0)) * 0.006 * amount;
	vec3 blurred = textureLod(screen, SCREEN_UV + swim, 1.5 + 3.2 * veil).rgb;
	vec3 tint = mix(vec3(0.20, 0.23, 0.07), vec3(0.05, 0.07, 0.02), drops);
	COLOR = vec4(mix(blurred, tint, veil * 0.78), smoothstep(0.0, 0.12, amount));
}
