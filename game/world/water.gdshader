shader_type spatial;
render_mode depth_draw_never, specular_schlick_ggx;
// Water with waves, depth colour, refraction and foam along the shore.

#include "sight.gdshaderinc"

uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D foam_pattern : filter_linear_mipmap, repeat_enable;
uniform sampler2D heights : filter_linear, repeat_disable;
uniform vec3 deep : source_color = vec3(0.03, 0.12, 0.22);
uniform vec3 shallow : source_color = vec3(0.12, 0.42, 0.45);
uniform float waviness = 4.0;
uniform float murkiness = 0.5;
uniform float side = 2048.0;
// Size of the ripples, how much they drift instead of standing, height of the waves and surf; and where the wind blows to.
uniform vec4 kind = vec4(1.0);
uniform vec2 way = vec2(1.0, 0.0);

varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = place.xz;
	float sight = sight_soft(place);
	// Ripples run with the wind, those of standing waves against each other.
	mat2 turned = mat2(vec2(way.x, -way.y), way.yx);
	vec2 q = turned * p / kind.x;
	float back = mix(-1.0, 1.0, kind.y);
	vec3 n = texture(ripples, q / 41.0 - TIME * vec2(0.012, 0.007)).xyz + texture(ripples, q / 17.0 - TIME * vec2(0.022, -0.012) * back).xyz + texture(ripples, q / 97.0 - TIME * vec2(0.006, 0.003)).xyz;
	vec2 tilt = (n.xy / 3.0 * 2.0 - 1.0) * turned * (0.25 + 0.12 * waviness) * kind.z;
	vec3 normal = normalize(vec3(tilt.x, 1.0, tilt.y));

	vec2 on_map = vec2(p.x, -p.y) / side;
	float ground = texture(heights, clamp(on_map, 0.0, 1.0)).r;
	float below = max(place.y - ground, 0.0);

	// Bend the picture of the bottom, but never fetch something in front of the water.
	// Things just below the surface, like oars, hardly bend.
	vec4 straight = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth, SCREEN_UV).r, 1.0);
	float inside = max(-straight.z / straight.w + VERTEX.z, 0.0);
	vec2 bent = SCREEN_UV + tilt * 0.030 * smoothstep(0.3, 7.0, inside);
	float behind = texture(depth, bent).r;
	vec4 view = INV_PROJECTION_MATRIX * vec4(bent * 2.0 - 1.0, behind, 1.0);
	float thickness = -view.z / view.w + VERTEX.z;
	if (thickness < 0.0) {
		bent = SCREEN_UV;
		thickness = inside;
	}
	float clarity = mix(16.0, 5.0, murkiness);
	vec3 absorbed = exp(-thickness / clarity * vec3(2.6, 1.0, 0.75));
	vec4 air = hazed(VERTEX, INV_VIEW_MATRIX, sight);
	// The picture of the bottom has its haze already.
	vec3 bottom = max(texture(screen, bent).rgb - air.rgb * air.a, 0.0) / (1.0 - air.a) * absorbed;
	vec3 body = mix(shallow, deep, smoothstep(0.0, clarity * 0.9, below));

	// Where land is, and whether the wind blows towards it.
	float east = texture(heights, on_map + vec2(5.0, 0.0) / side).r, west = texture(heights, on_map - vec2(5.0, 0.0) / side).r;
	float north = texture(heights, on_map + vec2(0.0, 5.0) / side).r, south = texture(heights, on_map - vec2(0.0, 5.0) / side).r;
	float onshore = dot(way, normalize(vec2(east - west, south - north) + 0.001)) * 0.5 + 0.5;

	// Foam: a line at the shore that breathes with the waves, and bubbles further out.
	float pattern = texture(foam_pattern, p / 11.0 + tilt * 0.4 + TIME * vec2(0.01, 0.006)).r;
	float wide = texture(foam_pattern, p / 53.0 + TIME * vec2(-0.003, 0.004)).r;
	float swell = sin(TIME * 0.9 + below * 3.2 + pattern * 3.0 + wide * 5.0) * 0.5 + 0.5;
	// Calm water hardly foams, and nowhere is the line unbroken.
	float rough = clamp(0.35 + 0.13 * waviness, 0.4, 1.0) * mix(0.75, 1.15, onshore) * smoothstep(0.28, 0.62, wide + 0.22 * swell);
	float foam = smoothstep(0.50, 0.04, below) * smoothstep(0.42, 0.78, pattern + 0.30 * swell) * 0.80;
	foam += smoothstep(1.7 * kind.w, 0.4, below) * swell * swell * smoothstep(0.5, 0.75, pattern) * 0.50 * kind.w;
	// Only where land is close: a wide bog is shallow everywhere, but it does not foam everywhere.
	float land_near = max(max(east, west), max(north, south));
	foam = clamp(foam * rough * smoothstep(-0.25, 0.15, land_near - place.y), 0.0, 0.85);

	float cover = 1.0 - dot(absorbed, vec3(0.333));
	ALBEDO = veiled(mix(body * cover, vec3(0.85, 0.9, 0.92), foam), sight);
	EMISSION = bottom * (1.0 - foam);
	ROUGHNESS = mix(0.06, 0.6, foam);
	SPECULAR = 0.5 * smoothstep(0.15, 0.7, sight);
	NORMAL = normalize((VIEW_MATRIX * vec4(normal, 0.0)).xyz);
	ALPHA = smoothstep(0.0, 0.12, below);
	// Water is dark, and haze shows more on it than on the land.
	FOG = vec4(air.rgb, air.a * 0.5);
}
