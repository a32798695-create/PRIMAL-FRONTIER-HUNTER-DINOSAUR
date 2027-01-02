// Trees and big plants near the eye.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx;
#define CLOSE
#include "plant.gdshaderinc"
