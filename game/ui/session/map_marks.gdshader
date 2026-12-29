shader_type canvas_item;
render_mode skip_vertex_transform, unshaded;
// Everybody and everything on the minimap. Each mark is a shape whose edge is calculated for every pixel, so it is sharp in every size.

uniform sampler2D signs : filter_linear, repeat_disable;
/// The circle of the map on the screen, marks end there.
uniform vec2 middle;
uniform float radius = 100.0;
/// How much larger than usual the map is shown.
uniform float zoom = 1.0;

const float LEAST[] = { 1.35, 1.5, 0.85, 1.55, 2.5, 6.2, 6.6, 6.6, 4.6, 4.6 };

varying vec2 at;                /// Place in the shape, from its middle.
varying flat vec4 form;         /// Half of its size, kind, width of the edge.
varying vec2 place;

void vertex() {
	vec2 centre = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	vec2 right = (MODEL_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xy;
	vec2 up = (MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xy;
	float unit = length(right);
	int kind = int(INSTANCE_CUSTOM.z + 0.5);
	vec2 size = max(INSTANCE_CUSTOM.xy * unit, vec2(LEAST[kind] * sqrt(zoom)));
	float grow = INSTANCE_CUSTOM.w * 0.95 * sqrt(zoom);
	form = vec4(size, float(kind), grow);
	at = VERTEX * (size + grow + 1.5);
	place = centre + (kind == 1 ? right / unit * at.x + up / length(up) * at.y : at);
	VERTEX = place;
}

void fragment() {
	int kind = int(form.z + 0.5);
	vec2 size = form.xy;
	float far;
	if (kind == 1) {
		float corner = min(min(size.x, size.y) * 0.35, 1.6);
		vec2 q = abs(at) - size + corner;
		far = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
	} else if (kind == 4) {
		// Heroes stand on a corner.
		far = (abs(at.x) + abs(at.y) - size.x * 1.35) * 0.7071;
	} else if (kind >= 5) {
		vec2 uv = clamp(at / size * 0.5 + 0.5, 0.0, 1.0);
		float value = texture(signs, vec2((float(kind - 5) + clamp(uv.x, 0.01, 0.99)) / 5.0, uv.y)).r;
		far = (0.5 - value) * 2.0 * 9.0 / 64.0 * size.x * 2.0 + length(max(abs(at) - size, 0.0));
	} else {
		far = length(at) - size.x;
	}
	float pixel = max(length(vec2(dFdx(at.x), dFdy(at.x))), 0.0001);
	float inside = clamp(0.5 - (far - form.w) / pixel, 0.0, 1.0);
	float circle = clamp((radius - distance(place, middle)) / pixel, 0.0, 1.0);
	COLOR.a *= inside * circle;
}
