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
layout(set = 0, binding = 2) uniform sampler2D beam_map;
layout(set = 0, binding = 3) uniform sampler2D canopy_map;

// Quarter resolution. Light that falls through gaps in the crowns and becomes visible in the forest air.
// The gaps are a pattern across the sun direction, so every beam stands still in the world.
void main() {
	float depth = metres(textureLod(depth_map, uv, 0.0).r);
	vec2 packed_depth = pack_depth(depth);
	vec3 ray = mat3(P.cam) * place(uv, 1.0);
	vec3 way = normalize(ray);
	vec3 eye = P.cam[3].xyz;
	vec3 sun = mat3(P.cam) * P.sun.xyz;
	float toward = dot(way, sun);
	// bright against the light, hardly there with the sun in the back
	float g = 0.66;
	float phase = 0.05 + 0.95 * (1.0 - g) * (1.0 - g) * (1.0 - g) / pow(1.0 + g * g - 2.0 * g * toward, 1.5);

	float reach = min(depth, P.shafts.z);
	int steps = int(P.shafts.y);
	float jitter = grain(gl_FragCoord.xy);
	// the crowns that shade this air stand a little further towards the sun
	vec2 crowns = sun.xz / max(sun.y, 0.28) * 7.0;
	float sum = 0.0;
	float last = 0.0;
	for (int i = 0; i < steps; i++) {
		float a = (float(i) + jitter) / float(steps);
		float t = reach * a * (0.35 + 0.65 * a);
		vec3 q = eye + ray * t;
		float cover = textureLod(canopy_map, (q.xz + crowns) / P.misc.w + 0.5, 0.0).r;
		vec2 at = vec2(dot(q, P.beam_u.xyz), dot(q, P.beam_v.xyz));
		// openings between crowns let bundles through, twigs cut them into single beams
		float bundle = textureLod(beam_map, at * 0.37 + 0.21, 0.0).g;
		float beam = textureLod(beam_map, at, 0.0).r * bundle;
		beam *= 0.35 + 0.65 * textureLod(beam_map, at * 2.7 + vec2(P.misc.y * 0.0013, 0.37), 0.0).g;
		float height = q.y - P.shafts.w;
		float air = smoothstep(0.12, 0.45, cover) * (1.0 - smoothstep(10.0, 28.0, height)) * exp(-0.018 * t);
		sum += beam * air * (t - last);
		last = t;
	}
	float shine = 1.0 - exp(-sum * 0.24);
	color = vec4(clamp(shine * phase, 0.0, 1.0), 0.0, packed_depth);
}
