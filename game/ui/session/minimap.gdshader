shader_type canvas_item;
// The landscape from above with borders and the fog, cut to a circle. Borders and fog are known for every tile only; soft curves are laid through them.

uniform sampler2D terrain : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D land_owner : filter_nearest, repeat_disable;
uniform vec4 colours[16] : source_color;
uniform float turn = 0.0;
/// Width of the shown part in maps.
uniform float width = 1.0;
uniform bool borders = true;
uniform bool round_map = false;
/// Width of a border in pixels.
uniform float line = 1.5;
global uniform sampler2D sight_now : filter_linear, repeat_disable;
global uniform sampler2D sight_before : filter_linear, repeat_disable;
global uniform float sight_mix;

vec4 weights(float t) {
	float s = 1.0 - t;
	return vec4(s * s * s, 4.0 - 6.0 * t * t + 3.0 * t * t * t, 4.0 - 6.0 * s * s + 3.0 * s * s * s, t * t * t) / 6.0;
}

/// What the player knows, as a smooth surface: 0 nothing, 0.5 explored, 1 visible.
float sight_at(vec2 at) {
	vec2 side = vec2(textureSize(sight_now, 0));
	vec2 p = at * side - 0.5;
	vec2 cell = floor(p), t = p - cell;
	vec4 wx = weights(t.x), wy = weights(t.y);
	vec2 gx = vec2(wx.x + wx.y, wx.z + wx.w), gy = vec2(wy.x + wy.y, wy.z + wy.w);
	vec2 hx = (cell.x + vec2(-0.5, 1.5) + vec2(wx.y, wx.w) / gx) / side.x;
	vec2 hy = (cell.y + vec2(-0.5, 1.5) + vec2(wy.y, wy.w) / gy) / side.y;
	float sum = 0.0;
	for (int i = 0; i < 4; i++) {
		vec2 there = vec2(hx[i & 1], hy[i >> 1]);
		sum += gx[i & 1] * gy[i >> 1] * mix(texture(sight_before, there).r, texture(sight_now, there).r, sight_mix);
	}
	return sum;
}

/// Tiles around a place that count for the border there. More make it rounder.
const float ROUND = 2.8;

/// Who owns a place, who is next to it, and how far the border is away in tiles.
void owner_at(vec2 at, out int best, out int other, out float away) {
	ivec2 side = textureSize(land_owner, 0);
	vec2 p = at * vec2(side) - 0.5;
	vec2 cell = floor(p), t = p - cell;
	int who[36];
	float weight[36];
	float all = 0.0;
	bool same = true;
	for (int i = 0; i < 36; i++) {
		ivec2 step = ivec2(i % 6 - 2, i / 6 - 2);
		vec2 from = (vec2(step) - t) / ROUND;
		float near = max(1.0 - dot(from, from), 0.0);
		who[i] = int(texelFetch(land_owner, clamp(ivec2(cell) + step, ivec2(0), side - 1), 0).r * 255.0 + 0.5) & 127;
		weight[i] = near * near;
		all += weight[i];
		same = same && who[i] == who[0];
	}
	best = who[0];
	other = best;
	away = 100.0;
	if (same) {
		return;
	}
	float first = 0.0, second = 0.0;
	for (int i = 0; i < 36; i++) {
		float sum = 0.0;
		bool fresh = true;
		for (int k = 0; k < 36; k++) {
			if (who[k] == who[i]) {
				sum += weight[k];
				fresh = fresh && k >= i;
			}
		}
		if (fresh && sum > first) {
			second = first;
			other = best;
			first = sum;
			best = who[i];
		} else if (fresh && sum > second) {
			second = sum;
			other = who[i];
		}
	}
	away = (first - second) / all * ROUND / 2.04;
}

void fragment() {
	vec2 from = UV - 0.5;
	float far = length(from);
	float pixel = fwidth(UV.x);
	float s = sin(turn), c = cos(turn);
	vec2 turned = vec2(from.x * c - from.y * s, from.x * s + from.y * c) * width;
	// The first row of every picture is the southern edge.
	vec2 at = vec2(0.5 + turned.x, 0.5 - turned.y);
	float outside = round_map ? length(turned) - 0.5 : max(abs(turned.x), abs(turned.y)) - 0.5;
	vec3 colour = textureLod(terrain, at, log2(max(pixel * width * float(textureSize(terrain, 0).x), 1.0))).rgb;
	if (borders) {
		int here, other;
		float away;
		owner_at(at, here, other, away);
		float dots = away / (pixel * width * float(textureSize(land_owner, 0).x));
		if (here > 0) {
			colour = mix(colour, colours[here].rgb, mix(0.20, 0.92, clamp(line + 0.5 - dots, 0.0, 1.0) * clamp(dots + 0.5, 0.0, 1.0)));
		} else if (other > 0) {
			colour = mix(colour, colours[other].rgb, 0.92 * clamp(0.5 - dots, 0.0, 1.0));
		}
	}
	float sight = sight_at(at);
	colour *= sight < 0.5 ? mix(0.0, 0.42, smoothstep(0.12, 0.38, sight)) : mix(0.42, 1.0, smoothstep(0.58, 0.88, sight));
	colour = mix(colour, vec3(0.022, 0.017, 0.013), clamp(0.5 + outside / (pixel * width), 0.0, 1.0));
	colour *= mix(1.0, 0.72, smoothstep(0.40, 0.5, far));
	COLOR = vec4(colour, clamp((0.496 - far) / pixel, 0.0, 1.0));
}
