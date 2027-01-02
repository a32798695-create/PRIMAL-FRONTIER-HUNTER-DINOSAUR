// Round map that turns with the player. Without a map texture it shows drawn contour lines.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D map_texture : filter_linear_mipmap, repeat_disable, source_color;
uniform sampler2D topo_texture : filter_linear_mipmap, repeat_enable;
uniform bool has_map = false;
// World rectangle covered by the texture: x, z, width, depth in metres.
uniform vec4 world_rect = vec4(-1024.0, -1024.0, 2048.0, 2048.0);
uniform vec2 center = vec2(0.0);
uniform float angle = 0.0;
// Metres from the middle to the rim.
uniform float range_m = 120.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float aa = fwidth(r);
	float s = sin(angle);
	float c = cos(angle);
	vec2 world = center + vec2(p.x * c - p.y * s, p.x * s + p.y * c) * range_m;
	vec3 color = vec3(0.050, 0.070, 0.060);
	if (has_map) {
		vec2 uv = (world - world_rect.xy) / world_rect.zw;
		vec3 t = texture(map_texture, uv).rgb;
		float inside = step(0.0, uv.x) * step(uv.x, 1.0) * step(0.0, uv.y) * step(uv.y, 1.0);
		color = mix(color, t * 0.92, inside);
	} else {
		color += vec3(0.20, 0.22, 0.17) * texture(topo_texture, world / 260.0).a;
	}
	color *= 1.0 - 0.45 * smoothstep(0.55, 1.0, r);
	COLOR = vec4(color, (1.0 - smoothstep(1.0 - aa * 1.5, 1.0, r)) * 0.94);
}
