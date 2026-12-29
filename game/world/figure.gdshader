shader_type spatial;
// People, animals and machines. The bones of every pose are rows of a texture.
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
stencil_mode write, compare_always, 1;               // where a figure can be seen there is no outline, see figure_behind.gdshader
#include "figure_surface.gdshaderinc"
#include "figure_bones.gdshaderinc"

uniform sampler2D beast_colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D beast_normal : filter_linear_mipmap_anisotropic, repeat_disable;

varying float beast;

void vertex() {
	if (!is_shown(CUSTOM3.x, INSTANCE_CUSTOM.w)) {
		// This tool or load is not needed at the moment.
		VERTEX = vec3(0.0);
	} else {
		mat4 skin = pose_now(CUSTOM0, CUSTOM1, INSTANCE_CUSTOM);
		VERTEX = (skin * vec4(VERTEX, 1.0)).xyz;
		NORMAL = normalize((skin * vec4(NORMAL, 0.0)).xyz);
		TANGENT = normalize((skin * vec4(TANGENT, 0.0)).xyz);
		BINORMAL = normalize((skin * vec4(BINORMAL, 0.0)).xyz);
	}
	beast = abs(CUSTOM3.w * 255.0 - 254.0) < 0.5 ? 1.0 : 0.0;
	tint = dyed(CUSTOM2, COLOR.rgb, CUSTOM3.y);
	light = CUSTOM2.a;
	hurt = 1.0 - COLOR.a;
	sight = sight_at((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	// Skins and coats of animals have a sheet of their own.
	vec2 right = dFdx(UV), down = dFdy(UV);
	vec4 surface, paint;
	if (beast > 0.5) {
		surface = textureGrad(beast_normal, UV, right, down);
		paint = textureGrad(beast_colour, UV, right, down);
	} else {
		surface = textureGrad(sheet_normal, UV, right, down);
		paint = textureGrad(sheet_colour, UV, right, down);
	}
	vec3 colour = painted(paint);
	ALBEDO = veiled(colour, sight);
	FOG = hazed(VERTEX, INV_VIEW_MATRIX, sight);
	NORMAL_MAP = vec3(surface.rg, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
	ROUGHNESS = surface.b;
	METALLIC = surface.a * 0.55;
	SPECULAR = 0.4;
	AO = light;
	AO_LIGHT_AFFECT = 0.25;
	// A thin edge of sky light, so that figures stand out from the ground.
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	EMISSION = colour * edge * 0.35 * smoothstep(0.55, 0.9, sight);
}
