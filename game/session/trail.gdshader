// The streak behind an arrow: always turned to the camera and never thinner than a pixel.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix, fog_disabled;

varying float along;
varying float across;

void vertex() {
	vec3 head = MODEL_MATRIX[3].xyz;
	vec3 back = MODEL_MATRIX[1].xyz;                        // direction and length of the streak
	vec3 at = head - back * VERTEX.y;
	vec3 to_eye = CAMERA_POSITION_WORLD - at;
	vec3 side = normalize(cross(back, to_eye) + vec3(1e-5));
	float pixel = length(to_eye) * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
	float wide = max(INSTANCE_CUSTOM.x, pixel * 0.9) * (1.0 - 0.6 * VERTEX.y);
	at += side * VERTEX.x * wide;
	along = VERTEX.y;
	across = VERTEX.x;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ALPHA = COLOR.a * pow(1.0 - along, 1.6) * (1.0 - across * across * 0.7);
}
