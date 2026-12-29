// Height of the ground, so that wide flat things follow the hills.
#include "sight.gdshaderinc"
global uniform sampler2D land : filter_linear, repeat_disable;

float land_at(vec3 place) {
	vec2 count = vec2(textureSize(land, 0));
	vec2 at = clamp(vec2(place.x, -place.z) / map_side, 0.0, 1.0);
	return textureLod(land, (at * (count - 1.0) + 0.5) / count, 0.0).r;
}

// How much higher the ground is under this point than under the middle of the object.
float slope_at(vec3 vertex, mat4 model) {
	return (land_at((model * vec4(vertex, 1.0)).xyz) - land_at(model[3].xyz)) / max(length(model[1].xyz), 0.001);
}
