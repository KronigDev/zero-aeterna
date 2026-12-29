// Shared by finished buildings and by those that are being built (GROWING).
#include "figure_surface.gdshaderinc"
#include "basin.gdshaderinc"

uniform sampler2DArray works_colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray works_detail : filter_linear_mipmap_anisotropic, repeat_enable;

const uint GARRISONED = 8u;
const float PEOPLE = 255.0;
const float UNITS = 12.0;                  // one picture of a layer covers so much
const float EMBERS = 56.0;
const float WATER = 36.0;

varying flat float layer;
varying vec3 spot;
varying flat vec2 flow;
#ifdef GROWING
varying flat float built;
#endif

// Parts that move: the first number of CUSTOM0 says how.
//  1 cloth in the wind, 2 leaves, 3 a door that turns around an upright hinge, 4 something that swims, 5 falling water.
#ifdef GROWING
#define OPEN 0.0
#else
#define OPEN INSTANCE_CUSTOM.z
#endif

vec3 moved(vec3 p, vec4 how, vec4 more, vec3 world, float open) {
	int kind = int(how.x * 255.0 + 0.5);
	if (kind == 1) {
		float far = how.y;
		float way = how.w * TAU;
		float wave = sin(TIME * 4.6 - far * 6.5 + how.z * TAU + world.x * 0.13 + world.z * 0.17) + 0.45 * sin(TIME * 7.3 - far * 11.0 + p.y * 1.7);
		p.xz += vec2(sin(way), cos(way)) * wave * far * (0.25 + 0.75 * far) * 0.42;
		p.y -= far * far * (0.18 + 0.10 * sin(TIME * 1.3 + how.z * TAU));
	} else if (kind == 2) {
		p += vec3(sin(TIME * 1.9 + how.z * TAU + world.x), 0.35 * sin(TIME * 2.7 + how.z * 9.0), cos(TIME * 1.6 + how.z * TAU + world.z)) * how.y * 0.10;
	} else if (kind == 3) {
		vec2 hinge = vec2(how.y, how.z) * 255.0 / 4.0 - 32.0;
		float a = open * 1.45 * (how.w > 0.5 ? 1.0 : -1.0);
		vec2 d = p.xz - hinge;
		p.xz = hinge + vec2(d.x * cos(a) + d.y * sin(a), d.y * cos(a) - d.x * sin(a));
	} else if (kind == 4) {
		p.y += 0.10 * sin(TIME * 1.1 + how.z * TAU + world.x) + 0.012 * p.x * sin(TIME * 0.9 + how.z * TAU);
	}
	return p;
}

void vertex() {
	uint flags = uint(INSTANCE_CUSTOM.w + 0.5);
	uint part = uint(CUSTOM3.x * 255.0 + 0.5);
	vec3 world = MODEL_MATRIX[3].xyz;
	spot = VERTEX;
	if (part == 1u && (flags & GARRISONED) == 0u) {
		// This flag only flies when somebody is inside.
		VERTEX = vec3(0.0, -4.0, 0.0);
	} else {
		VERTEX = moved(VERTEX, CUSTOM0, CUSTOM1, world, OPEN);
	}
	tint = dyed(CUSTOM2, COLOR.rgb, CUSTOM3.y);
	light = CUSTOM2.a;
	hurt = COLOR.a < 0.995 ? 0.0 : 1.0 - INSTANCE_CUSTOM.y;
	layer = CUSTOM3.w * 255.0;
	flow = abs(CUSTOM0.x * 255.0 - 5.0) < 0.5 ? CUSTOM0.yz : vec2(0.0);
#ifdef GROWING
	built = INSTANCE_CUSTOM.z;
	hurt = 0.0;
#endif
	sight = sight_at((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
#ifdef GROWING
	// Course after course; the edge is never quite level.
	vec2 stone = floor(vec2(spot.x + 0.37 * spot.z, spot.z - 0.37 * spot.x) * 0.95);
	float ragged = fract(sin(dot(stone, vec2(12.9898, 78.233))) * 43758.5453);
	float course = floor(spot.y / 0.36) * 0.36;
	if (course > built - ragged * min(1.3, built * 0.5)) {
		discard;
	}
#endif
	vec2 right = dFdx(UV), down = dFdy(UV);
	vec4 paint, surface;
	if (layer > PEOPLE - 0.5) {
		paint = textureGrad(sheet_colour, UV, right, down);
		surface = textureGrad(sheet_normal, UV, right, down);
	} else {
		vec3 at = vec3(UV, floor(layer + 0.5));
		paint = textureGrad(works_colour, at, right, down);
		surface = textureGrad(works_detail, at, right, down);
	}
	vec3 colour = mix(paint.rgb, paint.rgb * 1.42 * tint, paint.a);
	// Large stains keep walls from looking the same everywhere, and near the ground everything gets dusty.
	vec2 wide = vec2(spot.x + spot.z, spot.y + spot.z * 0.6) * 0.031;
	float stains = textureLod(works_colour, vec3(wide, 0.0), 3.0).g;
	colour *= 0.80 + 0.46 * stains;
	float low = 1.0 - smoothstep(0.0, 1.3, spot.y + stains * 0.8 - 0.4);
	colour = mix(colour, colour * vec3(0.74, 0.66, 0.55), low * 0.7);
	// Soot spreads over what is damaged.
	float soot = smoothstep(1.05 - hurt * 0.75, 1.25 - hurt * 0.75, textureLod(works_colour, vec3(wide * 3.1, 22.0), 1.0).g + 0.35 * stains) * step(0.02, hurt);
	colour = mix(colour, colour * vec3(0.16, 0.14, 0.13), soot * 0.85);
#ifdef GROWING
	if (!FRONT_FACING) {
		// Bare masonry and timber on the inside.
		colour = vec3(0.50, 0.41, 0.31) * (0.55 + 0.9 * stains) * (0.8 + 0.4 * ragged);
	}
#endif
#ifdef GROWING
	float shade = FRONT_FACING ? light : 1.0;
#else
	float shade = light;
#endif
	colour *= mix(0.36, 1.0, shade);
	ALBEDO = veiled(colour, sight);
	FOG = hazed(VERTEX, INV_VIEW_MATRIX, sight);
	NORMAL_MAP = vec3(surface.rg, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
	ROUGHNESS = surface.b;
	METALLIC = surface.a * 0.6;
	SPECULAR = 0.4;
	if (abs(layer - WATER) < 0.5) {
		vec3 ripple;
		vec4 wet = moving_water(UV * UNITS, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz, flow, tint, ripple);
		ALBEDO = veiled(wet.rgb * mix(0.55, 1.0, shade), sight);
		NORMAL_MAP = ripple;
		ROUGHNESS = wet.a;
		METALLIC = 0.0;
		SPECULAR = 0.6;
	}
	if (abs(layer - EMBERS) < 0.5) {
		// Coals glow, now here and now there.
		float breath = 0.75 + 0.25 * sin(TIME * 2.1 + spot.x * 7.0 + spot.z * 5.0) * sin(TIME * 1.3 + spot.z * 9.0);
		EMISSION = paint.rgb * tint * 3.2 * breath * smoothstep(0.55, 0.9, sight);
	}
	AO = shade;
	AO_LIGHT_AFFECT = 0.3;
}
