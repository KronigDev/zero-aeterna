// Rain, snow, flying sand and fireflies: thousands of small things in a box that is endless because whatever leaves it below comes in
// again at the top. The graphics card does all of it alone.
shader_type spatial;
render_mode skip_vertex_transform, unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "land.gdshaderinc"
global uniform float water_level;

uniform sampler2D specks : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 box = vec3(100.0, 70.0, 100.0);
uniform vec3 speed = vec3(-6.0, -42.0, 2.0);
uniform float sway = 0.0;
uniform vec2 size = vec2(0.5, 1.0);
uniform float stretch = 0.0;
uniform float cell = 0.0;
uniform vec4 colour : source_color = vec4(1.0);
uniform float bright = 1.0;
uniform float glow = 0.0;
uniform float blink = 0.0;
uniform float rings = 0.0;                     // share of them that are rings where drops hit the ground
uniform float smallest = 0.0;                  // in points of the screen
uniform float low = 0.0;                        // what flies along the ground at most so high above it
uniform float gusts = 0.0;                      // 1: it comes in gusts
uniform float streak = 0.0;                    // 1: a drawn line in place of a picture, which would vanish when it is one point wide
uniform vec2 near = vec2(1.0, 4.0);            // closer to the camera than this they fade away

varying flat float shown;
varying flat float picture;

vec4 random(uint n) {
	uvec4 v = uvec4(n, n * 1664525u + 1013904223u, n * 22695477u + 1u, n ^ 0x9E3779B9u) * 1664525u + 1013904223u;
	v.x += v.y * v.w; v.y += v.z * v.x; v.z += v.x * v.y; v.w += v.y * v.z;
	v ^= v >> uvec4(16u);
	v.x += v.y * v.w; v.y += v.z * v.x; v.z += v.x * v.y; v.w += v.y * v.z;
	return vec4(v & uvec4(0xFFFFu)) / 65535.0;
}

void vertex() {
	int corner = VERTEX_ID & 3;
	vec2 at = vec2((corner & 1) == 0 ? -1.0 : 1.0, corner < 2 ? 1.0 : -1.0);
	vec3 home = MODEL_MATRIX[3].xyz;
	vec4 r = random(uint(VERTEX_ID / 4) + uint(abs(home.x) * 7.0 + abs(home.z) * 131.0) * 4096u);
	vec4 q = random(uint(VERTEX_ID / 4) + 77777u);
	float own = size.x + (size.y - size.x) * q.x;
	UV = vec2((corner & 1) == 0 ? 0.0 : 1.0, corner < 2 ? 0.0 : 1.0);
	picture = cell;
	vec3 place;
	if (q.w < rings) {
		// A ring that opens on the ground or on the water.
		float t = fract(TIME * 1.7 + r.w);
		float turn = floor(TIME * 1.7 + r.w);
		vec2 where = fract(r.xz + vec2(0.37, 0.71) * turn) * box.xz - box.xz * 0.5;
		place = home + vec3(where.x, 0.0, where.y);
		float ground = land_at(place);
		place.y = max(ground, water_level) + 0.12;
		float wide = 0.15 + 0.75 * t;
		VERTEX = (VIEW_MATRIX * vec4(place + vec3(at.x, 0.0, at.y) * wide, 1.0)).xyz;
		shown = (1.0 - t) * (ground < water_level ? 0.8 : 0.35);
		picture = 12.0;
	} else {
		vec3 way = speed * (0.85 + 0.3 * q.y);
		place = home - vec3(box.x * 0.5, 0.0, box.z * 0.5) + fract(r.xyz + way * TIME / box) * box;
		if (low > 0.0) {
			// More of it the closer to the ground, and with every hill.
			place.y = max(land_at(place), water_level) + 0.15 + r.y * r.y * low;
		}
		vec3 swing = sin(TIME * vec3(0.7, 0.9, 0.6) * (0.6 + q.y) + q.xyz * TAU) * sway;
		place += swing;
		vec3 view = (VIEW_MATRIX * vec4(place, 1.0)).xyz;
		float pixel = -view.z * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
		float wide = max(own, smallest * pixel);
		vec2 up = vec2(0.0, 1.0);
		float high = 1.0;
		if (stretch > 0.0) {
			vec3 seen = (VIEW_MATRIX * vec4(way * stretch, 0.0)).xyz;
			up = normalize(seen.xy + vec2(0.0, 1e-4));
			high = 1.0 + length(seen.xy) / wide;
		}
		VERTEX = view + vec3(vec2(up.y, -up.x) * at.x * wide + up * at.y * wide * high, 0.0);
		float height = (place.y - home.y - swing.y) / box.y;
		shown = (low > 0.0 ? 1.0 : smoothstep(1.0, 0.8, height)) * (own / wide);
		if (low > 0.0) {
			// It neither appears nor vanishes at the edge of the box.
			vec2 rim = abs(place.xz - home.xz) / (box.xz * 0.5);
			shown *= smoothstep(1.0, 0.7, max(rim.x, rim.y));
		}
		if (gusts > 0.0) {
			vec2 with = place.xz - speed.xz * TIME * 0.7;
			float gust = sin(with.x * 0.11 + sin(with.y * 0.07) * 2.0) * sin(with.y * 0.13 + sin(with.x * 0.05) * 2.0);
			shown *= mix(1.0, smoothstep(-0.35, 0.6, gust), gusts);
		}
		shown *= blink > 0.0 ? smoothstep(0.1, 0.9, sin(TIME * (1.0 + 2.0 * q.y) * blink + q.z * TAU)) : 1.0;
		shown *= smoothstep(near.x, near.y, -view.z);
	}
	shown *= smoothstep(0.3, 0.8, sight_at(place));
}

void fragment() {
	vec4 p = texture(specks, (UV + vec2(mod(picture, 8.0), floor(picture / 8.0))) * 0.125);
	if (streak > 0.0 && picture != 12.0) {
		p = vec4(vec3(1.0), (1.0 - abs(UV.x * 2.0 - 1.0) * 0.6) * smoothstep(0.0, 0.35, UV.y) * smoothstep(1.0, 0.75, UV.y));
	}
	float cover = p.a * colour.a * shown;
	ALBEDO = p.rgb * colour.rgb * bright * cover;
	ALPHA = cover * (1.0 - glow);
}
