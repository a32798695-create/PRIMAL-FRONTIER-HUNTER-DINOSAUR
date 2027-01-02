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

layout(set = 0, binding = 1) uniform sampler2D source;
layout(push_constant, std430) uniform Push {
	vec2 stride;
	vec2 spread; // x: tolerated difference in distance per metre
} push;

// One direction of a blur that stops at edges; rg is smoothed, ba keeps the distance.
void main() {
	vec4 mid = textureLod(source, uv, 0.0);
	float z = unpack_depth(mid.ba);
	float soft = 0.05 + push.spread.x * z;
	vec2 sum = mid.rg * 0.24;
	float total = 0.24;
	const float W[3] = float[](0.19, 0.12, 0.07);
	for (int i = 1; i <= 3; i++) {
		for (int s = -1; s <= 1; s += 2) {
			vec4 c = textureLod(source, uv + push.stride * float(i * s), 0.0);
			float w = W[i - 1] * max(1.0 - abs(unpack_depth(c.ba) - z) / soft, 0.0);
			sum += c.rg * w;
			total += w;
		}
	}
	color = vec4(sum / total, mid.ba);
}
