// Hide of all dinosaurs. One surface per animal; the variants (alpha, albino) and individual tones are instance uniforms,
// so a whole herd shares one material.
// ORM map: R occlusion, G roughness, B healed scars (visible on the alpha variant only). Very smooth texels are eyes.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap, repeat_disable;
uniform sampler2D detail_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform float detail_tiling = 22.0;
uniform float detail_strength : hint_range(0.0, 1.0) = 0.45;
uniform float normal_strength : hint_range(0.0, 2.0) = 1.0;
uniform float rim_dust : hint_range(0.0, 1.0) = 0.22;
uniform vec3 rim_color : source_color = vec3(0.62, 0.54, 0.43);

global uniform float wetness;

instance uniform float alpha_mix : hint_range(0.0, 1.0), instance_index(0) = 0.0;
instance uniform float albino_mix : hint_range(0.0, 1.0), instance_index(1) = 0.0;
instance uniform float tone : hint_range(-1.0, 1.0), instance_index(2) = 0.0;
instance uniform vec4 glow : instance_index(3) = vec4(0.0);

varying float v_distance;

void vertex() {
	v_distance = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
#ifdef DINO_FADE
	// Interleaved gradient noise: a soft appearance without sorting problems.
	float ign = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))));
	if (ign > fade) {
		discard;
	}
#endif
	vec3 col = texture(albedo_tex, UV).rgb;
	vec3 orm = texture(orm_tex, UV).rgb;
	vec3 nm = texture(normal_tex, UV).xyz;
	float eye = 1.0 - smoothstep(0.09, 0.16, orm.g);

	float near = 1.0 - smoothstep(5.0, 16.0, v_distance);
	if (near > 0.0) {
		vec2 d = texture(detail_tex, UV * detail_tiling).xy - 0.5;
		nm.xy += d * (detail_strength * near * (1.0 - eye));
		col *= 1.0 + (d.x + d.y) * 0.35 * near * (1.0 - eye);
	}

	// Alpha animals: darker, richer, with pale scars.
	float scar = orm.b * alpha_mix;
	vec3 dark = pow(col, vec3(1.18)) * vec3(0.66, 0.60, 0.58);
	col = mix(col, dark, alpha_mix * 0.85 * (1.0 - eye));
	col = mix(col, vec3(0.44, 0.30, 0.25), scar * 0.72);
	// Albinos keep the pattern as a faint warm shadow; their eyes are red.
	float lum = dot(col, vec3(0.3, 0.55, 0.15));
	vec3 pale = mix(vec3(0.60, 0.50, 0.44), vec3(0.90, 0.85, 0.79), clamp(pow(lum, 0.45) * 1.35, 0.0, 1.0));
	vec3 red_eye = vec3(0.62, 0.10, 0.07) * (0.25 + lum * 3.0);
	col = mix(col, mix(pale, red_eye, eye), albino_mix);
	col *= 1.0 + tone * 0.16;

	float rough = mix(orm.g, orm.g * 0.62, scar);
	float up = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0);
	float wet = wetness * (0.55 + 0.45 * up) * (1.0 - eye);
	col *= 1.0 - 0.34 * wet;
	rough = mix(rough, 0.24, wet * 0.8);

	float facing = clamp(dot(normalize(VIEW), NORMAL), 0.0, 1.0);
	float rim = pow(1.0 - facing, 3.0) * rim_dust * (1.0 - wet) * (1.0 - eye) * orm.r;
	ALBEDO = mix(col, rim_color * (0.35 + col), rim);
	NORMAL_MAP = nm;
	NORMAL_MAP_DEPTH = normal_strength;
	ROUGHNESS = rough;
	// Reflections fade in hollows, otherwise the sky would shine inside the mouth.
	SPECULAR = mix(0.36, 0.62, max(eye, wet)) * smoothstep(0.05, 0.75, orm.r);
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.35;
	EMISSION = glow.rgb * glow.a * (0.25 + 0.75 * pow(1.0 - facing, 2.0));
}
