// The eye of a large theropod in the dark: scaled lids, wet ball, fibrous iris, slit pupil. Fully procedural.
shader_type canvas_item;
render_mode unshaded;

uniform float aspect = 1.7777;
// 0 shut .. 1 wide open.
uniform float open : hint_range(0.0, 1.0) = 1.0;
// Half width of the slit at its middle.
uniform float pupil = 0.10;
uniform vec2 look = vec2(0.0);
uniform float zoom = 1.0;
// Amount of light falling on the face.
uniform float light = 1.0;
uniform vec3 iris_inner : source_color = vec3(0.98, 0.72, 0.16);
uniform vec3 iris_outer : source_color = vec3(0.55, 0.16, 0.03);

vec2 hash2(vec2 p) {
	p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
	return fract(sin(p) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash2(i).x, hash2(i + vec2(1, 0)).x, f.x), mix(hash2(i + vec2(0, 1)).x, hash2(i + vec2(1, 1)).x, f.x), f.y);
}

float fbm(vec2 p) {
	float a = 0.5;
	float s = 0.0;
	for (int i = 0; i < 4; i++) {
		s += a * noise(p);
		p = p * 2.03 + 11.7;
		a *= 0.5;
	}
	return s;
}

// x: distance to the border between two scales, y: random value of the scale.
vec2 scales(vec2 p) {
	vec2 n = floor(p);
	vec2 f = fract(p);
	float d1 = 8.0;
	float d2 = 8.0;
	float id = 0.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = vec2(float(i), float(j));
			vec2 o = hash2(n + g) * 0.72 + 0.14;
			vec2 r = g + o - f;
			float d = dot(r, r);
			if (d < d1) {
				d2 = d1;
				d1 = d;
				id = hash2(n + g + 7.0).y;
			} else if (d < d2) {
				d2 = d;
			}
		}
	}
	return vec2(sqrt(d2) - sqrt(d1), id);
}

float height(vec2 p, float rim) {
	// Small bead-like scales at the lid, larger plates further out.
	vec2 q = p + (vec2(fbm(p * 2.0), fbm(p * 2.0 + 5.0)) - 0.5) * 0.35;
	float small = smoothstep(0.02, 0.30, scales(q * 15.0).x);
	float large = smoothstep(0.02, 0.34, scales(q * 6.5 + 3.0).x);
	float h = mix(small * 0.5, large, smoothstep(0.10, 0.55, rim));
	// Folds that run around the eye.
	h += 0.55 * smoothstep(0.25, 0.75, sin(rim * 42.0 + fbm(p * 3.0) * 5.0) * 0.5 + 0.5) * (1.0 - smoothstep(0.02, 0.34, rim));
	return h;
}

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * vec2(aspect, 1.0) / zoom;
	float x = p.x / 1.02;
	float arch = max(1.0 - x * x, 0.0);
	float slant = 0.10 * x;
	float top = -(0.66 * open + 0.004) * pow(arch, 0.66) + slant;
	float bottom = (0.47 * open + 0.004) * pow(arch, 0.80) + slant + 0.02;
	// Distance outside of the opening, roughly in the same unit everywhere.
	float rim = max(max(top - p.y, p.y - bottom), (abs(p.x) - 1.02) * 0.7);

	// Skin.
	float e = 0.006;
	float h = height(p, rim);
	vec2 slope = vec2(height(p + vec2(e, 0.0), rim) - h, height(p + vec2(0.0, e), rim) - h) / e;
	vec3 n = normalize(vec3(-slope * 0.055, 1.0));
	vec3 l = normalize(vec3(-0.45, -0.75, 0.55));
	float id = scales(p * 6.5 + 3.0).y;
	vec3 skin = mix(vec3(0.135, 0.115, 0.075), vec3(0.060, 0.068, 0.048), fbm(p * 2.3 + 4.0)) * (0.75 + 0.5 * id);
	skin = mix(skin, vec3(0.16, 0.075, 0.035), smoothstep(0.55, 0.85, fbm(p * 1.4 + 9.0)) * 0.7);
	float diffuse = max(dot(n, l), 0.0);
	float gloss = pow(max(dot(n, normalize(l + vec3(0.0, 0.0, 1.0))), 0.0), 26.0);
	vec3 color = skin * (0.16 + 2.7 * diffuse) + vec3(0.55, 0.50, 0.40) * gloss * 0.62;
	// Light of the iris falls on the scales next to it.
	color += skin * iris_inner * 3.4 * exp(-max(rim, 0.0) * 9.0) * open * (0.4 + h);
	color *= mix(0.30, 1.0, smoothstep(0.0, 0.42, h));
	// Brow shadow above the opening, falloff to the sides.
	color *= mix(1.0, 0.35, smoothstep(0.34, 0.0, rim) * step(p.y, slant) * 0.8);
	color *= exp(-dot(p * vec2(0.62, 0.9), p * vec2(0.62, 0.9)) * 0.62);

	// Ball.
	vec2 q = p - look * 0.30 - vec2(0.0, -0.05);
	float r = length(q);
	float a = atan(q.y, q.x);
	float iris_r = 0.63;
	float fibre = fbm(vec2(a * 9.0, r * 2.2)) * 0.6 + noise(vec2(a * 34.0, r * 5.0)) * 0.4;
	float flecks = smoothstep(0.62, 0.80, fbm(q * 9.0 + 2.0));
	float t = clamp(r / iris_r, 0.0, 1.0);
	vec3 iris = mix(iris_inner, iris_outer, smoothstep(0.18, 0.98, t + (fibre - 0.5) * 0.55));
	iris *= 0.55 + 0.9 * fibre;
	iris = mix(iris, vec3(0.16, 0.05, 0.02), flecks * 0.65);
	iris *= 1.0 - smoothstep(0.80, 1.0, t) * 0.86;
	vec3 ball = mix(iris, vec3(0.070, 0.038, 0.022) * (0.7 + 0.6 * fbm(p * 7.0)), smoothstep(iris_r - 0.012, iris_r + 0.02, r));
	float tall = 0.56;
	float taper = pow(max(1.0 - pow(abs(q.y) / tall, 2.0), 0.0), 0.85);
	float edge = abs(q.x) - pupil * taper - (noise(vec2(q.y * 22.0, 3.0)) - 0.5) * 0.014;
	float slit = 1.0 - smoothstep(-0.008, 0.012, edge);
	slit *= step(abs(q.y), tall);
	// Bright seam along the pupil.
	ball += iris_inner * 0.55 * exp(-max(edge, 0.0) * 34.0) * (1.0 - slit) * step(r, iris_r);
	ball = mix(ball, vec3(0.004, 0.003, 0.002), slit);
	// Curvature, lid shadow, wet highlights.
	ball *= 1.0 - 0.55 * smoothstep(0.35, 1.05, length(p * vec2(0.85, 1.0)));
	ball *= mix(0.16, 1.0, smoothstep(0.0, 0.30, p.y - top));
	ball *= mix(0.55, 1.0, smoothstep(0.0, 0.12, bottom - p.y));
	vec2 g = p - vec2(-0.27, -0.27 * open) - look * 0.08;
	float window = smoothstep(0.115, 0.085, length(g * vec2(1.0, 1.35)));
	// The highlight is a piece of forest edge, not a lamp.
	window *= 0.55 + 0.45 * smoothstep(0.35, 0.6, noise(vec2(g.x * 46.0, 1.0)) + g.y * -5.0 + 0.2);
	ball += vec3(0.85, 0.90, 0.80) * window * 0.85;
	ball += vec3(0.7, 0.72, 0.6) * smoothstep(0.022, 0.006, abs(bottom - 0.018 - p.y)) * 0.30 * smoothstep(0.0, 0.3, arch);

	float inside = 1.0 - smoothstep(-0.006, 0.006, rim);
	// Dark moist edge of the lid.
	color *= mix(0.20, 1.0, smoothstep(0.0, 0.055, rim));
	color = mix(color, ball, inside * step(0.01, open));
	color *= light;
	COLOR = vec4(color, 1.0);
}
