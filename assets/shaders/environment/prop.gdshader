// Everything that people built: 16 materials in one array, so that a whole camp corner is one draw call.
// COLOR rgb tint, a baked shade; UV2.x layer, UV2.y glow (positive) or how far cloth moves (negative).
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;

#include "world.gdshaderinc"

uniform sampler2DArray props_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray props_shape : filter_linear_mipmap, repeat_enable;
uniform float lamps = 1.0;

const float PAPER = 11.0;
const float STEEL = 5.0;
const float CANVAS = 0.0;

varying flat float layer;
varying float glow;
varying vec4 tint;
varying vec2 canopy;
varying vec3 world;

void vertex() {
	layer = UV2.x;
	glow = max(UV2.y, 0.0);
	tint = COLOR;
	float loose = max(-UV2.y, 0.0);
	if (loose > 0.0) {
		float power = 0.05 + 0.22 * wind_strength + 0.25 * wind_gust;
		float phase = dot(VERTEX.xz, vec2(1.9, 1.3)) + VERTEX.y * 1.7;
		VERTEX += NORMAL * loose * power * (sin(TIME * 3.1 + phase) + 0.5 * sin(TIME * 7.3 + phase * 2.3));
		VERTEX.xz += wind_dir * loose * loose * power * 0.8;
	}
	world = VERTEX;
	canopy = canopy_at(VERTEX.xz);
}

void fragment() {
	vec4 b = texture(props_shape, vec3(UV, layer));
	vec3 color = texture(props_albedo, vec3(UV, layer)).rgb * tint.rgb;
	vec3 n = NORMAL;
	vec3 m;
	m.xy = b.rg * 2.0 - 1.0;
	m.z = sqrt(max(1.0 - dot(m.xy, m.xy), 0.05));
	n = normalize(TANGENT * m.x + BINORMAL * m.y + n * m.z);
	float up = (INV_VIEW_MATRIX * vec4(n, 0.0)).y;
	// dust and weather gather in large soft patches, dirt climbs up from the ground through the baked shade
	float patches = value_noise(world.xz * 1.1 + world.y * 0.9) * 0.6 + value_noise(world.xz * 0.37 - world.y * 0.5 + 9.0) * 0.4;
	color *= 0.80 + 0.40 * patches;
	float shade = tint.a;
	float wet = wetness * smoothstep(-0.2, 0.6, up) * smoothstep(0.25, 0.6, shade);
	bool metal = layer > STEEL - 0.5 && layer < STEEL + 0.5;
	ALBEDO = color * mix(0.70, 1.0, shade) * (1.0 - 0.35 * wet);
	NORMAL = n;
	METALLIC = metal ? 0.75 * (1.0 - b.b) + 0.25 : 0.0;
	ROUGHNESS = mix(b.b, 0.22, wet * 0.85);
	SPECULAR = 0.35;
	AO = shade * b.a * sky_access(canopy, 2.0);
	AO_LIGHT_AFFECT = 0.25;
	// canvas lets light through: warm tents in the evening, soft light inside by day
	if (layer < CANVAS + 0.5) {
		BACKLIGHT = color * 0.45 * (0.5 + 0.5 * shade);
	}
	EMISSION = color * glow * lamps * mix(0.35, 9.0, night_factor);
}
