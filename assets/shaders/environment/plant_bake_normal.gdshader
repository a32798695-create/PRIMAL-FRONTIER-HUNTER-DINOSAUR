// Normal picture of a plant for its far impostor (tools/world/bake_impostors.gd).
shader_type spatial;
render_mode cull_disabled, unshaded, fog_disabled;
#define CLOSE
#define BAKE 1
#include "plant.gdshaderinc"
