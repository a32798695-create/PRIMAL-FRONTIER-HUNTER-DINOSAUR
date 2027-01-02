// The visible sky, drawn as a shell behind everything else.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;
#define CLOUD_DETAIL 2
#include "sky.gdshaderinc"

uniform sampler2D moon_map : source_color, filter_linear_mipmap, repeat_disable;
uniform float star_light = 0.0;
uniform float moon_light = 0.0;
uniform vec3 sun_disc = vec3(6.0, 5.0, 4.0);
uniform float clock = 0.0;
uniform float sky_turn = 0.0;

varying vec3 way;

float hash13(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

vec3 stars(vec3 d) {
	// the sky turns around a tilted pole
	float c = cos(sky_turn);
	float s = sin(sky_turn);
	d = vec3(d.x * c - d.y * s, d.x * s + d.y * c, d.z);
	vec3 sum = vec3(0.0);
	for (int i = 0; i < 2; i++) {
		float scale = i == 0 ? 46.0 : 105.0;
		vec3 p = d * scale;
		vec3 cell = floor(p);
		vec3 spot = vec3(hash13(cell), hash13(cell + 17.3), hash13(cell + 41.7));
		float there = step(i == 0 ? 0.93 : 0.90, hash13(cell + 7.7));
		vec3 off = fract(p) - 0.25 - 0.5 * spot;
		float mag = pow(hash13(cell + 3.1), 5.0);
		float size = (i == 0 ? 0.045 : 0.07) * (0.7 + mag);
		float glow = smoothstep(size, size * 0.15, length(off));
		float twinkle = 0.75 + 0.25 * sin(clock * (2.0 + 5.0 * spot.x) + spot.y * 40.0);
		vec3 tone = mix(vec3(1.0, 0.82, 0.62), vec3(0.72, 0.84, 1.0), spot.z);
		sum += tone * glow * there * (0.18 + 1.5 * mag) * twinkle;
	}
	// a faint band of distant stars
	float band = exp(-pow(dot(d, normalize(vec3(0.45, 0.25, 0.86))) * 3.2, 2.0));
	float dust = textureLod(cloud_map, d.xy * 0.55 + d.z * 0.21, 0.0).r;
	sum += vec3(0.10, 0.11, 0.15) * band * smoothstep(0.25, 0.95, dust) * 0.55;
	return sum;
}

void vertex() {
	way = VERTEX;
	vec3 eye = (MODEL_MATRIX * vec4(VERTEX, 0.0)).xyz;
	vec4 p = PROJECTION_MATRIX * vec4(mat3(VIEW_MATRIX) * eye, 1.0);
	POSITION = vec4(p.xy, p.w * 0.0000001, p.w);
}

void fragment() {
	vec3 d = normalize(way);
	vec3 up = normalize(vec3(d.x, max(d.y, 0.0005), d.z));
	vec3 c = clear_sky(up);
	float near_sun = dot(d, sun_way);
	float horizon = smoothstep(-0.01, 0.012, d.y);
	if (star_light > 0.01) {
		c += stars(d) * star_light * smoothstep(0.0, 0.22, d.y);
	}
	float disc = smoothstep(0.99990, 0.99996, near_sun);
	c += sun_disc * (disc + 0.05 * exp(-(1.0 - near_sun) * 900.0)) * horizon;
	if (moon_light > 0.01) {
		vec3 mx = normalize(cross(vec3(0.0, 1.0, 0.0), moon_way));
		vec3 my = cross(moon_way, mx);
		vec2 q = vec2(dot(d, mx), -dot(d, my)) / 0.021;
		float front = step(0.0, dot(d, moon_way));
		if (max(abs(q.x), abs(q.y)) < 1.0 && front > 0.5) {
			vec4 m = texture(moon_map, q * 0.5 + 0.5);
			c = mix(c, c * 0.3 + m.rgb * 1.7, m.a * moon_light);
		}
		c += vec3(0.35, 0.42, 0.6) * 0.16 * exp(-(1.0 - max(dot(d, moon_way), 0.0)) * 260.0) * moon_light;
	}
	vec4 k = clouds(d, 0.0);
	c = mix(c, k.rgb, k.a);
	c = mix(c, haze_color, haze_amount * exp(-max(d.y, 0.0) * 5.5));
	ALBEDO = max(c, vec3(0.0));
}
