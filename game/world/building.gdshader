shader_type spatial;
// Buildings of one style share a texture sheet; the shading is baked per model in the second UV set.

uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normals : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gloss : hint_default_black, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D shading : hint_default_white, filter_linear_mipmap, repeat_disable;
instance uniform vec3 player_colour : source_color = vec3(0.18, 0.18, 0.78);

void fragment() {
	vec4 colour = texture(colours, UV);
	// Transparent parts of the sheet show the colour of the player.
	ALBEDO = mix(colour.rgb * player_colour * 1.6, colour.rgb, colour.a);
	NORMAL_MAP = texture(normals, UV).rgb;
	NORMAL_MAP_DEPTH = 1.2;
	float shine = dot(texture(gloss, UV).rgb, vec3(0.333));
	ROUGHNESS = clamp(0.92 - shine * 1.5, 0.2, 1.0);
	SPECULAR = 0.4;
	AO = texture(shading, UV2).r;
	AO_LIGHT_AFFECT = 0.4;
}
