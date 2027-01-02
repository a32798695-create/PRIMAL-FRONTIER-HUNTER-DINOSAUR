// A bolt: white core, violet-blue glow around it. UV.x across, UV.y from cloud to ground, COLOR.a strength of the branch.
shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform float power = 1.0;

void fragment() {
	float x = abs(UV.x * 2.0 - 1.0);
	float core = smoothstep(0.16, 0.03, x);
	float glow = pow(1.0 - x, 3.0);
	ALBEDO = (vec3(2.0) * core + vec3(0.55, 0.62, 1.5) * glow * 0.55) * power * COLOR.a;
	ALPHA = clamp((core + glow) * power * COLOR.a, 0.0, 1.0);
}
