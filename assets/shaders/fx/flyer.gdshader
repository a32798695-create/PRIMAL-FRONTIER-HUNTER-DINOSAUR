// Pterosaurs in the sky. INSTANCE_CUSTOM: phase of the wing beat, strength of the beat, lift of the tips while gliding, shade
shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_disabled;

#include "res://assets/shaders/environment/world.gdshaderinc"

varying vec3 skin;
varying float thin;

void vertex() {
	float out_there = UV.x;
	float side = sign(VERTEX.x);
	// the tip follows the arm a little later
	float beat = sin(INSTANCE_CUSTOM.x - out_there * 1.1) * INSTANCE_CUSTOM.y;
	float angle = (beat * 0.72 + INSTANCE_CUSTOM.z) * smoothstep(0.02, 0.35, out_there) + beat * 0.38 * smoothstep(0.35, 1.0, out_there);
	float c = cos(angle), s = sin(angle);
	float x = abs(VERTEX.x) - 0.12;
	if (x > 0.0) {
		VERTEX.y += x * s;
		VERTEX.x = side * (0.12 + x * mix(c, 1.0, 0.1));
		vec3 n = NORMAL;
		NORMAL = vec3(n.x * c - side * n.y * s, n.y * c + side * n.x * s, n.z);
	}
	VERTEX.y += -beat * 0.10 + UV.y * 0.02 * sin(TIME * 17.0 + VERTEX.z * 9.0) * out_there;
	skin = COLOR.rgb * COLOR.rgb * mix(0.75, 1.25, INSTANCE_CUSTOM.w);
	thin = UV.y;
}

void fragment() {
	ALBEDO = skin;
	ROUGHNESS = 0.8;
	// the sun shines through the skin of the wings
	BACKLIGHT = skin * vec3(1.3, 0.75, 0.5) * thin;
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
}
