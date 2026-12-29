shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// A signal for allies: a beam of light in the colour of who gives it. It always turns its flat side to the camera.
instance uniform vec4 colour : source_color = vec4(1.0);
instance uniform float age = 0.0;                // seconds

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 to_eye = INV_VIEW_MATRIX[3].xyz - foot;
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), to_eye));
	float grown = smoothstep(0.0, 0.35, age);
	vec3 world = foot + right * VERTEX.x * 9.0 + vec3(0.0, (UV.y < 0.5 ? 1.0 : 0.0) * 60.0 * grown, 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
}

void fragment() {
	float x = abs(UV.x * 2.0 - 1.0);
	float high = 1.0 - UV.y;
	float pulse = 0.82 + 0.18 * sin(age * 9.0 - high * 14.0);
	float core = exp(-x * x * 140.0) * 1.5;
	float halo = exp(-x * x * 14.0) * 0.42;
	float fade = pow(1.0 - high, 0.8) * smoothstep(0.0, 0.02, high) * (1.0 - smoothstep(3.6, 5.0, age));
	ALBEDO = mix(colour.rgb * 1.3, vec3(1.0), clamp(core * 0.7, 0.0, 0.85));
	ALPHA = clamp((core + halo) * fade * pulse, 0.0, 1.0);
}
