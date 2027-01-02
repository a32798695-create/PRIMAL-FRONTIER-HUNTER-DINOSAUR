// Misty forest made of five painted silhouettes with fog between them. One pass over the screen; used by the loading
// screen, the unlocking sequence and as the menu background while no 3D scene is available.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D layer_0 : repeat_enable, filter_linear_mipmap;
uniform sampler2D layer_1 : repeat_enable, filter_linear_mipmap;
uniform sampler2D layer_2 : repeat_enable, filter_linear_mipmap;
uniform sampler2D layer_3 : repeat_enable, filter_linear_mipmap;
uniform sampler2D layer_4 : repeat_enable, filter_linear_mipmap;
uniform sampler2D mist_map : repeat_enable, filter_linear_mipmap;

uniform vec3 sky_top : source_color = vec3(0.16, 0.22, 0.22);
uniform vec3 sky_low : source_color = vec3(0.62, 0.55, 0.42);
uniform vec3 glow_color : source_color = vec3(1.0, 0.74, 0.40);
uniform vec3 mist_color : source_color = vec3(0.56, 0.54, 0.45);
uniform vec3 near_color : source_color = vec3(0.012, 0.018, 0.016);
// Where the light stands behind the trees, in screen units.
uniform vec2 glow_position = vec2(0.64, 0.50);
uniform float glow_strength : hint_range(0.0, 2.0) = 1.0;
uniform float ray_strength : hint_range(0.0, 1.0) = 0.5;
uniform float mist_strength : hint_range(0.0, 1.0) = 0.6;
uniform float brightness : hint_range(0.0, 2.0) = 1.0;
// Camera offset (-1..1) and distance walked sideways in screen widths.
uniform vec2 parallax = vec2(0.0);
uniform float travel = 0.0;
// Width / height of the rectangle.
uniform float aspect = 1.777;
uniform float zoom = 1.0;

float fog(vec2 p, float speed, float seed) {
	return texture(mist_map, p + vec2(TIME * speed, seed)).a;
}

vec3 stack(vec3 behind, sampler2D map, vec2 uv, float depth, float glow) {
	float shift = mix(0.006, 0.055, depth * depth);
	float scale = mix(1.0, 1.12, depth) * zoom;
	vec2 p = (uv - vec2(0.5, 0.72)) / scale;
	p.x = p.x * aspect * 0.5;
	p += vec2(0.5, 0.72) + vec2(parallax.x * shift + travel * mix(0.05, 1.0, depth), parallax.y * shift * 0.35);
	p.y = clamp(p.y, 0.002, 0.998);
	float a = texture(map, p).r;
	vec3 color = mix(mist_color * 0.74, near_color, pow(depth, 0.62));
	// Light wraps around trunks that stand before the glow.
	color += glow_color * glow * mix(0.30, 0.015, depth);
	float bank = fog(vec2(uv.x * aspect * 0.32 + parallax.x * shift * 2.0 + travel * depth * 0.5, uv.y * 0.55), mix(0.004, 0.011, depth), depth * 0.37);
	float low = smoothstep(0.30, 0.86, uv.y);
	float amount = clamp(bank * 1.35 * low * mix(1.0, 0.10, depth) * mist_strength * 1.5, 0.0, 0.92);
	color = mix(color, mist_color + glow_color * glow * 0.45, amount);
	return mix(behind, color, a);
}

void fragment() {
	vec2 uv = UV;
	vec2 to_glow = (uv - glow_position - parallax * 0.008) * vec2(aspect, 1.15);
	float r = length(to_glow);
	float glow = exp(-r * r * 3.2) * glow_strength;
	vec3 color = mix(sky_top, sky_low, smoothstep(0.0, 0.85, uv.y));
	color += glow_color * (glow * 0.62 + exp(-r * r * 26.0) * 0.55 * glow_strength);
	color *= 0.86 + 0.28 * fog(uv * vec2(aspect * 0.4, 0.5), 0.003, 0.7);
	color = stack(color, layer_0, uv, 0.0, glow);
	color = stack(color, layer_1, uv, 0.28, glow);
	color = stack(color, layer_2, uv, 0.55, glow);
	// Shafts of light fan out from the glow and are cut by the nearest trunks.
	float angle = atan(to_glow.y, to_glow.x);
	float shaft = texture(mist_map, vec2(angle * 0.9, TIME * 0.006)).a * texture(mist_map, vec2(angle * 2.3 + 0.4, 0.3 - TIME * 0.008)).a;
	color += glow_color * shaft * ray_strength * smoothstep(1.25, 0.12, r) * glow_strength * 0.75;
	color = stack(color, layer_3, uv, 0.80, glow);
	color = stack(color, layer_4, uv, 1.0, glow);
	float vignette = 1.0 - 0.38 * dot((uv - 0.5) * vec2(1.0, 1.1), (uv - 0.5) * vec2(1.0, 1.1)) * 2.2;
	color *= brightness * vignette;
	// Half a step of noise hides banding in the dark gradients.
	float n = fract(sin(dot(FRAGCOORD.xy, vec2(12.9898, 78.233))) * 43758.5453);
	COLOR = vec4(color + (n - 0.5) / 255.0, 1.0);
}
