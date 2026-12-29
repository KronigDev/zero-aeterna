shader_type spatial;
// Ground made of up to 17 kinds, tinted per map texture. Neighbouring kinds interlock by their height:
// grass grows out of the joints of a pavement instead of fading over it.

#include "sight.gdshaderinc"

uniform sampler2DArray colours : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray details : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tiles : filter_nearest, repeat_disable;
uniform sampler2D variation : filter_linear_mipmap, repeat_enable;
// Tint (rgb) and kind (a) per texture of the map.
uniform vec4 grounds[256];
// Painted onto the ground: strength of three kinds and wetness; and how trodden it is.
uniform sampler2D cover : filter_linear, repeat_disable, hint_default_transparent;
uniform sampler2D wear : filter_linear, repeat_disable, hint_default_black;
// Tint and kind of the three and of trodden earth.
uniform vec4 covers[4];
uniform float side = 2048.0;
global uniform float water_level;

const float TILE = 4.0;
const float PERIOD = 16.0;

varying vec3 place;
varying vec3 upright;

void vertex() {
	place = VERTEX;
	upright = NORMAL;
}

struct Layer {
	vec4 colour;	// base colour and height
	vec3 normal;	// in world space
	vec2 look;		// roughness and occlusion
};

vec3 unpack(vec2 xy) {
	xy = xy * 2.0 - 1.0;
	return vec3(xy, sqrt(max(1.0 - dot(xy, xy), 0.04)));
}

Layer from_above(float kind, vec2 uv, vec2 dx, vec2 dy, vec3 up) {
	vec4 d = textureGrad(details, vec3(uv, kind), dx, dy);
	vec3 n = unpack(d.xy);
	return Layer(textureGrad(colours, vec3(uv, kind), dx, dy), normalize(vec3(up.xz + vec2(n.x, -n.y), up.y * n.z).xzy), d.zw);
}

// Steep slopes are textured from the side so that rock is not stretched.
Layer from_side(float kind, vec3 p, vec3 dx, vec3 dy, vec3 up) {
	bool east = abs(up.x) > abs(up.z);
	vec2 uv = (east ? p.zy : p.xy) / PERIOD * vec2(1.0, -1.0);
	vec2 gx = (east ? dx.zy : dx.xy) / PERIOD * vec2(1.0, -1.0);
	vec2 gy = (east ? dy.zy : dy.xy) / PERIOD * vec2(1.0, -1.0);
	vec4 d = textureGrad(details, vec3(uv, kind), gx, gy);
	vec3 n = unpack(d.xy);
	vec3 bent = east ? vec3(up.x * n.z, up.y + n.y, up.z + n.x) : vec3(up.x + n.x, up.y + n.y, up.z * n.z);
	return Layer(textureGrad(colours, vec3(uv, kind), gx, gy), normalize(bent), d.zw);
}

Layer layer(vec4 ground, vec3 p, vec3 dx, vec3 dy, vec3 up, float steep) {
	vec2 uv = vec2(p.x, p.z) / PERIOD;
	Layer top;
	if (steep < 0.99) {
		top = from_above(ground.a, uv, dx.xz / PERIOD, dy.xz / PERIOD, up);
	}
	if (steep > 0.01) {
		Layer flank = from_side(ground.a, p, dx, dy, up);
		if (steep < 0.99) {
			flank.colour = mix(top.colour, flank.colour, steep);
			flank.normal = normalize(mix(top.normal, flank.normal, steep));
			flank.look = mix(top.look, flank.look, steep);
		}
		top = flank;
	}
	top.colour.rgb *= ground.rgb;
	return top;
}

void fragment() {
	float sight = sight_soft(place);
	if (sight < 0.03) {
		ALBEDO = vec3(0.0);
		EMISSION = vec3(0.004, 0.005, 0.008);
		SPECULAR = 0.0;
		ROUGHNESS = 1.0;
	} else {
	vec3 dx = dFdx(place), dy = dFdy(place);
	vec3 up = normalize(upright);
	float steep = smoothstep(0.86, 0.68, up.y);
	vec3 far = textureLod(variation, place.xz / 610.0, 0.0).rgb;
	// Turned by an odd angle, so that both patterns never repeat together.
	vec3 middle = textureLod(variation, mat2(vec2(0.79, 0.61), vec2(-0.61, 0.79)) * place.xz / 233.0, 0.0).rgb;
	vec3 near = textureLod(variation, place.xz / 37.0, 0.0).rgb;

	// Tile coordinates with the first row in the south; the borders wander a little so that no square shows.
	vec2 at = vec2(place.x, -place.z) / TILE + (near.rg - 0.5) * 1.1 + (middle.gb - 0.5) * 0.8 - 0.5;
	ivec2 corner = ivec2(floor(at));
	vec2 f = fract(at);
	ivec2 limit = textureSize(tiles, 0) - 1;
	int a = int(texelFetch(tiles, clamp(corner, ivec2(0), limit), 0).r * 255.0 + 0.5);
	int b = int(texelFetch(tiles, clamp(corner + ivec2(1, 0), ivec2(0), limit), 0).r * 255.0 + 0.5);
	int c = int(texelFetch(tiles, clamp(corner + ivec2(0, 1), ivec2(0), limit), 0).r * 255.0 + 0.5);
	int d = int(texelFetch(tiles, clamp(corner + ivec2(1, 1), ivec2(0), limit), 0).r * 255.0 + 0.5);
	vec4 weights = vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
	// Merge equal corners, so that uniform areas only cost one layer.
	if (b == a) { weights.x += weights.y; weights.y = 0.0; }
	if (c == a) { weights.x += weights.z; weights.z = 0.0; } else if (c == b) { weights.y += weights.z; weights.z = 0.0; }
	if (d == a) { weights.x += weights.w; weights.w = 0.0; } else if (d == b) { weights.y += weights.w; weights.w = 0.0; } else if (d == c) { weights.z += weights.w; weights.w = 0.0; }

	int numbers[4] = { a, b, c, d };
	Layer layers[4];
	vec4 strength = vec4(0.0);
	float highest = 0.0;
	for (int i = 0; i < 4; i++) {
		if (weights[i] > 0.02) {
			layers[i] = layer(grounds[numbers[i]], place, dx, dy, up, steep);
			strength[i] = weights[i] * 1.6 + layers[i].colour.a * 0.55 * min(weights[i] * 6.0, 1.0);
			highest = max(highest, strength[i]);
		}
	}
	// Different kinds interlock, but shades of the same kind of grass melt into each other.
	float common = grounds[a].a, melting = 1.0;
	for (int i = 1; i < 4; i++) {
		if (weights[i] > 0.02 && !(grounds[numbers[i]].a == common || max(grounds[numbers[i]].a, common) < 2.5)) {
			melting = 0.0;
		}
	}
	float width = mix(0.22, 1.1, melting);
	vec3 colour = vec3(0.0), normal = vec3(0.0);
	vec2 look = vec2(0.0);
	float total = 0.0, high = 0.0;
	for (int i = 0; i < 4; i++) {
		float share = max(strength[i] - highest + width, 0.0) * min(weights[i] * 12.0, 1.0);
		if (weights[i] > 0.02 && share > 0.0) {
			colour += layers[i].colour.rgb * share;
			normal += layers[i].normal * share;
			look += layers[i].look * share;
			high += layers[i].colour.a * share;
			total += share;
		}
	}
	colour /= total;
	look /= total;
	high /= total;
	normal = normalize(normal);

	vec2 on_map = vec2(place.x, -place.z) / side;
	vec4 painted = texture(cover, on_map);
	vec4 others = vec4(painted.rgb, texture(wear, on_map).r) * (1.0 - steep);
	for (int i = 0; i < 4; i++) {
		if (others[i] > 0.05) {
			Layer above = layer(covers[i], place, dx, dy, up, 0.0);
			// Blades of grass look out of it where it is thin.
			float share = smoothstep(-0.12, 0.28, others[i] * 1.5 - 0.5 + (above.colour.a - high) * (1.0 - abs(others[i] * 2.0 - 1.0)) * 0.9 + (near.b - 0.5) * 0.3 * (1.0 - others[i]));
			colour = mix(colour, above.colour.rgb, share);
			normal = mix(normal, above.normal, share);
			look = mix(look, above.look, share);
			high = mix(high, above.colour.a, share);
		}
	}
	float puddle = painted.a > 0.02 ? smoothstep(0.35, 0.62, painted.a + (0.5 - high) * 0.5) * (1.0 - steep) : 0.0;
	colour *= 1.0 - 0.45 * smoothstep(0.0, 0.5, painted.a);
	normal = mix(normal, up, puddle * 0.96);

	// Large soft differences in brightness and warmth hide the repetition from high above.
	colour *= 0.84 + 0.2 * far.r + 0.14 * middle.r;
	colour = mix(colour, colour * vec3(1.16, 1.03, 0.72), smoothstep(0.4, 0.8, far.g * 0.6 + middle.g * 0.4) * 0.55);
	// Wet shore just above the water.
	float wet = smoothstep(water_level + 1.5, water_level + 0.1, place.y + (near.r - 0.5) * 0.8);
	ALBEDO = veiled(colour * mix(1.0, 0.58, wet), sight);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(normal), 0.0)).xyz);
	ROUGHNESS = mix(mix(look.x, 0.25, wet * 0.8), 0.05, puddle);
	SPECULAR = mix(0.35, 0.6, puddle) * smoothstep(0.1, 0.5, sight);
	AO = look.y;
	AO_LIGHT_AFFECT = 0.35;
	}
	FOG = hazed(VERTEX, INV_VIEW_MATRIX, sight);
}
