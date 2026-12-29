shader_type spatial;
// Simple shape for whatever has no model yet.
#include "sight.gdshaderinc"

varying float sight;
varying vec4 player;

void vertex() {
	player = COLOR;
	sight = sight_at((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	ALBEDO = veiled(mix(vec3(0.75, 0.7, 0.62), player.rgb, 0.7), sight);
	ROUGHNESS = 0.9;
}
