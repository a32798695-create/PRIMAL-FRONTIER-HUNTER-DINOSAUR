// Black surroundings of a scope (one circle) or binoculars (two circles that overlap), with soft edge, slight colour
// fringe at the rim and a hint of dust on the glass.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D grain_texture : filter_linear, repeat_enable;
uniform float aspect = 1.7777;
// Radius and distance of the circles from the middle, in screen heights.
uniform float radius = 0.44;
uniform float offset = 0.0;
// 0 closed .. 1 in place. The eye finds the picture when the optics come up.
uniform float settle = 1.0;
uniform vec2 sway = vec2(0.0);

void fragment() {
	vec2 p = (UV - 0.5) * vec2(aspect, 1.0) - sway * (1.0 - settle * 0.7);
	float d = min(length(p - vec2(offset, 0.0)), length(p + vec2(offset, 0.0)));
	float r = radius * mix(0.72, 1.0, settle);
	float soft = mix(0.16, 0.022, settle);
	float outside = smoothstep(r - soft, r + 0.004, d);
	float shade = smoothstep(r * 0.55, r, d) * 0.42;
	float fringe = smoothstep(r - 0.030, r - 0.010, d) * (1.0 - outside);
	float dust = smoothstep(0.78, 0.95, texture(grain_texture, UV * vec2(aspect, 1.0) * 0.42).r) * 0.06 * (1.0 - outside);
	vec3 color = vec3(0.006, 0.007, 0.006) + vec3(0.05, 0.09, 0.11) * fringe + vec3(0.6, 0.58, 0.5) * dust;
	float a = max(max(outside, shade), dust);
	COLOR = vec4(color, a * smoothstep(0.0, 0.25, settle));
}
