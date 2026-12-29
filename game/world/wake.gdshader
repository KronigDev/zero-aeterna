// Foam behind a ship: two waves that run apart from the bow, and broken water in the middle where it has been.
shader_type spatial;
render_mode skip_vertex_transform, cull_disabled, depth_draw_never, shadows_disabled, specular_disabled, ambient_light_disabled;

#include "sight.gdshaderinc"

uniform sampler2D foam_pattern : filter_linear_mipmap, repeat_enable;
uniform sampler2D ripples : filter_linear_mipmap, repeat_enable;
uniform vec3 daylight = vec3(1.0);

varying vec3 place;
varying float across;                          // distance from the middle of the way
varying float age;
varying float strength;
varying float behind;                          // way that the bow has gone since
varying flat vec2 ship;                        // half its width and length

void vertex() {
	// The matrix carries no place but both ends of this piece, see stage/wakes.rs.
	float t = VERTEX.z * 0.5 + 0.5;
	vec2 old_place = vec2(MODEL_MATRIX[0].x, MODEL_MATRIX[0].y);
	vec2 new_place = vec2(MODEL_MATRIX[1].x, MODEL_MATRIX[1].y);
	vec2 along = normalize(mix(vec2(MODEL_MATRIX[2].x, MODEL_MATRIX[2].y), INSTANCE_CUSTOM.zw, t));
	age = mix(MODEL_MATRIX[0].z, MODEL_MATRIX[1].z, t);
	ship = vec2(MODEL_MATRIX[2].z, COLOR.z);
	strength = mix(COLOR.x, COLOR.y, t);
	behind = mix(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, t);
	float wide = ship.x * 1.6 + 1.0 + behind * 0.34;
	across = VERTEX.x * wide;
	vec2 at = mix(old_place, new_place, t) + vec2(-along.y, along.x) * across;
	place = vec3(at.x, MODEL_MATRIX[3].x + 0.05, at.y);
	VERTEX = (VIEW_MATRIX * vec4(place, 1.0)).xyz;
	NORMAL = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void fragment() {
	float side = abs(across);
	float fine = texture(foam_pattern, place.xz / 13.0 + TIME * vec2(0.012, -0.008)).r;
	float coarse = texture(foam_pattern, place.xz / 23.0 - TIME * vec2(0.006, 0.004)).r;
	float left = clamp(1.0 - age / 7.0, 0.0, 1.0);

	// The bow throws up two waves. They get wider and break up while they run apart.
	float crest = ship.x * 0.75 + behind * 0.24;
	float thick = 0.16 + behind * 0.017 + (coarse - 0.5) * 0.25;
	float arms = exp(-pow((side - crest) / thick, 2.0));
	arms *= (0.30 + 0.70 * smoothstep(0.62 - 0.32 * left, 0.80 - 0.22 * left, fine)) * left * left;
	// A second, weaker pair starts at the stern.
	float from_stern = behind - ship.y * 1.9;
	float second = exp(-pow((side - ship.x * 0.5 - from_stern * 0.17) / (0.25 + max(from_stern, 0.0) * 0.03), 2.0)) * smoothstep(0.0, 2.0, from_stern);
	second *= (0.25 + 0.75 * smoothstep(0.60 - 0.25 * left, 0.80 - 0.15 * left, fine)) * left * left;
	// Where the hull and the oars have been the water stays white for a while.
	float stripe = smoothstep(ship.x * 1.05 + 0.4 + from_stern * 0.03, ship.x * 0.35, side) * smoothstep(-ship.y * 0.3, ship.y * 0.4, from_stern);
	stripe *= smoothstep(0.66 - 0.46 * left * left, 1.05 - 0.36 * left, fine * 0.55 + coarse * 0.45) * left;

	float foam = clamp(arms * 0.95 + second * 0.55 + stripe * 0.75, 0.0, 0.9) * strength;
	float sight = sight_at(place);
	ALBEDO = vec3(0.86, 0.92, 0.95);
	EMISSION = ALBEDO * daylight * 0.45;
	FOG = hazed(VERTEX, INV_VIEW_MATRIX, sight);
	ALPHA = foam * smoothstep(0.55, 0.9, sight);
	if (ALPHA < 0.004) {
		discard;
	}
}
