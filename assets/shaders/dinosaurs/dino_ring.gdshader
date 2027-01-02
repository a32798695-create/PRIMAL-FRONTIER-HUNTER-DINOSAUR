// Ring of pressed air or dust that runs outwards; colour and strength per instance.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled, diffuse_lambert_wrap;

uniform sampler2D ring : source_color, filter_linear_mipmap, repeat_disable;
instance uniform vec4 tint : source_color = vec4(1.0);

void fragment() {
	ALBEDO = tint.rgb;
	ALPHA = texture(ring, UV).a * tint.a;
}
