shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, depth_test_disabled, fog_disabled;
// For the window for developers: lines or a picture that lie on the ground.
uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D cells : source_color, filter_nearest, repeat_disable;
uniform float side = 1024.0;
uniform vec4 colour : source_color = vec4(1.0);
uniform bool picture = false;
/// Off for lines that know their own height.
uniform bool lies = true;
global uniform float water_level;

varying vec2 place;

void vertex() {
	vec3 world = VERTEX;
	place = vec2(world.x, -world.z) / side;
	if (lies) {
		vec2 texel = 1.0 / vec2(textureSize(heights, 0));
		world.y = max(textureLod(heights, place * (1.0 - texel) + texel * 0.5, 0.0).r, water_level) + 0.2;
	}
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
}

void fragment() {
	vec4 point = picture ? texture(cells, place) : colour;
	ALBEDO = point.rgb;
	ALPHA = point.a;
}
