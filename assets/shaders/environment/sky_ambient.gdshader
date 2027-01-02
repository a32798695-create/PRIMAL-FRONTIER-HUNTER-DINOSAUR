// The sky as a light source: feeds ambient light, reflections and fog. Updated now and then, never seen directly.
shader_type sky;
#define CLOUD_DETAIL 0
#include "sky.gdshaderinc"

uniform vec3 ground_bounce = vec3(0.05, 0.05, 0.03);

void sky() {
	vec3 d = EYEDIR;
	vec3 up = vec3(d.x, max(d.y, 0.004), d.z);
	vec3 c = clear_sky(normalize(up));
	vec4 k = clouds(normalize(up), 3.0);
	c = mix(c, k.rgb, k.a);
	c = mix(c, haze_color, haze_amount * exp(-max(d.y, 0.0) * 5.0));
	// light thrown back by the land
	COLOR = mix(c, ground_bounce, smoothstep(0.0, -0.22, d.y));
}
