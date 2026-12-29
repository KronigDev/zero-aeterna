shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// Ribbons on the ground: borders of the land and ways to rally points. NORMAL shows to which side the ribbon grows,
// UV holds the length along the line and the edge, UV2 the number of the player and whether the line blinks.
#include "res://world/sight.gdshaderinc"

uniform sampler2D heights : filter_linear, repeat_disable;
uniform float side = 1024.0;
global uniform float water_level;
uniform vec4 colours[16] : source_color;
// Borders glow into their own land, ways are dashes that move towards their end.
uniform bool way = false;

varying vec3 place;
varying flat vec2 mark;

void vertex() {
	mark = UV2;
	vec3 world = VERTEX;
	float far = clamp(distance(CAMERA_POSITION_WORLD, world) / 90.0, 1.0, 3.0);
	float width = (way ? 0.75 : 2.6) * mix(1.0, far, 0.7);
	world.xz += NORMAL.xz * (way ? UV.y - 0.5 : UV.y - 1.0) * width;
	vec2 texel = 1.0 / vec2(textureSize(heights, 0));
	vec2 at = vec2(world.x, -world.z) / side * (1.0 - texel) + texel * 0.5;
	world.y = max(textureLod(heights, at, 0.0).r, water_level) + 0.14;
	place = world;
	VERTEX = world;
	NORMAL = vec3(0.0, 1.0, 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
	POSITION.z += 0.0004 * POSITION.w;
}

void fragment() {
	vec3 colour = colours[int(mark.x + 0.5) & 15].rgb;
	float known = smoothstep(0.08, 0.42, sight_at(place));
	float seen = mix(0.45, 1.0, smoothstep(0.55, 0.9, sight_at(place)));
	if (way) {
		float edge = abs(UV.y - 0.5) * 2.0;
		float dash = abs(fract(UV.x / 3.4 - TIME * 0.7) - 0.5) * 2.0;
		float shape = (1.0 - smoothstep(0.55, 0.8, edge)) * smoothstep(0.28, 0.4, dash);
		float rim = (1.0 - smoothstep(0.85, 1.0, edge)) * smoothstep(0.12, 0.26, dash);
		ALBEDO = mix(vec3(0.02), mix(colour, vec3(1.0), 0.4), shape);
		ALPHA = max(shape * 0.95, rim * 0.5);
	} else {
		float line = smoothstep(0.76, 0.82, UV.y) * (1.0 - smoothstep(0.96, 1.0, UV.y));
		float glow = pow(clamp(UV.y / 0.8, 0.0, 1.0), 2.0) * 0.3 * step(UV.y, 0.8);
		ALBEDO = mix(colour, colour * 1.25 + 0.05, line);
		ALPHA = max(line * 0.85, glow) * seen;
		if (mark.y > 0.5) {
			ALPHA *= 0.35 + 0.65 * step(0.5, fract(TIME * 1.1));
		}
	}
	ALPHA *= known;
}
