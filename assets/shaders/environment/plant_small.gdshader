// Undergrowth: gives way to people and animals.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx;
#define CLOSE
#define SMALL
#include "plant.gdshaderinc"
