#[vertex]
#version 450

layout(location = 0) out vec2 uv;

void main() {
	vec2 p = vec2(gl_VertexIndex == 1 ? 3.0 : -1.0, gl_VertexIndex == 2 ? 3.0 : -1.0);
	uv = p * 0.5 + 0.5;
	gl_Position = vec4(p, 0.0, 1.0);
}

#[fragment]
#version 450

layout(location = 0) in vec2 uv;
layout(location = 0) out vec4 color;

#include "post_common.glslinc"

layout(set = 0, binding = 1) uniform sampler2D depth_map;
layout(set = 0, binding = 2) uniform sampler2D occlusion_map;
layout(set = 0, binding = 3) uniform sampler2D shaft_map;

// Written with blending: picture * a + rgb
vec2 pick(sampler2D map, float z) {
	vec2 full = vec2(textureSize(map, 0));
	vec2 at = uv * full - 0.5;
	vec2 base = floor(at);
	vec2 f = at - base;
	vec2 sum = vec2(0.0);
	float total = 0.0;
	for (int i = 0; i < 4; i++) {
		vec2 o = vec2(float(i & 1), float(i >> 1));
		vec4 c = textureLod(map, (base + o + 0.5) / full, 0.0);
		vec2 share = mix(1.0 - f, f, o);
		float w = (share.x * share.y + 0.02) / (0.02 + 0.01 * z + abs(unpack_depth(c.ba) - z));
		sum += c.rg * w;
		total += w;
	}
	return sum / total;
}

void main() {
	float z = min(metres(textureLod(depth_map, uv, 0.0).r), DEPTH_REACH);
	float keep = 1.0;
	vec3 add = vec3(0.0);
	if (P.occlusion.y > 0.0 && z < 112.0) {
		vec2 o = pick(occlusion_map, z);
		keep = mix(0.18, 1.0, o.r) * mix(1.0, o.g, P.occlusion.w);
	}
	if (P.shafts.x > 0.0) {
		float s = pick(shaft_map, z).r * P.shafts.x;
		add = P.shaft_color.rgb * s / P.shaft_color.w;
		keep *= 1.0 - 0.35 * min(s, 1.0);
	}
	if (P.beam_u.w > 0.5) {
		vec2 o = pick(occlusion_map, z);
		float v = P.beam_u.w < 1.5 ? o.r : P.beam_u.w < 2.5 ? o.g : P.beam_u.w < 3.5 ? pick(shaft_map, z).r : z / 30.0;
		color = vec4(vec3(v) / P.shaft_color.w, 0.0);
		return;
	}
	vec2 c = uv * 2.0 - 1.0;
	keep *= 1.0 - P.misc.x * smoothstep(0.35, 1.9, dot(c, c));
	// breaks up bands in dark mist
	add += (grain(gl_FragCoord.xy + 17.0) - 0.5) / 1023.0;
	color = vec4(add, keep);
}
