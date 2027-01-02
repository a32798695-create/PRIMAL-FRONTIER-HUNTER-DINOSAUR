// Shared by rain, dust, leaves and insects. Every instance finds its own place in a box that travels with the camera, so nothing
// has to be moved by the CPU.
#include "res://assets/shaders/environment/world.gdshaderinc"

vec4 hash41(float n) {
	vec4 p = fract(vec4(n) * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	p += dot(p, p.wzxy + 33.33);
	return fract((p.xxyz + p.yzzw) * p.zywx);
}

// Repeats the point p in a box around the middle.
vec3 wrap_box(vec3 p, vec3 middle, vec3 box) {
	return mod(p - middle + box * 0.5, box) + middle - box * 0.5;
}

// Light of the sky for things without normal: day, dusk, night.
vec3 sky_glow() {
	vec3 day = vec3(0.50, 0.56, 0.62) * mix(1.0, 0.72, rain_intensity);
	return mix(day, vec3(0.020, 0.028, 0.045), night_factor) + sun_color * 0.04;
}
