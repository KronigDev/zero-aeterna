shader_type canvas_item;
// Portraits keep in alpha how much of the colour of the player belongs to a point.

uniform vec4 player : source_color = vec4(0.5, 0.5, 0.5, 1.0);
uniform float grey : hint_range(0.0, 1.0) = 0.0;
uniform vec4 veil : source_color = vec4(0.0);
/// Share that is finished; the rest is darker.
uniform float done : hint_range(0.0, 1.0) = 1.0;
uniform bool portrait = true;

void fragment() {
	vec4 seen = texture(TEXTURE, UV);
	vec3 colour = portrait ? seen.rgb + player.rgb * (1.0 - seen.a) : seen.rgb;
	float light = dot(colour, vec3(0.3, 0.59, 0.11));
	colour = mix(colour, vec3(light) * vec3(0.62, 0.58, 0.54), grey);
	colour = mix(colour, veil.rgb, veil.a);
	if (UV.y < 1.0 - done) {
		colour = mix(vec3(dot(colour, vec3(0.3, 0.59, 0.11))), colour, 0.65) * 0.70;
	}
	// Soft corners below the frame.
	vec2 away = max(abs(UV - 0.5) - 0.44, 0.0);
	COLOR = vec4(colour, (portrait ? 1.0 : seen.a) * step(length(away), 0.058) * COLOR.a);
}
