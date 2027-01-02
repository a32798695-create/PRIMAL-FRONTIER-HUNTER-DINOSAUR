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

// Cumulus sheet on a slightly curved shell. Returns how much of it is in the way.
float cloud_density(vec2 p, float lod) {
	vec4 big = textureLod(cloud_map, p, lod);
	float wide = textureLod(cloud_map, p * 0.23 + 0.37, lod).a;
	float d = big.r * 0.72 + wide * 0.45 - 0.17;
#if CLOUD_DETAIL >= 1
	d -= (1.0 - textureLod(cloud_map, p * 3.1 + big.ra * 0.02, lod).g) * 0.13;
#endif
	float edge = mix(0.66, 0.04, pow(cover, 0.8));
	return clamp((d - edge) / mix(0.24, 0.5, cover), 0.0, 1.0);
}

vec2 cloud_plane(vec3 d) {
	return d.xz / (d.y + 0.14 + 0.10 * (1.0 - d.y)) * 0.20 + drift;
}

// rgb = colour of the clouds, a = how much they cover
vec4 clouds(vec3 d, float lod) {
	if (d.y < 0.005) {
		return vec4(cloud_shade, 0.0);
	}
	vec2 p = cloud_plane(d);
	float n = cloud_density(p, lod);
	float high = textureLod(cloud_map, p * 0.34 + vec2(0.2, 0.7) + drift * 0.6, lod).b;
	float cirrus = high * high * 0.20 * (1.0 - cover * 0.7) * smoothstep(0.02, 0.35, d.y);
	vec3 light_way = mix(sun_way, moon_way, night_share);
	// light from the side: what stands between this spot and the sun darkens it
	vec2 toward = normalize(light_way.xz + vec2(0.0001)) * 0.011 / (0.35 + abs(light_way.y));
	float block = 0.0;
#if CLOUD_DETAIL >= 1
	block += cloud_density(p + toward, lod) * 0.9;
	block += cloud_density(p + toward * 2.2, lod) * 0.8;
#endif
#if CLOUD_DETAIL >= 2
	block += cloud_density(p + toward * 4.2, lod) * 0.7;
	block += cloud_density(p + toward * 7.0, lod + 1.0) * 0.6;
#endif
	block += n * 0.9;
	float lit = exp(-block * mix(1.35, 2.0, cover));
	float c = dot(d, light_way);
	float rim = phase_forward(c, 0.78) * 2.4 * (1.0 - n * 0.75) + phase_forward(c, 0.2) * 1.4;
	vec3 col = cloud_shade * (0.72 + 0.4 * (1.0 - n)) + cloud_light * lit * (0.55 + rim);
	col *= 1.0 - storm_dark * (0.45 + 0.3 * n);
	float a = smoothstep(0.0, 0.35, n);
	vec3 thin = cloud_light * (0.35 + phase_forward(c, 0.7) * 1.6) + cloud_shade * 0.4;
	float total = a + cirrus * (1.0 - a);
	col = mix(thin, col, a / max(total, 0.001));
	col += vec3(0.75, 0.8, 1.0) * flash * (0.3 + n);
	return vec4(col, total * smoothstep(0.005, 0.10, d.y));
}
