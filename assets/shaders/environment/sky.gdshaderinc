// What the sky looks like in one direction. Used by the visible dome and, without discs and detail, by the ambient light.

uniform sampler3D air_map : filter_linear, repeat_disable;
uniform sampler3D haze_map : filter_linear, repeat_disable;
uniform sampler2D cloud_map : filter_linear_mipmap, repeat_enable;
uniform float sun_slice = 0.7;          // position of the sun height in the two maps
uniform vec3 sun_way = vec3(0.4, 0.7, 0.3);
uniform vec3 moon_way = vec3(-0.4, 0.7, 0.3);
uniform vec3 night_zenith = vec3(0.010, 0.016, 0.034);
uniform vec3 night_horizon = vec3(0.022, 0.032, 0.052);
uniform float night_share = 0.0;
uniform vec3 cloud_light = vec3(1.0);   // colour of the light that falls on clouds
uniform vec3 cloud_shade = vec3(0.4);   // colour of their undersides
uniform float cover = 0.25;             // 0 clear .. 1 closed
uniform float storm_dark = 0.0;
uniform vec2 drift = vec2(0.0);
uniform vec3 haze_color = vec3(0.6);    // fog bank at the horizon
uniform float haze_amount = 0.0;
uniform float flash = 0.0;              // lightning

float phase_forward(float c, float g) {
	return (1.0 - g * g) / (12.566 * pow(max(1.0 + g * g - 2.0 * g * c, 0.0001), 1.5));
}

vec3 clear_sky(vec3 d) {
	float el = asin(clamp(d.y, -1.0, 1.0)) / 1.5707963;
	float v = 0.5 + 0.5 * sign(el) * pow(abs(el), 0.3333);
	vec2 a = normalize(d.xz + vec2(0.00001, 0.0));
	vec2 b = normalize(sun_way.xz + vec2(0.00001, 0.0));
	float az = acos(clamp(dot(a, b), -1.0, 1.0)) / 3.14159265;
	vec3 at = vec3((az * 23.0 + 0.5) / 24.0, (v * 63.0 + 0.5) / 64.0, (sun_slice * 47.0 + 0.5) / 48.0);
	vec3 c = textureLod(air_map, at, 0.0).rgb + textureLod(haze_map, at, 0.0).rgb * phase_forward(dot(d, sun_way), 0.74);
	vec3 night = mix(night_horizon, night_zenith, pow(clamp(d.y, 0.0, 1.0), 0.45));
	return c + night * night_share;
}

// Cumulus: for every spot of the sky the height of the cloud column that stands there, 0 none .. 1 towering.
float column(vec2 p, float lod) {
	float body = textureLod(cloud_map, p * 0.52, lod).r;
	float wide = textureLod(cloud_map, p * 0.17 + 0.37, lod).a;
	float edge = mix(0.63, 0.08, pow(cover, 0.8));
	return clamp((body * 0.62 + wide * 0.50 - 0.06 - edge) / mix(0.30, 0.42, cover), 0.0, 1.0);
}

vec2 cloud_plane(vec3 d) {
	return d.xz / (d.y + 0.13 + 0.10 * (1.0 - d.y)) * 0.20 + drift;
}

#if CLOUD_DETAIL >= 2
const int SLICES = 7;
#elif CLOUD_DETAIL == 1
const int SLICES = 4;
#else
const int SLICES = 1;
#endif

// rgb = colour of the clouds, a = how much they cover. The layer is walked through from its flat base to its domes.
vec4 clouds(vec3 d, float lod) {
	if (d.y < 0.005) {
		return vec4(cloud_shade, 0.0);
	}
	vec2 p0 = cloud_plane(d);
	vec2 rise = (p0 - drift) * 0.34;           // how far the view line moves sideways between base and top
	vec3 light_way = mix(sun_way, moon_way, night_share);
	float c = dot(d, light_way);
	float rim = phase_forward(c, 0.80) * 1.5 + phase_forward(c, 0.25) * 2.2;
	vec2 toward = normalize(light_way.xz + vec2(0.0001)) * 0.030 / (0.45 + abs(light_way.y));
	float high = textureLod(cloud_map, p0 * 0.34 + vec2(0.2, 0.7) + drift * 0.6, lod).b;
	float cirrus = high * high * 0.20 * (1.0 - cover * 0.7) * smoothstep(0.02, 0.35, d.y);
	vec3 thin = cloud_light * (0.35 + phase_forward(c, 0.7) * 1.6) + cloud_shade * 0.4;
	vec3 sum = vec3(0.0);
	float open = 1.0;
	float first = column(p0, lod);
#if CLOUD_DETAIL >= 1
	float ahead = column(p0 + rise * 0.4 + toward, lod) * 0.6 + column(p0 + rise * 0.4 + toward * 2.4, lod) * 0.4;
#else
	float ahead = first;
#endif
	for (int i = 0; i < SLICES; i++) {
		float h = (float(i) + 0.35) / float(SLICES);
		vec2 p = p0 + rise * h;
		float top = i == 0 ? first : column(p, lod);
		if (top > 0.002) {
#if CLOUD_DETAIL >= 1
			float puff = textureLod(cloud_map, p * 1.9 + h * 0.11, lod).g * 0.65 + textureLod(cloud_map, p * 5.3 - h * 0.17, lod).g * 0.35;
			top -= (1.0 - puff) * (0.22 + 0.30 * h);
#endif
			float thick = clamp((top - h * 0.80) * 3.2, 0.0, 1.0);
			float a = 1.0 - exp(-thick * (9.0 / float(SLICES)));
			// domes stand in the light, the base lies in the shade of the cloud itself
			float buried = clamp(ahead - h * 0.85, 0.0, 1.0) * 1.5 + clamp(top - h * 0.8, 0.0, 1.0) * 1.1;
			float lit = exp(-buried * 2.1) * mix(0.55, 1.0, h);
			vec3 col = cloud_shade * mix(0.66, 1.15, h) + cloud_light * lit * (0.62 + rim * (1.0 - 0.6 * thick));
			sum += col * a * open;
			open *= 1.0 - a;
		}
	}
	float body = 1.0 - open;
	vec3 col = sum / max(body, 0.001);
	col *= 1.0 - storm_dark * (0.45 + 0.3 * body);
	float total = body + cirrus * (1.0 - body);
	col = mix(thin, col, body / max(total, 0.001));
	col += vec3(0.75, 0.8, 1.0) * flash * (0.3 + first);
	return vec4(col, total * smoothstep(0.005, 0.10, d.y));
}
