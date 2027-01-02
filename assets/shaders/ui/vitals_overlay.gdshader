// Edge of the picture when the body is in trouble: pain, low health, water over the eyes, the last moment.
// Reads nothing from the screen, so it costs one blended pass and only while it is visible.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D grain_texture : filter_linear, repeat_enable;
uniform float hurt = 0.0;
uniform float low = 0.0;
uniform float water = 0.0;
uniform float dark = 0.0;
uniform float scent = 0.0;
uniform float aspect = 1.7777;

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * vec2(mix(1.0, aspect, 0.35), 1.0);
	float n = texture(grain_texture, UV * vec2(aspect, 1.0) * 0.9).r;
	float r = length(p) + (n - 0.5) * 0.16;
	float edge = smoothstep(0.72, 1.35, r);
	float beat = 0.72 + 0.28 * pow(abs(sin(TIME * 2.6)), 6.0);

	vec3 color = vec3(0.30, 0.055, 0.03);
	float a = edge * max(hurt * 0.66, low * 0.46 * beat);

	// Under water: blue-green depth from below, light ripples near the surface.
	float ripple = sin(UV.x * 26.0 + TIME * 1.3 + sin(UV.y * 17.0 - TIME) * 1.8) * 0.5 + 0.5;
	vec3 deep = mix(vec3(0.05, 0.20, 0.20), vec3(0.01, 0.06, 0.08), smoothstep(0.1, 1.0, UV.y));
	deep += vec3(0.10, 0.17, 0.15) * ripple * (1.0 - smoothstep(0.0, 0.45, UV.y));
	float wa = water * (0.42 + 0.40 * edge);
	color = mix(color, deep, wa / max(wa + a * (1.0 - wa), 0.0001));
	a = wa + a * (1.0 - wa);

	// Scent sense: cool rim, the middle stays clear.
	float sa = scent * smoothstep(0.55, 1.3, r) * 0.55;
	color = mix(color, vec3(0.03, 0.14, 0.13), sa / max(sa + a * (1.0 - sa), 0.0001));
	a = sa + a * (1.0 - sa);

	// Death closes the eyes from above and below.
	float lid = smoothstep(1.02 - dark * 1.05, 1.25 - dark * 1.05, abs(UV.y * 2.0 - 1.0) + 0.10 * (1.0 - abs(p.x)) * dark);
	float da = clamp(max(lid, dark * dark * 0.86), 0.0, 1.0) * step(0.001, dark);
	color = mix(color, vec3(0.012, 0.014, 0.012), da);
	a = max(a, da);
	COLOR = vec4(color, a);
}
