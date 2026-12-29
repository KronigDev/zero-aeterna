shader_type spatial;
// Plants around a building are only put in when it is finished.
render_mode unshaded, shadows_disabled;

void vertex() {
	VERTEX = vec3(0.0, -50.0, 0.0);
}
