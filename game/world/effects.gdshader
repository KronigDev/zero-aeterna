// Fire, smoke, dust, sparks: pictures that always face the camera, lit by the sun from where it really stands.
shader_type spatial;
render_mode skip_vertex_transform, unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "sight.gdshaderinc"

uniform sampler2D puffs : filter_linear_mipmap, repeat_disable;
uniform sampler2D flames : filter_linear_mipmap, repeat_disable;
uniform sampler2D specks : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 sunlight = vec3(1.5, 1.45, 1.35);
uniform vec3 skylight = vec3(0.66, 0.70, 0.76);
uniform vec3 to_sun = vec3(0.4, 0.8, 0.3);

varying flat vec4 what;                        // picture, sheet, glow, bright
varying flat vec3 sun;                         // seen from the picture
varying flat vec2 state;                       // softness, sight
varying float beside;

void vertex() {
	float size = MODEL_MATRIX[0].x;
	float turn = MODEL_MATRIX[0].y;
	what = vec4(MODEL_MATRIX[1].x, MODEL_MATRIX[1].y, MODEL_MATRIX[0].z, MODEL_MATRIX[1].z);
	vec3 along = MODEL_MATRIX[2].xyz;
	vec3 place = MODEL_MATRIX[3].xyz;
	vec3 middle = (VIEW_MATRIX * vec4(place, 1.0)).xyz;
	vec2 corner = VERTEX.xy;
	vec2 up = vec2(-sin(turn), cos(turn));
	float high = 1.0;
	bool upright = INSTANCE_CUSTOM.z > 0.5;
	if (dot(along, along) > 0.0) {
		vec3 seen = (VIEW_MATRIX * vec4(along, 0.0)).xyz;
		float reach = length(seen.xy);
		up = reach > 1e-4 ? seen.xy / reach : vec2(0.0, 1.0);
		if (upright) {
			// Seen from above a flame is shorter, but never flat. It stands on its foot.
			high = 2.0 * mix(0.45, 1.0, clamp(reach, 0.0, 1.0));
			corner.y = corner.y * 0.5 + 0.5;
		} else {
			high = 1.0 + reach / max(size, 1e-3);
		}
	}
	vec2 right = vec2(up.y, -up.x);
	vec3 at = middle + vec3(right * corner.x * size + up * corner.y * size * high, 0.0);
	if (what.y < 1.5) {
		// Half of the cloud is in front of its middle.
		at += normalize(-middle) * min(size * 0.5, -middle.z * 0.3);
	}
	vec3 lamp = (VIEW_MATRIX * vec4(to_sun, 0.0)).xyz;
	sun = vec3(dot(lamp.xy, right), dot(lamp.xy, up), lamp.z);
	state = vec2(INSTANCE_CUSTOM.x, sight_at(place));
	if (what.y < 1.5) {
		// One does not look through a cloud with the nose in it.
		state.y *= smoothstep(size * 0.3, size * 1.3, -middle.z);
	}
	beside = corner.x;
	VERTEX = at;
	UV = vec2(VERTEX_ID == 0 || VERTEX_ID == 2 ? 0.0 : 1.0, VERTEX_ID < 2 ? 0.0 : 1.0);
}

vec2 cell(vec2 uv, float number, float across, vec2 share) {
	float n = floor(number);
	return (uv + vec2(mod(n, across), floor(n / across))) * share;
}

// Colour of glowing gas: dark red, orange, yellow, nearly white.
vec3 hot(float heat) {
	return vec3(clamp(heat * 2.5 + 0.16, 0.0, 1.0), clamp(heat * 1.30 - 0.26, 0.0, 0.72), clamp(heat * 1.5 - 1.08, 0.0, 0.34));
}

void fragment() {
	int sheet = int(what.y + 0.5);
	vec3 colour;
	float cover;
	float seen = smoothstep(0.55, 0.9, state.y);
	float known = smoothstep(0.08, 0.42, state.y);
	if (sheet < 2) {
		vec2 share = vec2(1.0 / 16.0, 1.0 / 8.0);
		vec2 half_way = vec2(sheet == 1 ? 0.5 : 0.0, 0.0);
		vec4 a = texture(puffs, cell(UV, what.x, 8.0, share) + half_way);
		vec4 b = texture(puffs, cell(UV, min(floor(what.x) + 1.0, 63.0), 8.0, share) + half_way);
		vec4 p = mix(a, b, fract(what.x));
		float light = clamp(p.b * (0.85 + 0.25 * sun.z) + (p.r - 0.5) * 1.9 * sun.x + (p.g - 0.5) * 1.9 * sun.y, 0.04, 1.2);
		colour = COLOR.rgb * mix(mix(sunlight, vec3(dot(sunlight, vec3(0.3, 0.55, 0.15))), 0.4) * light + skylight * (0.45 + 0.55 * p.b), vec3(1.0), clamp(what.w, 0.0, 1.0)) * max(what.w, 1.0);
		cover = p.a * COLOR.a;
	} else if (sheet < 4) {
		vec2 share = vec2(0.125, 0.25);
		vec4 a = texture(flames, cell(UV, mod(what.x, 32.0), 8.0, share));
		vec4 b = texture(flames, cell(UV, mod(floor(what.x) + 1.0, 32.0), 8.0, share));
		vec4 both = mix(a, b, fract(what.x));
		vec2 p = sheet == 2 ? both.rg : both.ba;
		colour = hot(p.r) * COLOR.rgb * what.w;
		cover = p.g * COLOR.a;
	} else {
		vec4 p;
		if (what.x > 31.5) {
			// Veils of sand and snow are twice as large.
			p = texture(specks, vec2(0.0, 0.5) + cell(UV, what.x - 32.0, 4.0, vec2(0.25)));
		} else {
			p = texture(specks, cell(UV, what.x, 8.0, vec2(0.125)));
		}
		colour = p.rgb * COLOR.rgb * (what.w > 0.0 ? vec3(what.w) : sunlight * 0.62 + skylight * 0.8);
		cover = p.a * COLOR.a;
	}
	if (state.x > 0.0) {
		vec4 behind = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth, SCREEN_UV).r, 1.0);
		cover *= smoothstep(0.0, state.x, VERTEX.z - behind.z / behind.w);
	}
	// In the fog of war nothing burns.
	cover *= mix(known, seen, what.w > 0.0 ? 1.0 : 0.55);
	if (cover < 0.004) {
		discard;
	}
	ALBEDO = colour * cover;
	ALPHA = cover * (1.0 - what.z);
}
