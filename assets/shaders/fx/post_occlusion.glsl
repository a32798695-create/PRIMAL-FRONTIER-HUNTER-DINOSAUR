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

// Half resolution. r: open sky share (1 = no occlusion), g: contact shadow (1 = lit), ba: distance
float depth_at(vec2 at) {
	return metres(textureLod(depth_map, at, 0.0).r);
}

vec3 normal_at(vec2 at, vec3 p, float z) {
	// the nearer neighbour on each side belongs to the same surface
	vec2 e = P.size.zw;
	float l = depth_at(at - vec2(e.x, 0.0));
	float r = depth_at(at + vec2(e.x, 0.0));
	float u = depth_at(at - vec2(0.0, e.y));
	float d = depth_at(at + vec2(0.0, e.y));
	vec3 dx = abs(r - z) < abs(l - z) ? place(at + vec2(e.x, 0.0), r) - p : p - place(at - vec2(e.x, 0.0), l);
	vec3 dy = abs(u - z) < abs(d - z) ? place(at - vec2(0.0, e.y), u) - p : p - place(at + vec2(0.0, e.y), d);
	return normalize(cross(dx, dy));
}

void main() {
	float z = depth_at(uv);
	vec2 packed_depth = pack_depth(z);
	// near things are hands and weapon, far things lie in the mist
	float near_far = smoothstep(0.55, 1.1, z) * (1.0 - smoothstep(55.0, 110.0, z));
	if (near_far <= 0.0) {
		color = vec4(1.0, 1.0, packed_depth);
		return;
	}
	vec3 p = place(uv, z);
	vec3 n = normal_at(uv, p, z);
	float noise = grain(gl_FragCoord.xy);
	float aspect = P.size.y * P.size.z;

	float radius = P.occlusion.x * (1.0 + z * 0.018);
	float on_screen = min(radius / (2.0 * P.lens.y * z), 0.17);
	int taps = int(P.occlusion.z);
	float bias = 0.012 + 0.0022 * z;
	float sum = 0.0;
	for (int i = 0; i < taps; i++) {
		float a = (float(i) + 0.35 + 0.5 * noise) / float(taps);
		float turn = (a * 5.0 + noise) * 6.2831853;
		vec2 at = uv + vec2(cos(turn) * aspect, sin(turn)) * (on_screen * a * sqrt(a));
		vec3 v = place(at, depth_at(at)) - p;
		float vv = dot(v, v);
		float fall = max(1.0 - vv / (radius * radius), 0.0);
		sum += fall * fall * max((dot(v, n) - bias) / sqrt(vv + 0.0004), 0.0);
	}
	float open = clamp(1.0 - sum * P.occlusion.y * 2.1 / float(taps), 0.0, 1.0);

	float lit = 1.0;
	if (P.occlusion.w > 0.0 && P.sun.w > 0.0 && z < 48.0) {
		float facing = dot(n, P.sun.xyz);
		if (facing > 0.04) {
			float reach = 0.16 + 0.028 * z;
			vec3 from = p + n * (0.006 + 0.0016 * z);
			const int STEPS = 9;
			for (int i = 0; i < STEPS; i++) {
				float t = (float(i) + 0.3 + 0.7 * noise) / float(STEPS);
				vec3 q = from + P.sun.xyz * (reach * t);
				vec2 at = vec2(q.x, -q.y) / (-q.z * P.lens.xy) * 0.5 + 0.5;
				float behind = -q.z - depth_at(at);
				if (behind > 0.006 + 0.0022 * z && behind < reach * 0.9 + 0.05) {
					lit = smoothstep(0.55, 1.0, t);
					break;
				}
			}
			lit = mix(1.0, lit, smoothstep(0.04, 0.22, facing) * (1.0 - smoothstep(30.0, 48.0, z)));
		}
	}
	color = vec4(mix(1.0, open, near_far), mix(1.0, lit, near_far), packed_depth);
}
