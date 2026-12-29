shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// Rim around whatever is selected. The mesh is a flat band with its outline in UV.x and its width in UV.y.
uniform sampler2D heights : filter_linear, repeat_disable;
uniform float side = 1024.0;
global uniform float water_level;
uniform float width = 0.36;
// How far the line glows to its inner side, for ranges.
uniform bool glows = false;

varying vec4 tint;

void vertex() {
	tint = COLOR;
	vec3 scale = vec3(length(MODEL_MATRIX[0].xyz), 1.0, length(MODEL_MATRIX[2].xyz));
	// Keep the band equally wide for everybody.
	vec2 outward = NORMAL.xz;
	VERTEX.xz += outward * (UV.y - 0.5) * width / scale.xz;
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec2 texel = 1.0 / vec2(textureSize(heights, 0));
	vec2 at = vec2(world.x, -world.z) / side * (1.0 - texel) + texel * 0.5;
	world.y = max(textureLod(heights, at, 0.0).r, water_level) + 0.12;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
	NORMAL = vec3(0.0, 1.0, 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
	POSITION.z += 0.0004 * POSITION.w;
}

void fragment() {
	if (glows) {
		float line = smoothstep(0.86, 0.9, UV.y) * (1.0 - smoothstep(0.97, 1.0, UV.y));
		ALBEDO = mix(tint.rgb, vec3(1.0), line * 0.3);
		ALPHA = tint.a * max(line * 0.9, pow(UV.y, 2.5) * 0.3 * step(UV.y, 0.9));
	} else {
	float edge = abs(UV.y - 0.5) * 2.0;
	float body = 1.0 - smoothstep(0.55, 0.75, edge);
	ALBEDO = mix(vec3(0.02), mix(tint.rgb, vec3(1.0), 0.25), body);
	ALPHA = tint.a * (1.0 - smoothstep(0.8, 1.0, edge)) * mix(0.55, 0.95, body);
	}
}
