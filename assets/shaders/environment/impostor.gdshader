// Far trees: one quad per tree that shows a photograph from the nearest of 8 sides and 2 heights, lit with its own normals.
// The same quads cast all tree shadows: in a shadow pass they turn towards the light and show the side that the light sees.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, world_vertex_coords;

#include "world.gdshaderinc"

uniform sampler2DArray impostor_albedo : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2DArray impostor_normal : filter_linear_mipmap, repeat_disable;
// per plant: reach of the crown, middle height, height of the whole tree; picture place in the atlas; layer, metres where the mesh takes over
uniform vec4 tree_size[40];
uniform vec4 tree_rect[40];
uniform vec4 tree_range[40];
uniform float shadow_distance = 130.0;
uniform float view_distance = 1000.0;
uniform float mesh_shadow = 0.0;     // share of the near range in which meshes cast the shadows themselves

const float LOW = 0.1047;            // elevation of the two rows of pictures
const float HIGH = 0.6283;

varying flat vec4 frames;            // two neighbouring sides, weight of the second, weight of the high row
varying flat vec4 place;
varying flat vec3 picture;           // layer, mip level, appearing
varying flat vec3 tint;
varying flat vec3 front;
varying vec3 reach;                  // share of sky, sunlight that neighbours let through, height over the foot
varying vec2 at;

void vertex() {
	int v = int(INSTANCE_CUSTOM.x + 0.5);
	vec4 size = tree_size[v];
	vec4 range = tree_range[v];
	vec3 foot = MODEL_MATRIX[3].xyz;
	float s = length(MODEL_MATRIX[1].xyz);
	float turn = atan(-MODEL_MATRIX[0].z, MODEL_MATRIX[0].x);
	vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	vec3 middle = foot + vec3(0.0, size.y * s, 0.0);
	float d = distance(foot, eye);
	bool light_pass = PROJECTION_MATRIX[3][3] > 0.5;
	vec3 way = light_pass ? INV_VIEW_MATRIX[2].xyz : normalize(INV_VIEW_MATRIX[3].xyz - middle);
	float appear = smoothstep(range.y, range.z, d) * (1.0 - smoothstep(range.w * 0.9, range.w, d));
	if (light_pass) {
		appear = smoothstep(range.y * mesh_shadow * 0.8, range.y * mesh_shadow, d + 0.01);
	}
	float rise = clamp(asin(clamp(way.y, -1.0, 1.0)), LOW, light_pass ? 1.2 : HIGH);
	vec2 flat_way = normalize(way.xz + vec2(1e-5, 0.0));
	float side = fract((atan(flat_way.y, flat_way.x) + turn) / TAU) * 8.0;
	frames = vec4(mod(floor(side), 8.0), mod(floor(side) + 1.0, 8.0), smoothstep(0.25, 0.75, fract(side)), smoothstep(0.3, 0.7, (rise - LOW) / (HIGH - LOW)));
	front = vec3(flat_way.x, 0.0, flat_way.y);
	vec3 right = vec3(flat_way.y, 0.0, -flat_way.x);
	vec3 up = vec3(0.0, cos(rise), 0.0) - front * sin(rise);
	float tall = (size.z * cos(rise) + 2.0 * size.x * sin(rise)) * 0.5;
	vec2 corner = UV * 2.0 - 1.0;
	at = vec2(UV.x, 1.0 - UV.y);
	place = tree_rect[v];
	// pixels of the picture per pixel of the screen decide the mip level
	float meter = PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y * 0.5 / (light_pass ? 1.0 : max(distance(INV_VIEW_MATRIX[3].xyz, middle), 1.0));
	picture = vec3(range.x, clamp(log2(place.w * 2048.0 / (2.0 * tall * s * meter)) - 0.35, 0.0, 4.5), appear);
	vec3 p = middle + (right * corner.x * size.x + up * corner.y * tall) * s;
	// stand a little behind the axis, so that the lit side of the crown stays lit
	p -= light_pass ? way * size.x * s * 0.35 : vec3(0.0);
	float h = max(p.y - foot.y, 0.0);
	float gust = 0.5 + 0.5 * sin(dot(foot.xz, wind_dir) * 0.045 - TIME * 0.9);
	p.xz += wind_dir * h * h / (h + 24.0) * 0.020 * (wind_strength * (0.45 + 0.9 * gust) + wind_gust * gust) * (0.65 + 0.35 * sin(TIME * 0.75 + foot.x * 0.3 + foot.z * 0.23));
	if (appear <= 0.0) {
		p = vec3(0.0, -1000.0, 0.0);
	}
	VERTEX = p;
	NORMAL = front;
	float luck = hash12(floor(foot.xz * 8.0));
	float region = value_noise(foot.xz * 0.013) - 0.5;
	float t = (luck - 0.5) * 0.55 + region * 0.7;
	tint = vec3(1.0 + 0.42 * t, 1.0 + 0.16 * t, 1.0 - 0.28 * t) * (0.96 + 0.24 * (luck - 0.5));
	vec2 canopy = canopy_at(foot.xz);
	float crowns = canopy.r * (1.0 - smoothstep(6.0, 24.0, h));
	float far = smoothstep(shadow_distance * 0.75, shadow_distance, d);
	reach = vec3(sky_access(canopy, h), 1.0 - 0.75 * crowns * far, h);
}

void fragment() {
	float grain = screen_dither(FRAGCOORD.xy);
	if (picture.z <= 1.0 - grain) {
		discard;
	}
	float second = screen_dither(FRAGCOORD.yx + 17.0);
	float frame = second < frames.z ? frames.y : frames.x;
	float row = fract(second * 7.31) < frames.w ? 1.0 : 0.0;
	vec3 uv = vec3(place.xy + (vec2(frame, row) + clamp(at, 0.004, 0.996)) * place.zw, picture.x);
	vec4 a = textureLod(impostor_albedo, uv, picture.y);
	float soft = clamp(0.35 + picture.y * 0.4, 0.0, 1.0);
	if (a.a < mix(0.45, 0.18 + 0.56 * grain, soft)) {
		discard;
	}
	vec3 q = textureLod(impostor_normal, uv, max(picture.y - 1.0, 0.0)).rgb;
	vec2 side = q.rg * 2.0 - 1.0;
	float toward = sqrt(max(1.0 - dot(side, side), 0.06));
	vec3 n = vec3(front.z, 0.0, -front.x) * side.x + vec3(0.0, side.y, 0.0) + front * toward;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float leaf = smoothstep(-0.01, 0.02, a.g - a.r * 0.86);
	vec3 color = a.rgb * mix(vec3(1.0), tint, leaf);
	float own = q.b;
	float wet = wetness * 0.6;
	ALBEDO = color * mix(0.62, 1.0, own) * (1.0 - 0.30 * wet);
	ROUGHNESS = 0.8;
	AO = own * reach.x;
	AO_LIGHT_AFFECT = 1.0 - reach.y;
	BACKLIGHT = color * vec3(1.05, 1.15, 0.45) * leaf * 0.45 * own * reach.y;
}
