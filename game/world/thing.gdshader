shader_type spatial;
// Pieces without bones, such as arrows in the air.
render_mode cull_back;
#include "figure_surface.gdshaderinc"

void vertex() {
	tint = dyed(CUSTOM2, COLOR.rgb, CUSTOM3.y);
	light = CUSTOM2.a;
	hurt = 0.0;
	sight = sight_at((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec4 surface = texture(sheet_normal, UV);
	ALBEDO = veiled(painted(texture(sheet_colour, UV)), sight);
	FOG = hazed(VERTEX, INV_VIEW_MATRIX, sight);
	NORMAL_MAP = vec3(surface.rg, 1.0);
	ROUGHNESS = surface.b;
	METALLIC = surface.a * 0.55;
}
