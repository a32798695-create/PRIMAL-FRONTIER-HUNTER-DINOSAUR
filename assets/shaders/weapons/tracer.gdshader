// A line between two world points that always faces the camera and never gets thinner than about a pixel.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix, skip_vertex_transform, fog_disabled;

instance uniform vec3 from_point;
instance uniform vec3 to_point;
instance uniform vec4 tint : source_color = vec4(1.0, 0.95, 0.85, 0.3);
instance uniform float width = 0.02;
// 0 = crisp line, 1 = drifting vapour
instance uniform float softness = 0.0;
instance uniform float glow = 1.0;

void vertex() {
	vec3 a = (VIEW_MATRIX * vec4(from_point, 1.0)).xyz;
	vec3 b = (VIEW_MATRIX * vec4(to_point, 1.0)).xyz;
	// keep the near end in front of the camera, otherwise the ribbon folds over
	if (a.z > -0.05 && b.z < -0.05) {
		a = mix(a, b, clamp((a.z + 0.05) / (a.z - b.z), 0.0, 1.0));
	}
	vec3 p = mix(a, b, UV.y);
	vec3 side = normalize(cross(b - a, p) + vec3(0.00001, 0.0, 0.0));
	float w = max(width, -p.z * 0.0011);
	VERTEX = p + side * (UV.x - 0.5) * w;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float across = 1.0 - abs(UV.x - 0.5) * 2.0;
	float along = mix(smoothstep(0.0, 1.0, UV.y), 0.55 + 0.45 * sin(UV.y * 140.0) * sin(UV.y * 37.0), softness);
	ALBEDO = tint.rgb * glow;
	ALPHA = tint.a * smoothstep(0.0, mix(0.5, 1.0, softness), across) * along;
}
