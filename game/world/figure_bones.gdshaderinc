// How the bones of a pose move a point of a figure.
uniform sampler2D bones : filter_linear, repeat_disable;

mat4 bone_at(int bone, float row, vec2 size) {
	float x = float(bone * 3);
	float y = (row + 0.5) / size.y;
	vec4 a = textureLod(bones, vec2((x + 0.5) / size.x, y), 0.0);
	vec4 b = textureLod(bones, vec2((x + 1.5) / size.x, y), 0.0);
	vec4 c = textureLod(bones, vec2((x + 2.5) / size.x, y), 0.0);
	return transpose(mat4(a, b, c, vec4(0.0, 0.0, 0.0, 1.0)));
}

mat4 pose_at(ivec4 bone, vec4 weight, float row, vec2 size) {
	mat4 skin = bone_at(bone.x, row, size) * weight.x;
	if (weight.y > 0.0) {
		skin += bone_at(bone.y, row, size) * weight.y;
		if (weight.z > 0.0) {
			skin += bone_at(bone.z, row, size) * weight.z;
			if (weight.w > 0.0) {
				skin += bone_at(bone.w, row, size) * weight.w;
			}
		}
	}
	return skin;
}

// Where a point is at the moment, as a matrix from its place in the model.
mat4 pose_now(vec4 bones_of_point, vec4 weights, vec4 pose) {
	vec2 size = vec2(textureSize(bones, 0));
	ivec4 bone = ivec4(bones_of_point * 255.0 + 0.5);
	mat4 skin = pose_at(bone, weights, pose.x, size);
	if (pose.z > 0.001) {
		mat4 former = pose_at(bone, weights, pose.y, size);
		skin = skin * (1.0 - pose.z) + former * pose.z;
	}
	return skin;
}

// Tools and loads that are not needed at the moment stay away.
bool is_shown(float part, float parts) {
	return ((uint(parts + 0.5) >> uint(part * 255.0 + 0.5)) & 1u) != 0u;
}
