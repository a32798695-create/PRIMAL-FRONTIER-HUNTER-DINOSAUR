// Unknown species: only the outline is visible, with a cold rim of light.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;

uniform vec3 body_color : source_color = vec3(0.012, 0.018, 0.016);
uniform vec3 rim_color : source_color = vec3(0.30, 0.52, 0.48);
uniform float rim_power = 2.6;
uniform float rim_strength = 0.85;

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), rim_power);
	// Light comes from above and behind, so the lower half stays dark.
	float up = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y * 0.5 + 0.55, 0.0, 1.0);
	ALBEDO = mix(body_color, rim_color, rim * up * rim_strength);
}
