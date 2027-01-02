// Feathers: bent cards with an alpha map, second surface of feathered animals. Instance uniforms match dino_skin.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, depth_draw_opaque;

uniform sampler2D sheet : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float sway = 0.012;

global uniform float wetness;
global uniform float wind_strength;

instance uniform float alpha_mix : hint_range(0.0, 1.0), instance_index(0) = 0.0;
instance uniform float albino_mix : hint_range(0.0, 1.0), instance_index(1) = 0.0;
instance uniform float tone : hint_range(-1.0, 1.0), instance_index(2) = 0.0;
instance uniform vec4 glow : instance_index(3) = vec4(0.0);
instance uniform float fade : hint_range(0.0, 1.0), instance_index(4) = 1.0;

void vertex() {
	float tip = 1.0 - UV.y;
	float s = sin(TIME * 5.3 + VERTEX.z * 23.0 + VERTEX.x * 17.0) + 0.5 * sin(TIME * 9.1 + VERTEX.y * 31.0);
	VERTEX += NORMAL * s * sway * tip * tip * (0.35 + wind_strength);
}

void fragment() {
	vec4 f = texture(sheet, UV);
	// Coverage stays the same when the sheet is minified.
	vec2 px = UV * vec2(textureSize(sheet, 0));
	float lod = 0.5 * log2(max(dot(dFdx(px), dFdx(px)), dot(dFdy(px), dFdy(px))) + 0.0001);
	float a = f.a * (1.0 + max(lod, 0.0) * 0.28);
	float ign = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))));
	if (a < 0.5 || ign > fade) {
		discard;
	}
	vec3 col = f.rgb;
	col = mix(col, pow(col, vec3(1.15)) * vec3(0.62, 0.58, 0.58), alpha_mix * 0.85);
	float lum = dot(col, vec3(0.3, 0.55, 0.15));
	col = mix(col, mix(vec3(0.62, 0.54, 0.48), vec3(0.92, 0.88, 0.83), clamp(pow(lum, 0.45) * 1.35, 0.0, 1.0)), albino_mix);
	col *= (1.0 + tone * 0.16) * mix(1.0, 0.72, wetness);
	ALBEDO = col;
	ROUGHNESS = mix(0.62, 0.34, wetness);
	SPECULAR = 0.35;
	NORMAL = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	BACKLIGHT = col * 0.55;
	EMISSION = glow.rgb * glow.a;
}
