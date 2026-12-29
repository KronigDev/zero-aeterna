// What the player knows about a place: 0 unknown, 0.5 explored, 1 visible.
global uniform sampler2D sight_now : filter_linear, repeat_disable;
global uniform sampler2D sight_before : filter_linear, repeat_disable;
global uniform float sight_mix;
global uniform float map_side;
// Haze of the map: its colour and how much of a colour it would cover far away, and how quickly it gets thicker with the distance.
global uniform vec4 haze;
global uniform float haze_density;

float sight_at(vec3 place) {
	vec2 at = vec2(place.x, -place.z) / map_side;
	return mix(texture(sight_before, at).r, texture(sight_now, at).r, sight_mix);
}

vec4 sight_weights(float t) {
	float s = 1.0 - t;
	return vec4(s * s * s, 4.0 - 6.0 * t * t + 3.0 * t * t * t, 4.0 - 6.0 * s * s + 3.0 * s * s * s, t * t * t) / 6.0;
}

// The same as a soft curve through the tiles, for wide surfaces on which steps would show.
float sight_soft(vec3 place) {
	vec2 tiles = vec2(textureSize(sight_now, 0));
	vec2 p = vec2(place.x, -place.z) / map_side * tiles - 0.5;
	vec2 cell = floor(p), t = p - cell;
	vec4 wx = sight_weights(t.x), wy = sight_weights(t.y);
	vec2 gx = vec2(wx.x + wx.y, wx.z + wx.w), gy = vec2(wy.x + wy.y, wy.z + wy.w);
	vec2 hx = (cell.x + vec2(-0.5, 1.5) + vec2(wx.y, wx.w) / gx) / tiles.x;
	vec2 hy = (cell.y + vec2(-0.5, 1.5) + vec2(wy.y, wy.w) / gy) / tiles.y;
	float now = gy.x * (gx.x * texture(sight_now, vec2(hx.x, hy.x)).r + gx.y * texture(sight_now, vec2(hx.y, hy.x)).r)
			+ gy.y * (gx.x * texture(sight_now, vec2(hx.x, hy.y)).r + gx.y * texture(sight_now, vec2(hx.y, hy.y)).r);
	if (sight_mix >= 1.0) {
		return now;
	}
	float before = gy.x * (gx.x * texture(sight_before, vec2(hx.x, hy.x)).r + gx.y * texture(sight_before, vec2(hx.y, hy.x)).r)
			+ gy.y * (gx.x * texture(sight_before, vec2(hx.x, hy.y)).r + gx.y * texture(sight_before, vec2(hx.y, hy.y)).r);
	return mix(before, now, sight_mix);
}

// Colour of a surface under the fog: grey and dim where nobody looks at the moment, dark where nobody has ever been.
vec3 veiled(vec3 colour, float sight) {
	float known = smoothstep(0.08, 0.42, sight);
	float seen = smoothstep(0.55, 0.9, sight);
	vec3 dim = mix(vec3(dot(colour, vec3(0.3, 0.55, 0.15))), colour, 0.55) * vec3(0.42, 0.45, 0.52);
	return mix(vec3(0.003, 0.004, 0.006), mix(dim, colour, seen), known);
}

// However thick it is, everything stays clear.
const float HAZE_MOST = 0.10;
// The original mixes finished colours, but here it is light, where the same share would wash out the shadows.
const float HAZE_LIGHT = 0.4;

// What lies between the camera and a place, for FOG, as thick as in the original until it comes close to the most. There is none over what
// nobody has seen, and it does not get thicker when the camera rises higher than usual: from there one wants to see everything.
vec4 hazed(vec3 vertex, mat4 to_world, float sight) {
	float high = -(to_world * vec4(vertex, 0.0)).y;
	float thick = haze_density * vertex.z * min(1.0, 150.0 / max(high, 1.0));
	float cover = haze.a * (1.0 - exp(-thick * thick));
	return vec4(haze.rgb, HAZE_LIGHT * HAZE_MOST * (1.0 - exp(-cover / HAZE_MOST)) * smoothstep(0.1, 0.9, sight));
}
