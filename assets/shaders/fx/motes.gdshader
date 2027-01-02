// Dust, pollen and tiny insects in the air. They light up where the sun comes through the crowns: the same pattern as the light shafts.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/shaders/fx/air.gdshaderinc"

uniform sampler2D dot_map : source_color, filter_linear;
uniform sampler2D beam_map : repeat_enable, filter_linear;
uniform vec3 beam_u;
uniform vec3 beam_v;
uniform vec3 drift;
uniform float amount = 1.0;
uniform float menu_canopy = -1.0;

const vec3 BOX = vec3(13.0, 6.5, 13.0);

varying vec3 glow;

void vertex() {
	vec4 r = hash41(float(INSTANCE_ID) + 41.3);
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 ahead = -INV_VIEW_MATRIX[2].xyz;
	float t = TIME;
	vec3 p = r.xyz * BOX + drift * (0.6 + 0.8 * r.w);
	// slow own ways; one in eight is a midge that dances
	float midge = step(0.875, r.w);
	p += vec3(sin(t * (0.31 + r.x * 0.4) + r.y * 40.0), sin(t * (0.23 + r.z * 0.3) + r.x * 40.0) * 0.6, cos(t * (0.27 + r.y * 0.4) + r.z * 40.0)) * mix(0.35, 0.22, midge);
	p += midge * vec3(sin(t * 7.1 + r.x * 60.0), sin(t * 8.3 + r.y * 60.0), cos(t * 6.7 + r.z * 60.0)) * 0.045;
	p = wrap_box(p, eye + ahead * 4.0, BOX);
	vec3 to_eye = eye - p;
	float far = length(to_eye);
	float crowns = menu_canopy >= 0.0 ? menu_canopy : canopy_at(p.xz).r;
	vec2 at = vec2(dot(p, beam_u), dot(p, beam_v));
	vec2 gap = textureLod(beam_map, at, 0.0).rg;
	gap.g = textureLod(beam_map, at * 3.1 + vec2(0.0, 0.37), 0.0).g;
	float beam = mix(0.35, gap.r * (0.3 + 0.7 * gap.g), smoothstep(0.1, 0.4, crowns));
	// fluff scatters the light forward
	float against = dot(-to_eye / max(far, 0.01), sun_dir);
	float shine = beam * (0.20 + 1.9 * pow(max(against, 0.0), 5.0) + 0.35 * pow(max(-against, 0.0), 3.0));
	float pixel = 2.0 * far / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
	float want = mix(0.0022, 0.0060, r.x * r.x);
	float size = max(want, pixel * 1.1) * 2.0;
	shine *= min(want * want * 4.0 / (size * size) * 2.0, 1.0);
	shine *= smoothstep(0.25, 0.7, far) * (1.0 - smoothstep(4.2, 6.4, far)) * step(r.y, amount);
	vec3 q = p + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * size;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(shine > 0.002 ? q : eye - ahead * 5.0, 1.0);
	glow = sun_color * shine * 0.9 * (1.0 - night_factor);
}

void fragment() {
	ALBEDO = glow * textureLod(dot_map, UV, 0.0).a;
}
