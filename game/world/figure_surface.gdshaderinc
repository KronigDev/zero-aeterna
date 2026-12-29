// Colours and surfaces of everything that was put together from pieces.
#include "sight.gdshaderinc"

uniform sampler2D sheet_colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sheet_normal : filter_linear_mipmap_anisotropic, repeat_enable;

varying float sight;
varying vec3 tint;
varying float light;
varying float hurt;

// Colours of the recipes are meant as they look on the screen.
vec3 dyed(vec4 colour, vec3 player, float share) {
	// Wool takes dye less purely than a flag.
	vec3 wool = mix(vec3(dot(player, vec3(0.2126, 0.7152, 0.0722))), player, 0.84);
	return pow(colour.rgb, vec3(2.2)) * mix(vec3(1.0), wool, share);
}

// The sheet is a light grey where the colour of the recipe belongs, which is made up for here.
vec3 painted(vec4 paint) {
	vec3 colour = mix(paint.rgb, paint.rgb * 1.42 * tint, paint.a);
	colour *= mix(0.42, 1.0, light);
	return mix(colour, colour * vec3(0.62, 0.42, 0.36), hurt * 0.45);
}
