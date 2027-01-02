// Loose rock, cliffs, cave vaults and boulders: grey or red stone projected from three sides, moss and litter where it lies flat.
// COLOR: r baked shade, g how much grows on it, b 0 grey 1 red, a daylight (0 deep in a cave).
render_mode world_vertex_coords, cull_back, diffuse_lambert, specular_schlick_ggx;

#include "ground.gdshaderinc"

varying vec3 rock_normal;
varying vec4 paint;
varying vec2 canopy;

void vertex() {
	world = VERTEX;
	rock_normal = NORMAL;
	paint = COLOR;
	canopy = canopy_at(VERTEX.xz);
	eye_distance = distance(VERTEX, MAIN_CAM_INV_VIEW_MATRIX[3].xyz);
}

void fragment() {
	vec3 n = normalize(rock_normal);
	float patches = value_noise(world.xz * 0.83 + world.y * 0.61);
	float far = clamp(smoothstep(5.0, 42.0, eye_distance), 0.0, 1.0);
	vec4 a;
	vec3 bend;
	float rough;
	sample_rock(paint.b > 0.5 ? 10.0 : 9.0, n, far, a, bend, rough);
	vec3 color = a.rgb * (0.78 + 0.44 * value_noise(world.zx * 0.31 + world.y * 0.27));
	float shade = mix(0.55, 1.0, smoothstep(0.0, 0.45, a.a));
	// what grows or gathers on ledges
	float level = n.y + bend.y * 0.25 + (patches - 0.5) * 0.55 + (0.5 - a.a) * 0.35;
	float grown = smoothstep(0.52, 0.86, level) * clamp(paint.g * 1.3, 0.0, 1.0) * mix(1.0, 0.35, step(0.5, paint.b));
	if (grown > 0.01) {
		vec4 m;
		vec3 mb;
		vec2 uv = world.xz / GROUND_TILE;
		sample_ground(paint.b > 0.5 ? 3.0 : 1.0, uv, (world.xz * TURN) * (FAR_TILE / GROUND_TILE), far, m, mb);
		color = mix(color, m.rgb, grown);
		vec2 f = mb.xy * 2.0 - 1.0;
		bend = mix(bend, vec3(f.x, 0.0, f.y), grown);
		rough = mix(rough, mb.b, grown);
	}
	// green film on damp shaded walls
	float film = smoothstep(0.55, 0.9, value_noise(world.xz * 0.47 + vec2(world.y * 0.9, 3.0))) * paint.g * (1.0 - 0.7 * paint.b) * 0.45;
	color = mix(color, color * vec3(0.72, 0.86, 0.42), film);
	float wet = wetness * mix(1.0, 0.7, canopy.r) * paint.a * smoothstep(-0.3, 0.4, n.y);
	ALBEDO = color * (1.0 - 0.38 * wet);
	ROUGHNESS = mix(rough, 0.28, wet * 0.8);
	SPECULAR = 0.3;
	vec3 nrm = normalize(n + bend * 1.2);
	NORMAL = normalize((VIEW_MATRIX * vec4(nrm, 0.0)).xyz);
	AO = paint.r * shade * mix(0.05, sky_access(canopy, 1.0), paint.a);
	AO_LIGHT_AFFECT = 0.15;
}
