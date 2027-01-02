// Ground disc of the 3D show case: receives light and shadow and dissolves into the background. A ring with
// five-degree marks turns with the exhibit.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley, specular_disabled;

uniform vec3 ground_color : source_color = vec3(0.105, 0.115, 0.085);
uniform vec3 ring_color : source_color = vec3(0.88, 0.63, 0.29);
uniform float ring_radius = 0.66;
uniform float ring_strength = 0.55;
uniform sampler2D noise_map : source_color, repeat_enable, filter_linear_mipmap;

varying vec2 disc;

void vertex() {
	disc = UV * 2.0 - 1.0;
}

void fragment() {
	float r = length(disc);
	float soft = smoothstep(1.0, 0.25, r);
	float grit = texture(noise_map, disc * 2.3).a;
	ALBEDO = ground_color * (0.55 + grit * 0.9);
	ROUGHNESS = 0.95;
	float px = fwidth(r);
	float ring = smoothstep(px * 1.5, 0.0, abs(r - ring_radius) - 0.0016);
	float angle = atan(disc.y, disc.x) / TAU * 72.0;
	float mark = smoothstep(0.46, 0.5, abs(fract(angle) - 0.5)) * step(ring_radius + 0.008, r);
	float big = step(0.5, 1.0 - step(0.08, abs(fract(angle / 6.0 + 0.5) - 0.5)));
	mark *= step(r, ring_radius + mix(0.022, 0.045, big));
	float line = max(ring, mark * 0.8) * ring_strength;
	EMISSION = ring_color * line;
	ALPHA = clamp(soft * 0.92 + line, 0.0, 1.0);
}
