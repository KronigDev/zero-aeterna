shader_type spatial;
// A building of which only the lower part stands.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#define GROWING
#include "works.gdshaderinc"
