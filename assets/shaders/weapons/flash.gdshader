// Muzzle flash, energy burst and water ring: one cell of a sheet, chosen per instance, fading with "power".
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_add, fog_disabled;

uniform sampler2D sheet : source_color, filter_linear_mipmap;
uniform vec2 cells = vec2(4.0, 2.0);
uniform vec3 tint : source_color = vec3(1.0);
uniform float strength = 3.0;
uniform bool billboard = false;
instance uniform float frame = 0.0;
instance uniform float power = 1.0;
instance uniform float turn = 0.0;

void vertex() {
	float c = cos(turn);
	float s = sin(turn);
	if (billboard) {
		VERTEX.xy = mat2(vec2(c, s), vec2(-s, c)) * VERTEX.xy;
		vec3 size = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size.x, INV_VIEW_MATRIX[1] * size.y, INV_VIEW_MATRIX[2] * size.z, MODEL_MATRIX[3]);
	}
	UV = (UV + vec2(mod(frame, cells.x), floor(frame / cells.x))) / cells;
}

void fragment() {
	vec4 t = texture(sheet, UV);
	ALBEDO = t.rgb * tint * strength;
	ALPHA = t.a * power;
}
