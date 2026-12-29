shader_type spatial;
// Trees, bushes and grass: bark from the layers of the buildings, leaves from one picture full of twigs.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "land.gdshaderinc"
#include "basin.gdshaderinc"

uniform sampler2DArray works_colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray works_detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D leaves_colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D leaves_detail : filter_linear_mipmap_anisotropic, repeat_disable;

const float LEAVES = 200.0;
const float SHEET = 4096.0;
const float ORE = 43.0;
const float WATER = 36.0;
const float BARK = 15.0;                   // and all layers from 64 to 70
global uniform vec2 wind;               // direction and strength

varying flat float layer;
varying vec3 tint;
varying float light;
varying float snow;
varying float sight;
varying float far;

vec3 linear(vec3 c) {
	return pow(c, vec3(2.2));
}

void vertex() {
	vec3 world = MODEL_MATRIX[3].xyz;
	float chance = INSTANCE_CUSTOM.x;
	layer = CUSTOM3.w * 255.0;
	// Wind: gusts wander over the land, the crown leans with them, every twig trembles for itself.
	float strength = length(wind);
	vec2 way = strength > 0.001 ? wind / strength : vec2(1.0, 0.0);
	float gust = 0.55 + 0.45 * sin(dot(world.xz, way) * -0.045 + TIME * 0.85 + 1.7 * sin(world.x * 0.021 - world.z * 0.017));
	float bend = CUSTOM0.y;
	float sway = (0.35 + 0.65 * gust) + 0.30 * sin(TIME * (1.5 + chance * 0.5) + chance * TAU);
	vec3 local = normalize(vec3(dot(MODEL_MATRIX[0].xz, way), 0.0, dot(MODEL_MATRIX[2].xz, way)) + vec3(0.0, 1e-5, 0.0));
	float high = max(VERTEX.y, 0.0);
	vec3 p = VERTEX + local * bend * sway * strength * (0.30 + high * 0.024);
	float shiver = sin(TIME * (3.1 + 2.2 * CUSTOM0.z) + CUSTOM0.z * 40.0 + p.x * 0.7 + p.z * 0.9);
	p += vec3(cos(CUSTOM0.z * 21.0), 0.55 * sin(CUSTOM0.z * 33.0), sin(CUSTOM0.z * 21.0)) * shiver * CUSTOM0.w * strength * (0.04 + 0.08 * gust);
	if (CUSTOM1.z > 0.5) {                               // fields and wide patches of grass lie on the ground
		p.y += slope_at(vec3(VERTEX.x, 0.0, VERTEX.z), MODEL_MATRIX);
	}
	VERTEX = p;
	// Every tree has its own green.
	vec3 own = mix(vec3(0.93, 0.96, 0.97), vec3(1.09, 1.02, 0.90), chance) * (0.90 + 0.20 * fract(chance * 7.31));
	tint = linear(CUSTOM2.rgb);
	if (layer > 100.0) {
		tint = mix(vec3(dot(tint, vec3(0.3, 0.6, 0.1))), tint, 0.80) * own;
	}
	if (abs(layer - BARK) < 0.5 || layer > 63.5 && layer < 70.5) {     // bark is greyer than wood
		tint = mix(vec3(dot(tint, vec3(0.3, 0.6, 0.1))), tint, 0.42);
	}
	light = CUSTOM2.a;
	snow = CUSTOM1.y;
	sight = sight_at((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
	far = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec2 right = dFdx(UV), down = dFdy(UV);
	vec3 facing = FRONT_FACING ? NORMAL : -NORMAL;      // the light of a crown does not care which side of a leaf is seen
	NORMAL = facing;
	vec3 colour;
	vec4 surface;
	float lift = clamp((INV_VIEW_MATRIX * vec4(facing, 0.0)).y, 0.0, 1.0);
	if (layer > 100.0) {
		vec4 paint = textureGrad(leaves_colour, UV, right, down);
		surface = textureGrad(leaves_detail, UV, right, down);
		ALPHA = paint.a;                                    // the small pictures were made to cover as much as the large one
		if (!IN_SHADOW_PASS) {                              // cards seen from the edge vanish
			vec3 plane = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
			ALPHA *= smoothstep(0.06, 0.34, abs(dot(plane, VIEW)));
		}
		ALPHA_SCISSOR_THRESHOLD = 0.42;
		colour = mix(paint.rgb, paint.rgb * 1.95 * tint, surface.a);
		float white = snow * smoothstep(0.60, 0.92, paint.g * 1.15 + lift * 0.42 + (light - 0.8) * 0.35);
		colour = mix(colour, vec3(0.80, 0.85, 0.92), white);
		BACKLIGHT = colour * 0.26 * (1.0 - white * 0.7) * smoothstep(0.3, 0.8, sight);
		ROUGHNESS = mix(surface.b, 0.85, 0.35);
		SPECULAR = 0.30;
	} else {
		vec3 at = vec3(UV, floor(layer + 0.5));
		vec4 paint = textureGrad(works_colour, at, right, down);
		surface = textureGrad(works_detail, at, right, down);
		float ore = 1.0 - min(abs(at.z - ORE), 1.0);         // dark rock around bright metal
		colour = mix(paint.rgb * mix(1.0, 0.42, ore), paint.rgb * mix(1.42, 1.15, ore) * mix(tint, tint * tint, ore * 0.15), paint.a);
		if (abs(at.z - BARK) < 0.5 || at.z > 63.5 && at.z < 70.5) {
			colour = mix(vec3(dot(colour, vec3(0.3, 0.6, 0.1))), colour, 0.72);
		}
		float white = snow * smoothstep(0.35, 0.8, lift + 0.3 * surface.g);
		colour = mix(colour, vec3(0.80, 0.85, 0.92), white);
		ALPHA = 1.0;
		ALPHA_SCISSOR_THRESHOLD = 0.5;
		ROUGHNESS = surface.b;
		METALLIC = surface.a * 0.8;
		SPECULAR = 0.35;
		NORMAL_MAP = vec3(surface.rg, 1.0);
		if (abs(at.z - WATER) < 0.5) {
			vec3 ripple;
			vec4 wet = moving_water(UV * 12.0, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz, vec2(0.0), tint, ripple);
			colour = wet.rgb;
			ROUGHNESS = wet.a;
			METALLIC = 0.0;
			SPECULAR = 0.6;
			NORMAL_MAP = ripple;
		}
	}
	colour *= mix(0.30, 1.0, light);
	ALBEDO = veiled(colour, sight);
	FOG = hazed(VERTEX, INV_VIEW_MATRIX, sight);
	AO = light;
	AO_LIGHT_AFFECT = 0.35;
}
