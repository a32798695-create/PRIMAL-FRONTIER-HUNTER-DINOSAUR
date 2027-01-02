// Same hide with a dithered fade. Only used for the second in which an animal appears or disappears in the distance,
// because discard is expensive on phones.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

#define DINO_FADE
instance uniform float fade : hint_range(0.0, 1.0), instance_index(4) = 1.0;

#include "res://assets/shaders/dinosaurs/dino_skin.gdshaderinc"
