// Water in basins, on flooded fields and in waterfalls. `flow`: how fast it falls (0 for a still pool) and how much foam there is.

float drop_chance(ivec2 c) {
	uint h = uint(c.x) * 374761393u + uint(c.y) * 668265263u;
	h = (h ^ (h >> 13u)) * 1274126177u;
	return float((h ^ (h >> 16u)) & 0xffffu) / 65535.0;
}

float drop_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	ivec2 c = ivec2(i);
	return mix(mix(drop_chance(c), drop_chance(c + ivec2(1, 0)), f.x), mix(drop_chance(c + ivec2(0, 1)), drop_chance(c + ivec2(1, 1)), f.x), f.y);
}

// Colour in rgb, roughness in a. `along`: across and down the fall in units, `level`: place on the map.
vec4 moving_water(vec2 along, vec2 level, vec2 flow, vec3 own, out vec3 ripple) {
	float falls = step(0.004, flow.x);
	float t = TIME * (0.4 + flow.x * 9.0);
	vec2 a = mix(level * 0.55 + vec2(TIME * 0.11, TIME * 0.07), vec2(along.x * 2.3, along.y * 0.20 - t), falls);
	vec2 b = mix(level * 1.25 - vec2(TIME * 0.13, -TIME * 0.09), vec2(along.x * 7.5 + 7.0, along.y * 0.42 - t * 1.7), falls);
	float n = drop_noise(a), m = drop_noise(b);
	float dx = drop_noise(a + vec2(0.12, 0.0)) - n + 0.5 * (drop_noise(b + vec2(0.12, 0.0)) - m);
	float dy = drop_noise(a + vec2(0.0, 0.12)) - n + 0.5 * (drop_noise(b + vec2(0.0, 0.12)) - m);
	ripple = vec3(0.5 - vec2(dx, dy) * mix(0.55, 1.3, falls), 1.0);
	float white = smoothstep(0.95 - flow.y, 1.40 - flow.y, n * 0.55 + m * 0.45);
	vec3 colour = mix(own * (0.70 + 0.50 * n), vec3(0.74, 0.82, 0.86) * (0.80 + 0.24 * m), white * 0.90);
	return vec4(colour, mix(0.06, 0.55, white));
}
