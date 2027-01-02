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
layout(set = 0, binding = 2) uniform sampler2D picture;

// Half resolution: blur along the way each pixel took since the last frame. a = how much of it is shown.
void main() {
	float z = metres(textureLod(depth_map, uv, 0.0).r);
	vec4 was = P.before * vec4(place(uv, z), 1.0);
	vec2 old = vec2(was.x, -was.y) / max(was.w, 0.0001) * 0.5 + 0.5;
	vec2 way = (uv - old) * P.misc.z;
	float len = length(way * P.size.xy);
	float limit = 0.035 * P.size.x;
	way *= min(1.0, limit / max(len, 0.0001));
	len = min(len, limit);
	// hands and weapon move with the camera
	float amount = smoothstep(1.5, 5.0, len) * smoothstep(0.9, 1.6, z);
	if (amount <= 0.0) {
		color = vec4(0.0);
		return;
	}
	float noise = grain(gl_FragCoord.xy) - 0.5;
	vec3 sum = vec3(0.0);
	const int TAPS = 7;
	for (int i = 0; i < TAPS; i++) {
		float a = (float(i) + 0.5 + noise) / float(TAPS) - 0.5;
		sum += textureLod(picture, uv - way * a, 0.0).rgb;
	}
	color = vec4(sum / float(TAPS), amount);
}
