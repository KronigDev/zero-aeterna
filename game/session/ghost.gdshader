shader_type spatial;
render_mode cull_back, unshaded, shadows_disabled;
// Lies over a building that is only planned.
uniform vec4 tint : source_color = vec4(0.7, 0.9, 1.0, 0.3);

void fragment() {
	float rim = pow(1.0 - max(dot(NORMAL, VIEW), 0.0), 2.0);
	ALBEDO = tint.rgb * (0.8 + 0.4 * rim);
	ALPHA = clamp(tint.a + rim * 0.45, 0.0, 0.92);
}
