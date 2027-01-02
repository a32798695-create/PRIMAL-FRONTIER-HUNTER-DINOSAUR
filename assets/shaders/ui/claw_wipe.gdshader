// Three ragged slashes tear the curtain open. progress 0..1 cuts, widen 0..1 opens the cuts until nothing is left.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D grain_texture : filter_linear, repeat_enable;
uniform float aspect = 1.7777;
uniform float progress = 0.0;
uniform float widen = 0.0;
uniform vec4 curtain : source_color = vec4(0.012, 0.012, 0.010, 1.0);
uniform vec4 glow : source_color = vec4(1.0, 0.48, 0.12, 1.0);

void fragment() {
	vec2 p = (UV - 0.5) * vec2(aspect, 1.0);
	// Along (s) and across (d) the direction of the blow.
	vec2 dir = normalize(vec2(-0.62, 1.0));
	float s = dot(p, dir) + 0.5;
	float d0 = dot(p, vec2(dir.y, -dir.x));
	float cut = 1e3;
	for (int i = 0; i < 3; i++) {
		float fi = float(i) - 1.0;
		float bend = 0.10 * sin(s * 2.4 + fi) * (1.0 + 0.3 * fi);
		float n = texture(grain_texture, vec2(s * 0.55 + fi * 0.37, 0.13 * fi + 0.4)).r - 0.5;
		float fine = texture(grain_texture, vec2(s * 2.6, 0.31 + fi * 0.2)).r - 0.5;
		float d = abs(d0 + fi * 0.27 - bend + n * 0.035) ;
		float reach = progress * 1.9 - 0.10 * abs(fi);
		float body = clamp((reach - (s + 0.35)) * 5.0, 0.0, 1.0) * smoothstep(-0.45, -0.05, s + 0.10 * fi);
		float half_width = (0.030 + 0.020 * (1.0 - abs(fi))) * body + widen * widen * 0.9 * body;
		half_width += fine * 0.014 * body;
		cut = min(cut, d - half_width + (1.0 - body) * 0.2);
	}
	float open = 1.0 - smoothstep(-0.002, 0.002, cut);
	float hot = exp(-max(cut, 0.0) * 46.0) * (1.0 - widen) * step(0.001, progress);
	vec3 color = curtain.rgb + glow.rgb * hot * 1.1;
	COLOR = vec4(color, (1.0 - open) * curtain.a);
}
