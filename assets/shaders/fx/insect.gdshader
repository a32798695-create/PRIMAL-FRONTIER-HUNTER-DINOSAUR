// Lacewings as large as butterflies, and dragonflies. INSTANCE_CUSTOM: wing angle, cell of the wing sheet, size, shade
shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;

#include "res://assets/shaders/environment/world.gdshaderinc"

uniform sampler2D wings : source_color, filter_linear_mipmap;

varying flat float cell;
varying flat float shade;
varying float is_wing;

void vertex() {
	is_wing = COLOR.g;
	if (COLOR.g > 0.5) {
		float side = sign(COLOR.r - 0.5);
		float a = INSTANCE_CUSTOM.x;
		float x = abs(VERTEX.x);
		VERTEX = vec3(side * x * cos(a), VERTEX.y + x * sin(a), VERTEX.z);
		NORMAL = vec3(-side * sin(a), cos(a), 0.0);
	}
	VERTEX *= INSTANCE_CUSTOM.z;
	cell = INSTANCE_CUSTOM.y;
	shade = INSTANCE_CUSTOM.w;
}

void fragment() {
	if (is_wing > 0.5) {
		vec2 at = (UV * 0.97 + 0.015 + vec2(mod(cell, 2.0), floor(cell * 0.5 + 0.01))) * 0.5;
		vec4 c = texture(wings, at);
		ALBEDO = c.rgb * shade;
		ALPHA = c.a;
		BACKLIGHT = c.rgb * 0.6;
		ROUGHNESS = cell > 2.5 ? 0.25 : 0.8;
	} else {
		ALBEDO = (cell > 2.5 ? vec3(0.05, 0.16, 0.14) : vec3(0.07, 0.05, 0.035)) * shade;
		ALPHA = 1.0;
		ROUGHNESS = cell > 2.5 ? 0.3 : 0.7;
	}
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
}
