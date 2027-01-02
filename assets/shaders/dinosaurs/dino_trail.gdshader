// Wisps of scent above old footprints: soft, drifting billboards that shine through grass and leaves.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;

uniform float strength = 1.0;
uniform float reach = 70.0;

varying vec4 v_color;
varying float v_seed;

void vertex() {
	v_seed = INSTANCE_CUSTOM.x;
	v_color = COLOR;
	float t = TIME * 0.35 + v_seed * 17.0;
	float rise = fract(t) ;
	vec3 centre = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float size = length(MODEL_MATRIX[0].xyz);
	centre += vec3(sin(t * 2.1 + v_seed * 9.0) * 0.16, 0.12 + rise * 0.75, cos(t * 1.7 + v_seed * 5.0) * 0.16) * size;
	vec4 view = VIEW_MATRIX * vec4(centre, 1.0);
	view.xy += VERTEX.xy * size * (0.65 + 0.7 * rise);
	float far = 1.0 - smoothstep(reach * 0.5, reach, -view.z);
	v_color.a *= sin(rise * 3.14159) * far * smoothstep(0.6, 3.0, -view.z);
	POSITION = PROJECTION_MATRIX * view;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = dot(p, p);
	float curl = sin(p.x * 5.0 + TIME * 1.3 + v_seed * 20.0) * sin(p.y * 4.0 - TIME * 0.9 + v_seed * 11.0);
	float a = exp(-r * 3.4) * (0.75 + 0.35 * curl) * (1.0 - smoothstep(0.75, 1.0, r));
	ALBEDO = v_color.rgb * v_color.a * max(a, 0.0) * strength;
}
