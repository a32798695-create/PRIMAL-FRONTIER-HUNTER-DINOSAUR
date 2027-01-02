// Draws nothing. See WorldFx: a material that reads the depth texture keeps the resolved depth available for the screen effects.
shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, fog_disabled;

uniform sampler2D depth_map : hint_depth_texture, filter_nearest;

void vertex() {
	POSITION = vec4(2.0, 2.0, 0.5, 1.0);
}

void fragment() {
	ALBEDO = vec3(textureLod(depth_map, SCREEN_UV, 0.0).r);
	ALPHA = 0.0;
}
