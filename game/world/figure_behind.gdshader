shader_type spatial;
// The outline of a figure that stands behind a building, a tree or a hill, in the colour of its player.
render_mode unshaded, cull_back, shadows_disabled, depth_draw_never, depth_test_inverted, fog_disabled;
// Figures that can be seen have left this number in the picture. It is the figures and not the trees, because leaves with
// holes that write a number have to be painted completely before the card knows what is in front.
stencil_mode read, compare_not_equal, 1;
#include "figure_bones.gdshaderinc"

// What is less than this in front, like grass or the ground at the feet, hides nobody.
const float NEAR = 0.6;

varying vec3 colour;

void vertex() {
	VERTEX = is_shown(CUSTOM3.x, INSTANCE_CUSTOM.w) ? (pose_now(CUSTOM0, CUSTOM1, INSTANCE_CUSTOM) * vec4(VERTEX, 1.0)).xyz : vec3(0.0);
	// Nearer to the eye, but at the same place in the picture.
	vec4 seen = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	seen.xyz *= 1.0 - NEAR / max(length(seen.xyz), 2.0 * NEAR);
	POSITION = PROJECTION_MATRIX * seen;
	colour = COLOR.rgb;
}

void fragment() {
	ALBEDO = colour;
	ALPHA = 0.8;
}
