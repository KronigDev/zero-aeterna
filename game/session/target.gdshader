shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// Where an order leads: a ring that closes in with four arrows, on the ground.
uniform sampler2D heights : filter_linear, repeat_disable;
uniform float side = 1024.0;
global uniform float water_level;
instance uniform vec4 colour : source_color = vec4(1.0);
instance uniform float age = 0.0;

void vertex() {
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec2 texel = 1.0 / vec2(textureSize(heights, 0));
	vec2 at = vec2(world.x, -world.z) / side * (1.0 - texel) + texel * 0.5;
	world.y = max(textureLod(heights, at, 0.0).r, water_level) + 0.16;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
	POSITION.z += 0.0006 * POSITION.w;
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	float far = length(at);
	float close = 1.0 - pow(1.0 - clamp(age * 1.6, 0.0, 1.0), 3.0);
	float radius = mix(0.92, 0.34, close);
	float soft = fwidth(far) * 1.2;
	float ring = 1.0 - smoothstep(0.035, 0.035 + soft, abs(far - radius));
	// Arrows on the axes that point to the middle.
	vec2 turned = abs(at.x) > abs(at.y) ? at : at.yx;
	float along = abs(turned.x) - radius - 0.1;
	float arrow = (1.0 - smoothstep(0.0, soft, abs(turned.y) - along * 0.75)) * (1.0 - smoothstep(0.2, 0.2 + soft, along)) * step(0.0, along);
	float dot = (1.0 - smoothstep(0.07, 0.07 + soft, far)) * close;
	float shape = max(max(ring, arrow), dot);
	ALBEDO = mix(colour.rgb, vec3(1.0), 0.25 * shape);
	ALPHA = shape * (1.0 - smoothstep(0.55, 1.0, age)) * 0.95;
}
