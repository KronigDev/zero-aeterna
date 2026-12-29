class_name World
extends Node3D
## The landscape of a match: ground, water, sky, sun and everything that stands on the map.

const GROUND := preload("res://world/ground.gdshader")
const WATER := preload("res://world/water.gdshader")
## Colour of the sky straight above and at the horizon, and how much of it is covered by clouds. One sees it in the water and during flights.
const SKIES := {
	"default": [Color(0.24, 0.46, 0.80), Color(0.72, 0.82, 0.92), 0.0],
	"cirrus": [Color(0.30, 0.47, 0.76), Color(0.74, 0.80, 0.86), 0.5],
	"cloudless": [Color(0.27, 0.51, 0.83), Color(0.84, 0.89, 0.92), 0.0],
	"cumulus": [Color(0.25, 0.47, 0.82), Color(0.70, 0.80, 0.90), 0.7],
	"dark": [Color(0.16, 0.26, 0.42), Color(0.30, 0.36, 0.46), 0.2],
	"dark2": [Color(0.10, 0.16, 0.21), Color(0.17, 0.22, 0.25), 0.3],
	"desert": [Color(0.26, 0.46, 0.76), Color(0.90, 0.84, 0.76), 0.15],
	"fog": [Color(0.78, 0.81, 0.84), Color(0.84, 0.85, 0.86), 0.0],
	"mountainous": [Color(0.24, 0.30, 0.36), Color(0.52, 0.58, 0.60), 0.6],
	"overcast": [Color(0.50, 0.53, 0.54), Color(0.60, 0.61, 0.60), 0.2],
	"rain": [Color(0.60, 0.61, 0.62), Color(0.68, 0.68, 0.67), 0.4],
	"stormy": [Color(0.34, 0.48, 0.56), Color(0.50, 0.58, 0.62), 0.5],
	"stratus": [Color(0.42, 0.56, 0.72), Color(0.72, 0.77, 0.80), 0.6],
	"stratus_2": [Color(0.33, 0.44, 0.62), Color(0.76, 0.81, 0.84), 0.6],
	"sunny": [Color(0.24, 0.48, 0.84), Color(0.66, 0.79, 0.92), 0.2],
	"sunny 1": [Color(0.27, 0.48, 0.80), Color(0.68, 0.78, 0.90), 0.15],
	"sunrise": [Color(0.44, 0.54, 0.64), Color(0.82, 0.82, 0.74), 0.5],
	"sunset": [Color(0.56, 0.48, 0.44), Color(0.95, 0.68, 0.34), 0.5],
	"sunset 1": [Color(0.46, 0.36, 0.52), Color(0.84, 0.62, 0.44), 0.3],
	"sunset 2": [Color(0.24, 0.28, 0.34), Color(0.66, 0.48, 0.40), 0.3],
	"twilight": [Color(0.08, 0.24, 0.52), Color(0.42, 0.50, 0.66), 0.1],
}
## Kinds of water: size of the ripples, how much they drift with the wind instead of standing, height of the waves, and surf at the shore.
const WATERS := {
	"ocean": [1.35, 1.0, 1.1, 1.5],
	"lake": [1.0, 1.0, 1.0, 1.0],
	"clap": [0.72, 0.0, 1.05, 0.7],
}
## Strength of the wind that moves the plants.
const WIND := 0.92

var map: RefCounted
var side := 0.0
var water_height := 0.0
## Height of the ground per grid point.
var height_texture: ImageTexture
## How trodden the ground is.
var wear_texture: ImageTexture

## The water has risen or fallen.
signal water_changed

var _ground := ShaderMaterial.new()
var _surface: MeshInstance3D
var _water := ShaderMaterial.new()
## Pieces of the ground, row by row from the south.
var pieces: Array[MeshInstance3D] = []
var _tiles: ImageTexture
var _known: Dictionary
static var _clouds: ImageTexture
## The picture is blurred before and behind what the camera looks at.
var _blur: CameraAttributesPractical


## Show the land of a match.
func use_map(game: Node) -> void:
	map = ClassDB.instantiate("WorldMap")
	map.share(game)
	_build()


## Show a map that is being edited.
func use_workshop(workshop: RefCounted) -> void:
	map = ClassDB.instantiate("WorldMap")
	map.take(workshop)
	_build()


func _build() -> void:
	side = map.side()
	water_height = map.environment("Water/WaterBody/Height", 5.0)
	RenderingServer.global_shader_parameter_set("water_level", water_height)
	height_texture = ImageTexture.create_from_image(map.heights())
	_build_ground()
	_build_water()
	_build_light()


## Height of the visible surface: ground or water.
func surface_at(x: float, z: float) -> float:
	return maxf(map.height_at(x, z), water_height)


## Place on the ground or water under a point of the screen; with `dive` the ground below the water.
func under(camera: Camera3D, point: Vector2, dive := false) -> Vector3:
	var from := camera.project_ray_origin(point)
	var ray := camera.project_ray_normal(point)
	if ray.y > -0.02:
		ray.y = -0.02
	var height: Callable = map.height_at if dive else surface_at
	var near := 0.0
	var far := (from.y + 5.0) / -ray.y
	# Walk along the ray until it is below the ground, then close in.
	var step := maxf(far / 160.0, 2.0)
	var t := near
	while t < far:
		var place := from + ray * t
		if place.y < height.call(place.x, place.z):
			break
		near = t
		t += step
	far = minf(t, far)
	for i in 12:
		var middle := (near + far) / 2
		var place := from + ray * middle
		if place.y < height.call(place.x, place.z):
			far = middle
		else:
			near = middle
	var hit := from + ray * far
	hit.x = clampf(hit.x, 0.0, side)
	hit.z = clampf(hit.z, -side, 0.0)
	hit.y = height.call(hit.x, hit.z)
	return hit


func _colour(path: String, default: Color) -> Color:
	return Color(map.environment(path + "/@r", default.r), map.environment(path + "/@g", default.g), map.environment(path + "/@b", default.b))


func _noise(frequency: float, as_normal := false, seed_value := 1) -> NoiseTexture2D:
	var noise := FastNoiseLite.new()
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = frequency
	noise.fractal_octaves = 4
	noise.seed = seed_value
	var texture := NoiseTexture2D.new()
	texture.width = 512
	texture.height = 512
	texture.seamless = true
	texture.generate_mipmaps = true
	texture.as_normal_map = as_normal
	texture.bump_strength = 6.0
	texture.noise = noise
	return texture


## Three independent soft noises in one texture.
func _variation() -> ImageTexture:
	var channels: Array[Image] = []
	for i in 3:
		var noise := FastNoiseLite.new()
		noise.frequency = 0.012
		noise.fractal_octaves = 3
		noise.seed = 40 + i
		channels.append(noise.get_seamless_image(256, 256))
	var image := Image.create_empty(256, 256, false, Image.FORMAT_RGB8)
	for y in 256:
		for x in 256:
			image.set_pixel(x, y, Color(channels[0].get_pixel(x, y).r, channels[1].get_pixel(x, y).r, channels[2].get_pixel(x, y).r))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _build_ground() -> void:
	_known = JSON.parse_string(FileAccess.get_file_as_string("res://world/ground/grounds.json"))
	var material := _ground
	material.shader = GROUND
	material.set_shader_parameter("colours", load("res://world/ground/ground_colour.png"))
	material.set_shader_parameter("details", load("res://world/ground/ground_detail.png"))
	material.set_shader_parameter("variation", _variation())
	material.set_shader_parameter("side", side)
	_show_tiles()
	_paint(_known)
	for row in map.chunks():
		for column in map.chunks():
			var piece := MeshInstance3D.new()
			piece.mesh = map.chunk(column, row)
			piece.material_override = material
			add_child(piece)
			pieces.append(piece)


func _show_tiles() -> void:
	var grounds: Array[Vector4] = []
	for texture_name in map.textures():
		if not _known.has(texture_name):
			push_warning("Unknown ground '%s'" % texture_name)
		var entry: Array = _known.get(texture_name, [0, 1, 1, 1])
		grounds.append(Vector4(entry[1], entry[2], entry[3], entry[0]))
	grounds.resize(256)
	_ground.set_shader_parameter("grounds", grounds)
	if _tiles == null:
		_tiles = ImageTexture.create_from_image(map.tiles())
		_ground.set_shader_parameter("tiles", _tiles)
	else:
		_tiles.update(map.tiles())


## The editor has changed tiles or heights in an area, counted in tiles from the south-west.
func change_ground(area: Rect2i, heights: bool) -> void:
	if not heights:
		_show_tiles()
		return
	height_texture.update(map.heights())
	var count: int = map.chunks()
	var side_of_piece: int = map.PIECE
	# Normals reach one tile further than the heights.
	for row in range(maxi(area.position.y - 2, 0) / side_of_piece, mini((area.end.y + 1) / side_of_piece, count - 1) + 1):
		for column in range(maxi(area.position.x - 2, 0) / side_of_piece, mini((area.end.x + 1) / side_of_piece, count - 1) + 1):
			pieces[row * count + column].mesh = map.chunk(column, row)


## Roads and other things that lie on the ground have changed.
func change_covers() -> void:
	_paint(_known)


## Sun or water look different now.
func change_environment() -> void:
	_colour_water()
	var height: float = map.environment("Water/WaterBody/Height", 5.0)
	if not is_equal_approx(height, water_height):
		water_height = height
		if _surface == null:
			_build_water()
		_set_surface(height)
		_surface.visible = height > 0.0
	_build_light()


## The whole landscape from above in the colours of its ground.
func overview(points: int) -> Image:
	var known: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://world/ground/grounds.json"))
	var means: Array = JSON.parse_string(FileAccess.get_file_as_string("res://world/ground/means.json"))
	var colours: PackedColorArray = []
	for name: String in map.textures():
		var entry: Array = known.get(name, [0, 1, 1, 1])
		var mean: Array = means[int(entry[0])]
		colours.append(Color(mean[0] * entry[1], mean[1] * entry[2], mean[2] * entry[3]).linear_to_srgb())
	var water := _colour("Water/WaterBody/Tint", Color(0.2, 0.45, 0.5))
	return map.overview(points, colours, water_height, water.lerp(Color(0.32, 0.62, 0.62), 0.55), water.darkened(0.35).lerp(Color(0.05, 0.16, 0.24), 0.5))


## The land can step aside, so that only what stands on it is left.
func show_land(on: bool) -> void:
	for piece in pieces:
		piece.visible = on
	if _surface:
		_surface.visible = on and water_height > 0.0


## Colour of the dust that rises from every kind of ground here.
func dust() -> PackedColorArray:
	var means: Array = JSON.parse_string(FileAccess.get_file_as_string("res://world/ground/means.json"))
	var colours: PackedColorArray = []
	for name: String in map.textures():
		var entry: Array = _known.get(name, [0, 1, 1, 1])
		var mean: Array = means[int(entry[0])]
		var colour := Color(mean[0] * entry[1], mean[1] * entry[2], mean[2] * entry[3])
		# Grass gives no green dust, there is earth below it.
		var light := maxf(colour.get_luminance(), 0.05)
		if colour.g > colour.r * 0.98:
			colour = Color(0.40, 0.33, 0.24) * clampf(light / 0.25, 0.6, 1.3)
		colours.append(colour.lerp(Color(1, 1, 1), 0.18))
	return colours


## Roads, broken edges, puddles and floors are painted onto the ground instead of floating above it.
func _paint(known: Dictionary) -> void:
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://art/world/decals.json"))
	var objects: Dictionary = map.objects()
	var found: Array[Array] = []
	var area := {}
	for i: int in objects.template.size():
		var entry: Dictionary = table.get(objects.template[i].trim_prefix("actor|").trim_suffix(".xml"), {})
		if entry.is_empty():
			continue
		var size: Array = entry.sizes[hash(objects.position[i]) % entry.sizes.size()]
		found.append([entry, size, objects.position[i], -objects.turn[i]])
		if entry.kind >= 0:
			area[int(entry.kind)] = area.get(int(entry.kind), 0.0) + size[0] * size[1]
	# There is room for three kinds; whatever is rarer becomes earth or stone.
	var kinds: Array = area.keys()
	kinds.sort_custom(func(a: int, b: int) -> bool: return area[a] > area[b])
	kinds = kinds.slice(0, 3)
	var covers: Array[Vector4] = []
	for kind: int in kinds:
		covers.append(_tint_of(kind, known))
	covers.resize(3)
	covers.append(_tint_of(3, known))
	_ground.set_shader_parameter("covers", covers)
	if found.is_empty():
		_ground.set_shader_parameter("cover", null)
		return
	var cover: RefCounted = ClassDB.instantiate("Cover")
	cover.begin(side)
	for item: Array in found:
		var entry: Dictionary = item[0]
		var channel := 3
		if entry.kind >= 0:
			channel = maxi(kinds.find(int(entry.kind)), 0)
		var turn: float = item[3] + deg_to_rad(item[1][4])
		var middle: Vector3 = item[2] + Vector3(item[1][2], 0, -item[1][3]).rotated(Vector3.UP, -turn)
		cover.stamp(channel, entry.shape, middle, turn, item[1][0], item[1][1], entry.most)
	_ground.set_shader_parameter("cover", ImageTexture.create_from_image(cover.image()))


## A kind of ground in the colours of this landscape.
func _tint_of(kind: int, known: Dictionary) -> Vector4:
	# Edges of grass take the shade of the grass that is most common here.
	if kind < 3:
		var counts := {}
		var tiles: PackedByteArray = (map.tiles() as Image).get_data()
		var names: PackedStringArray = map.textures()
		for i in range(0, tiles.size(), 7):
			counts[tiles[i]] = counts.get(tiles[i], 0) + 1
		var best := -1
		for number: int in counts:
			if int(known.get(names[number], [99])[0]) < 3 and (best < 0 or counts[number] > counts[best]):
				best = number
		if best >= 0:
			var entry: Array = known[names[best]]
			return Vector4(entry[1] * 1.08, entry[2] * 1.12, entry[3], entry[0])
	var families := {}
	for texture_name: String in map.textures():
		families[texture_name.get_slice("_", 0)] = true
	var sums: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO, Vector4.ZERO]
	for texture_name: String in known:
		var entry: Array = known[texture_name]
		if int(entry[0]) != kind:
			continue
		var tint := Vector4(entry[1], entry[2], entry[3], 1.0)
		if map.textures().has(texture_name):
			sums[0] += tint
		if families.has(texture_name.get_slice("_", 0)):
			sums[1] += tint
		sums[2] += tint
	for sum in sums:
		if sum.w > 0.0:
			return Vector4(sum.x / sum.w, sum.y / sum.w, sum.z / sum.w, kind)
	return Vector4(1, 1, 1, kind)


## Take over how trodden the ground has become.
func tread(image: Image) -> void:
	if wear_texture == null:
		wear_texture = ImageTexture.create_from_image(image)
		_ground.set_shader_parameter("wear", wear_texture)
	else:
		wear_texture.update(image)


func water_material() -> ShaderMaterial:
	return _water


func _build_water() -> void:
	if water_height <= 0.0:
		return
	var material := _water
	material.shader = WATER
	# Before everything else that lets light through: foam, smoke and lines lie on the water, never under it.
	material.render_priority = -20
	material.set_shader_parameter("ripples", _noise(0.02, true, 5))
	material.set_shader_parameter("foam_pattern", _noise(0.035, false, 9))
	material.set_shader_parameter("heights", height_texture)
	material.set_shader_parameter("side", side)
	_colour_water()
	var surface := MeshInstance3D.new()
	surface.mesh = PlaneMesh.new()
	surface.mesh.size = Vector2(side, side)
	surface.material_override = material
	surface.position = Vector3(side / 2, water_height, -side / 2)
	surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(surface)
	_surface = surface


func _colour_water() -> void:
	var material := _water
	var kind: Array = WATERS.get(map.environment_text("Water/WaterBody/Type", "ocean"), WATERS.ocean)
	material.set_shader_parameter("kind", Vector4(kind[0], kind[1], kind[2], kind[3]))
	var turn: float = map.environment("Water/WaterBody/WindAngle", 0.0)
	var way := Vector2(cos(turn), -sin(turn))
	material.set_shader_parameter("way", way)
	RenderingServer.global_shader_parameter_set("wind", way * WIND)
	material.set_shader_parameter("waviness", clampf(map.environment("Water/WaterBody/Waviness", 4.0), 0.5, 9.0))
	material.set_shader_parameter("murkiness", map.environment("Water/WaterBody/Murkiness", 0.5))
	var tint := _colour("Water/WaterBody/Tint", Color(0.1, 0.4, 0.5))
	var colour := _colour("Water/WaterBody/Color", Color(0.1, 0.25, 0.4))
	material.set_shader_parameter("shallow", Color(0.1, 0.42, 0.46).lerp(tint, 0.3))
	material.set_shader_parameter("deep", Color(0.02, 0.13, 0.25).lerp(colour.darkened(0.55), 0.35))


## The surface moves slowly to its new height; everything on it is asked for its place anew.
func let_water_rise(height: float) -> void:
	water_height = height
	if _surface == null:
		_build_water()
	elif is_inside_tree():
		var tween := create_tween()
		tween.tween_method(_set_surface, _surface.position.y, height, clampf(absf(height - _surface.position.y) * 4.0, 0.1, 6.0))
	water_changed.emit()


func _set_surface(height: float) -> void:
	_surface.position.y = height
	RenderingServer.global_shader_parameter_set("water_level", height)


func _build_light() -> void:
	var elevation: float = map.environment("SunElevation/@angle", 0.785)
	var turn: float = map.environment("SunRotation/@angle", -0.785)
	# Low suns of the original would leave valleys black; keep the direction but not the darkness.
	elevation = clampf(elevation, deg_to_rad(32), deg_to_rad(75))
	var towards := Vector3(cos(elevation) * sin(turn), -sin(elevation), -cos(elevation) * cos(turn))
	var colour := _colour("SunColor", Color(1, 1, 1))
	if not has_node("Sun"):
		add_light(self, towards, colour, _daylight())
	else:
		_shine($Sun, $Sky.environment, towards, colour, _daylight())
	_colour_sky($Sun, $Sky.environment)
	_tune($Sky)
	_spread_haze()


## How bright flat ground would be in the original: 1 on a usual day, about 0.65 at sunset and 0.4 at night.
func _daylight() -> float:
	var sun := _colour("SunColor", Color(1, 1, 1))
	var shade := _colour("AmbientColor", Color(0.4, 0.4, 0.4))
	var high: float = maxf(sin(map.environment("SunElevation/@angle", 0.785)), 0.0)
	return (shade + sun * high).get_luminance()


## The sky of the map, and how strong its light is compared with others.
func _colour_sky(sun: DirectionalLight3D, environment: Environment) -> void:
	var night := _night(_daylight())
	var entry: Array = SKIES.get(map.environment_text("SkySet", "default"), SKIES.default)
	var material: ProceduralSkyMaterial = environment.sky.sky_material
	# The night is not black, and a bright sky belongs to the day.
	var dimmed := func(colour: Color) -> Color:
		var dark := colour * Color(0.55, 0.75, 1.25)
		return colour.lerp(dark * minf(0.13 / maxf(dark.get_luminance(), 0.01), 1.0), night)
	# The sky is only seen in the water: under a grey one that still has some blue.
	var top: Color = (entry[0] as Color).lerp(SKIES.default[0], 0.65)
	var horizon: Color = (entry[1] as Color).lerp(SKIES.default[1], 0.3)
	material.sky_top_color = dimmed.call(top)
	material.sky_horizon_color = dimmed.call(horizon)
	material.ground_horizon_color = dimmed.call(horizon * Color(0.94, 0.91, 0.83))
	material.ground_bottom_color = dimmed.call(Color(0.3, 0.32, 0.28))
	material.sky_cover = _cloud_picture() if entry[2] > 0.0 else null
	material.sky_cover_modulate = Color(dimmed.call(horizon.lightened(0.4)), entry[2] * 0.6)
	# Only a little of what the original does: the game stays bright on every map.
	var shade := _colour("AmbientColor", Color(0.31, 0.38, 0.52))
	var strength := maxf(shade.get_luminance(), 0.02)
	var tint := Color(shade.r / strength / 0.95, shade.g / strength, shade.b / strength / 1.1)
	environment.ambient_light_color *= Color.WHITE.lerp(tint, 0.4 * (1.0 - night))
	environment.ambient_light_energy *= clampf(pow(strength / 0.38, 0.35), 0.85, 1.4)
	sun.light_energy *= lerpf(clampf(pow(maxf(_colour("SunColor", Color(1, 1, 1)).get_luminance(), 0.02) / 0.88, 0.35), 0.85, 1.5), 1.0, night)


## White clouds all around for the skies that have some.
static func _cloud_picture() -> ImageTexture:
	if _clouds == null:
		var noise := FastNoiseLite.new()
		noise.frequency = 1.1
		noise.fractal_octaves = 5
		var image := Image.create_empty(256, 128, false, Image.FORMAT_L8)
		for y in 66:
			var high := (0.5 - (y + 0.5) / 128.0) * PI
			for x in 256:
				var turn := x / 256.0 * TAU
				# As on a flat ceiling: clouds crowd together towards the horizon.
				var place := Vector3(cos(turn) * cos(high), 0.0, sin(turn) * cos(high)) * (2.2 / (sin(maxf(high, 0.0)) + 0.35))
				image.set_pixel(x, y, Color.WHITE * (smoothstep(-0.05, 0.45, noise.get_noise_3dv(place)) * smoothstep(0.0, 0.2, high)))
		_clouds = ImageTexture.create_from_image(image)
	return _clouds


## What the map does with the finished picture. As in the original that only counts if it asks for an effect at all.
func _tune(node: WorldEnvironment) -> void:
	var environment := node.environment
	var effect: String = map.environment_text("Postproc/PostEffect", "default")
	var brightness := 1.0
	if effect != "default":
		# Darker than usual only a little, so that everything can still be seen well.
		var more: float = map.environment("Postproc/Brightness", 0.0)
		brightness = clampf(1.0 + more * (0.6 if more > 0.0 else 0.3), 0.7, 1.5)
		environment.adjustment_contrast *= pow(clampf(map.environment("Postproc/Contrast", 1.0), 0.5, 1.5), 0.6)
		# The same for colours: pale maps keep more of them.
		var rich: float = clampf(map.environment("Postproc/Saturation", 0.99), 0.0, 2.0)
		environment.adjustment_saturation *= pow(rich, 0.5 if rich > 1.0 else 0.25)
		# In the original it is the brightness from which on things shine, up to 0.2.
		environment.glow_intensity *= 0.85 + 1.2 * (1.0 - clampf(map.environment("Postproc/Bloom", 0.2) / 0.2, 0.0, 1.0))
	# The player's own brightness comes on top, see `Display`.
	environment.set_meta("brightness", brightness)
	environment.adjustment_brightness = brightness * Settings.number("brightness")
	_blur = null
	if effect == "DOF":
		_blur = CameraAttributesPractical.new()
		_blur.dof_blur_far_enabled = true
		_blur.dof_blur_near_enabled = true
		_blur.dof_blur_amount = 0.06
	node.camera_attributes = _blur
	set_process(_blur != null)


func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or _blur == null:
		return
	var ahead := -camera.global_basis.z
	var far := clampf((camera.global_position.y - water_height) / maxf(-ahead.y, 0.15), 10.0, 900.0)
	_blur.dof_blur_far_distance = far * 1.25
	_blur.dof_blur_far_transition = far * 1.5
	_blur.dof_blur_near_distance = far * 0.75
	_blur.dof_blur_near_transition = far * 0.6


## Haze between the camera and the ground. How little of it is allowed is decided in `sight.gdshaderinc`.
func _spread_haze() -> void:
	var density: float = map.environment("Fog/FogFactor", 0.0)
	var colour := _colour("Fog/FogColor", Color(0.8, 0.8, 0.9)).srgb_to_linear()
	var most := 1.0 - clampf(map.environment("Fog/FogThickness", 0.5), 0.0, 1.0) if density > 0.0 else 0.0
	RenderingServer.global_shader_parameter_set("haze", Vector4(colour.r, colour.g, colour.b, most))
	RenderingServer.global_shader_parameter_set("haze_density", density)


static func _night(daylight: float) -> float:
	return smoothstep(0.60, 0.45, daylight)


## Sun, sky and the look of the picture.
static func add_light(parent: Node3D, towards: Vector3, colour: Color, daylight := 1.0) -> void:
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.shadow_enabled = int(Settings.value("shadows")) > 0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_split_1 = 0.35
	sun.directional_shadow_max_distance = 420.0
	sun.directional_shadow_fade_start = 0.85
	sun.directional_shadow_blend_splits = false
	sun.shadow_blur = 1.2
	parent.add_child(sun)
	var environment := Environment.new()
	# Beyond the edge of the map it is as dark as in places where nobody has been.
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.055, 0.06, 0.08)
	environment.sky = Sky.new()
	environment.sky.sky_material = ProceduralSkyMaterial.new()
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_sky_contribution = 0.3
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	environment.tonemap_exposure = 1.2
	environment.adjustment_enabled = true
	environment.adjustment_brightness = Settings.number("brightness")
	environment.glow_enabled = Display.glows()
	environment.glow_hdr_threshold = 1.1
	var node := WorldEnvironment.new()
	node.name = "Sky"
	node.environment = environment
	parent.add_child(node)
	_shine(sun, environment, towards, colour, daylight)


## Everything about them that depends on the time of day.
static func _shine(sun: DirectionalLight3D, environment: Environment, towards: Vector3, colour: Color, daylight: float) -> void:
	var night := _night(daylight)
	var dusk := smoothstep(1.0, 0.65, daylight) * (1.0 - night)
	# The moon of many night maps stands so low that everything would be a black outline. It rises, but shines from the same side.
	var flat := Vector3(towards.x, 0.0, towards.z).normalized()
	var height := asin(clampf(-towards.normalized().y, -1.0, 1.0))
	var risen := lerpf(height, maxf(height, 0.72), night)
	sun.look_at_from_position(Vector3.ZERO, flat * cos(risen) + Vector3.DOWN * sin(risen))
	sun.light_color = (colour / maxf(colour.r, maxf(colour.g, colour.b))).lerp(Color(1.0, 0.96, 0.88), 0.35)
	sun.light_color = sun.light_color.lerp(Color(0.55, 0.72, 1.0), night)
	sun.light_energy = lerpf(1.55 - 0.15 * dusk, 0.85, night)

	var sky_material: ProceduralSkyMaterial = environment.sky.sky_material
	sky_material.sky_top_color = Color(0.24, 0.46, 0.8)
	sky_material.sky_horizon_color = Color(0.72, 0.82, 0.92)
	sky_material.ground_horizon_color = Color(0.68, 0.74, 0.76)
	sky_material.ground_bottom_color = Color(0.3, 0.32, 0.28)
	for part: String in ["sky_top_color", "sky_horizon_color", "ground_horizon_color", "ground_bottom_color"]:
		var day: Color = sky_material.get(part)
		sky_material.set(part, day.lerp(day * Color(0.10, 0.14, 0.26), night))
	# Mostly even warm light in the shade: a pure sky would turn every shadow blue.
	environment.ambient_light_color = Color(0.8, 0.83, 0.86).lerp(Color(0.36, 0.48, 0.80), night)
	environment.ambient_light_energy = lerpf(1.0 - 0.08 * dusk, 1.05, night)
	environment.adjustment_saturation = lerpf(1.16, 0.95, night)
	environment.adjustment_contrast = 1.05
	environment.glow_intensity = 0.25
