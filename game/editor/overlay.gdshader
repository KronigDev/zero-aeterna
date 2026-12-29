shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled;
// Lies over the ground in the editor: the edge of the brush, a net of tiles, where nobody can walk and what lies on top.

// Middle and radius of the brush; w is 1 for a square and negative for no brush.
uniform vec4 brush = vec4(0.0, 0.0, 1.0, -1.0);
uniform vec4 brush_colour : source_color = vec4(1.0, 0.85, 0.45, 1.0);
uniform sampler2D layer : filter_nearest, repeat_disable, hint_default_black;
// 0 nothing, 1 the bits of `bits` in the layer are blocked, 2 how far on top a tile lies.
uniform int layer_kind = 0;
uniform int bits = 1;
uniform float side = 1024.0;
uniform bool net = false;

varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec4 over(vec4 below, vec3 colour, float cover) {
	float all = cover + below.a * (1.0 - cover);
	return vec4(mix(below.rgb * below.a / max(all, 0.001), colour, cover / max(all, 0.001)), all);
}

void fragment() {
	vec4 seen = vec4(0.0);
	vec2 at = vec2(place.x, -place.z) / side;
	int value = int(texture(layer, at).r * 255.0 + 0.5);
	if (layer_kind == 1 && (value & bits) != 0) {
		// Stripes, so that the ground stays visible.
		float stripe = smoothstep(0.35, 0.5, abs(fract((place.x + place.z) / 6.0) - 0.5));
		seen = over(seen, vec3(0.85, 0.08, 0.03), 0.28 + 0.3 * stripe);
	} else if (layer_kind == 2) {
		float share = clamp(float(value) / 24.0, 0.0, 1.0);
		seen = over(seen, mix(vec3(0.05, 0.1, 0.6), vec3(1.0, 0.75, 0.1), share), 0.45);
	}
	if (net) {
		vec2 to_line = abs(fract(place.xz / 4.0 - 0.5) - 0.5) / fwidth(place.xz / 4.0);
		seen = over(seen, vec3(1.0), 0.3 * (1.0 - smoothstep(0.4, 1.2, min(to_line.x, to_line.y))));
	}
	if (brush.w >= 0.0) {
		vec2 away = abs(place.xz - brush.xy);
		float far = brush.w > 0.5 ? max(away.x, away.y) : length(away);
		float line = abs(far - brush.z) / max(fwidth(far), 0.0001);
		seen = over(seen, brush_colour.rgb, 0.09 * step(far, brush.z));
		seen = over(seen, brush_colour.rgb, 0.95 * (1.0 - smoothstep(1.0, 2.2, line)));
	}
	ALBEDO = seen.rgb;
	ALPHA = seen.a;
}
