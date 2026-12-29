shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_test_disabled, depth_draw_never;
// Bars and signs that always face the camera, one above the other.
// INSTANCE_CUSTOM: beginning and end of this part of the bar, width in the world, sort: 0 a bar with its own colour,
// 1 health, 2 the small one for experience, 3 any other share, 10 and more a sign of the picture.
// COLOR: the colour of the part. MODEL_MATRIX[0].x: how high above the first bar, [0].y: how far to the side.

uniform sampler2D signs : source_color, filter_linear_mipmap;
uniform float sign_count = 17.0;

varying flat vec4 info;
varying flat vec3 tint;
varying flat float part_share;
varying vec2 at;

const float HIGH = 0.42;

void vertex() {
	info = INSTANCE_CUSTOM;
	tint = COLOR.rgb;
	part_share = COLOR.a;
	float width = clamp(info.z, 1.6, 14.0);
	vec2 size = info.w > 9.5 ? vec2(1.1) : vec2(width * max(info.y - info.x, 0.0), abs(info.w - 2.0) < 0.5 ? HIGH * 0.66 : HIGH);
	vec2 middle = vec2(info.w > 9.5 ? MODEL_MATRIX[0].y : width * ((info.x + info.y) * 0.5 - 0.5), MODEL_MATRIX[0].x + size.y * 0.5);
	vec3 centre = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	// Never thinner than a few pixels, however far away.
	float far = max(1.0, -centre.z / 140.0);
	centre.xy += (middle + VERTEX.xy * size) * far;
	POSITION = PROJECTION_MATRIX * vec4(centre, 1.0);
	at = vec2(mix(info.x, info.y, UV.x), UV.y);
	info.z = width;
}

void fragment() {
	if (info.w > 9.5) {
		vec4 sign = texture(signs, vec2((info.w - 10.0 + clamp(at.x, 0.01, 0.99)) / sign_count, at.y));
		ALBEDO = sign.rgb;
		ALPHA = sign.a;
	} else {
		float high = abs(info.w - 2.0) < 0.5 ? HIGH * 0.66 : HIGH;
		float along = at.x * info.z;
		float border = min(min(along, info.z - along), min(at.y, 1.0 - at.y) * high) / HIGH;
		vec3 colour = tint;
		if (info.w > 0.5) {
			// Health and experience end somewhere; the rest of the bar stays dark. The share stands in the colour.
			float share = part_share;
			if (info.w < 1.5) {
				colour = mix(vec3(0.86, 0.16, 0.1), mix(vec3(0.95, 0.75, 0.12), vec3(0.28, 0.78, 0.2), smoothstep(0.45, 0.85, share)), smoothstep(0.1, 0.5, share));
			}
			colour = at.x < share ? colour : vec3(0.09);
		}
		ALBEDO = mix(vec3(0.02), colour * mix(1.15, 0.8, at.y), smoothstep(0.08, 0.2, border));
		ALPHA = 0.92;
	}
}
