// Figure from a transparent 3D view in front of the painted forest: sinks into the dark undergrowth at the bottom and takes some
// of the warm haze. The view delivers premultiplied colours.
shader_type canvas_item;
render_mode blend_premul_alpha, unshaded;

uniform vec4 ground : source_color = vec4(0.016, 0.022, 0.018, 1.0);
uniform vec4 haze : source_color = vec4(0.42, 0.30, 0.14, 1.0);
uniform float haze_amount = 0.05;
uniform float sink_from = 0.58;
uniform float fade = 1.0;

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	c.rgb = mix(c.rgb, haze.rgb * c.a, haze_amount);
	c.rgb = mix(c.rgb, ground.rgb * c.a, smoothstep(sink_from, 1.0, UV.y) * 0.88);
	COLOR = c * fade;
}
